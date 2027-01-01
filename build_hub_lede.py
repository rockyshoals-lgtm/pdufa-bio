# -*- coding: utf-8 -*-
"""build_hub_lede.py -- one declarative sentence above each table, so we get quoted and not just ranked.

We are #3 on Bing for the head query. Positions 1 and 2 are beatable on substance, but the thing
that actually moves a result from "listed" to "quoted" -- in a Bing snippet, in an AI answer, in a
People-Also-Ask box -- is a single sentence that answers the question outright, in the first words,
without the reader opening the page.

Our hubs open with a table. A table is the best possible thing for a human comparing dates and the
worst possible thing for an extractor, which has nothing to lift. Every one of these pages was
leading with rows.

So each hub gets one sentence stating what the page contains, in numbers.

The rule that makes this safe: EVERY FIGURE IS COUNTED FROM THE PAGE'S OWN ROWS, at build time,
immediately before the sentence is written. Not from the dataset, not from a constant, not from a
second query that could drift. If the table says 452 decisions, the sentence says 452, because it
counted them. A summary that disagrees with the table beneath it is worse than no summary: it is
the exact failure this site exists not to have.

If the row parse finds nothing, the page is skipped loudly rather than given a sentence containing
a zero. Publishing "0 FDA decisions are scheduled" because a CSS class changed is how a page that
ranks becomes a page that embarrasses us.

    python build_hub_lede.py [--dry-run]
"""
import argparse, datetime as dt, glob, html, io, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
# Audit 09-05 (0800 slot) P2-7: every date a page prints is the EASTERN calendar date of
# the build, from one shared function (site_dates.py), never the runner's UTC clock.
import sys as _sys; _sys.path.insert(0, HERE)
from site_dates import eastern_today as _eastern_today, row_ahead as _row_ahead, row_is_estimate

SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--LEDE:BEGIN-->", "<!--LEDE:END-->"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
ABBR = {m[:3].lower(): i + 1 for i, m in enumerate(MONTHS)}

ROW = re.compile(r'<a class="row"[^>]*>(.*?)</a>', re.S)
# 2026-11-26: /readouts carries two tables, the company-guided one (a <table> between the GUIDED markers, from
# build_guided_readouts.py) and the registry estimates (<a class="row"> cards). The lede counted only the cards and
# said "195 expected readouts" above a page of about 480, so the guided rows count too. Each one's date is read
# from its own date cell only: the source cell carries the release date, which is not the readout's window.
REPORTED_ROW = re.compile(r"\u00b7 \d{4}-\d{2}-\d{2} reported\b")
GUIDED_BLOCK = re.compile(r"<!--GUIDED:BEGIN-->(.*?)<!--GUIDED:END-->", re.S)
GUIDED_ROW = re.compile(r'<tr><td class="dt">(.*?)</td>(.*?)</tr>', re.S)


def text_of(frag):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", frag))).strip()


def row_date(t):
    """(year, month) from a row label, at whatever precision it carries."""
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return int(m.group(1)), int(m.group(2))
    # 2026-11-29: a meeting window prints as "Dec 6\u20139, 2026" (build_guided_readouts.meeting_window)
    m = re.search(r"\b([A-Za-z]{3})[a-z]*\.?\s+(?:\d{1,2}(?:[\u2013-]\d{1,2})?,\s*)?(\d{4})", t)
    if m and m.group(1).lower() in ABBR:
        return int(m.group(2)), ABBR[m.group(1).lower()]
    return None


def span(dates):
    """'August 2026 to May 2027', or a single month when they all share one."""
    if not dates:
        return ""
    lo, hi = min(dates), max(dates)
    a, b = f"{MONTHS[lo[1] - 1]} {lo[0]}", f"{MONTHS[hi[1] - 1]} {hi[0]}"
    return a if a == b else f"{a} to {b}"


# Audit 2026-10-11: a passed readout window's resolution text carries its own date ("No topline found as
# of 2026-10-11", "Sponsor release 2026-09-09"). That is the date we looked, not the row's window, and
# it must not be read as the row's date (on 10-11 it turned 79 passed rows into "expected" ones).
RESOLUTION_DATE = re.compile(r"(?:as of|Sponsor release|Company-posted presentation|Published paper|Stopped per company|ClinicalTrials\.gov)\s+\d{4}-\d{2}-\d{2}", re.I)


def parse(doc):
    out = []
    for frag in ROW.findall(doc):
        t = RESOLUTION_DATE.sub("", text_of(frag))
        low = t.lower()
        iso = re.search(r"\d{4}-\d{2}-\d{2}", t)
        out.append({
            "text": t,
            "iso": iso.group(0) if iso else None,
            "date": row_date(t),
            "approved": "approved" in low,
            "crl": "crl" in low or "complete response" in low,
            # Design change 8 (2026-11-18): "ABBV · Q4 2026 (est.)" is an estimate with no external source
            # (_calendar_unbacked_q4_rows.json; its event page says "Date not sourced"), not a goal date anyone stated. It is not counted among the goal dates still ahead, which
            # the lede says each link the filing they came from; it is named separately.
            "est": row_is_estimate(t),
            # a /readouts results row for a readout the company already reported: "TK · 2026-11-08 reported ..."
            "reported": bool(REPORTED_ROW.search(t)),
        })
    for blk in GUIDED_BLOCK.findall(doc):
        for when, rest in GUIDED_ROW.findall(blk):
            w = text_of(when)
            out.append({"text": w + " " + text_of(rest), "iso": None, "date": row_date(w),
                        "approved": False, "crl": False, "est": False})
    return out


def later_rows(today):
    """(count, first_year): pending goal-date rows published on the month pages of years AFTER the year /calendar's
    live grid ends, read from those pages (never recomputed). Shared by the /calendar lede and the homepage."""
    cal = os.path.join(SITE, "calendar", "index.html")
    if not os.path.exists(cal):
        return 0, None
    heads = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>', open(cal, encoding="utf-8", errors="replace").read())
    cal_year = max(heads) if heads else today[:4]
    n = 0
    for p in glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html")):
        if p.split(os.sep)[-3] <= cal_year:
            continue
        doc = open(p, encoding="utf-8", errors="replace").read()
        for r in parse(re.sub(re.escape(B) + ".*?" + re.escape(E), "", doc, flags=re.S)):
            if not (r["approved"] or r["crl"]) and _row_ahead(r["text"], r["iso"], today):
                n += 1
    return n, int(cal_year) + 1


def later_first(today):
    """(iso, rows) of the earliest pending goal date on the month pages of years after /calendar's grid, read from those
    pages like later_rows(); (None, []) when there is none."""
    cal = os.path.join(SITE, "calendar", "index.html")
    if not os.path.exists(cal):
        return None, []
    heads = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>', open(cal, encoding="utf-8", errors="replace").read())
    cal_year = max(heads) if heads else today[:4]
    rows = []
    for p in glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html")):
        if p.split(os.sep)[-3] <= cal_year:
            continue
        doc = open(p, encoding="utf-8", errors="replace").read()
        rows += [r for r in parse(re.sub(re.escape(B) + ".*?" + re.escape(E), "", doc, flags=re.S))
                 if not (r["approved"] or r["crl"]) and r["iso"] and _row_ahead(r["text"], r["iso"], today)]
    first = min((r["iso"] for r in rows), default=None)
    return first, rows


def _unlisted_decision_pages(rows):
    """Decision pages that exist but are not rows on /decisions (e.g. a device not-approvable letter)."""
    listed = {r.get("slug") for r in rows if r.get("slug")}
    if not listed:
        doc = open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8", errors="replace").read()
        listed = set(re.findall(r'href="/fda-decision/([A-Z0-9\-]+-\d{4}-\d{2}-\d{2})"', doc))
    out = []
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        m = re.fullmatch(r"([A-Z0-9\-]+)-(\d{4})-(\d{2})-(\d{2})", slug)
        if not m or slug in listed:
            continue
        t = re.search(r"<title>([^<]*)", open(p, encoding="utf-8", errors="replace").read())
        what = html.unescape(t.group(1)).split("):", 1)[-1].split("|")[0].strip() if t else ""
        out.append(f"{m.group(1)}, {MONTHS[int(m.group(3)) - 1]} {int(m.group(4))}, {m.group(2)}"
                   + (f": {what}" if what else ""))
    return out


_LEDE_ROW = re.compile(r"^(?P<tk>[A-Z0-9.]+(?:\s*/\s*[A-Z0-9.]+)*) \u00b7 (?P<iso>\d{4}-\d{2}-\d{2}) (?P<drug>.+)$")


def _next_who(rows, day):
    """' (CAMRF's CAM2029)' for the lede's next date, read from that day's first pending row; ' and N more' when
    several rows share the day. 2026-12-16 (OMW item 7): Bing AI Performance, 3 M to Dec 14, cites /calendar 15.8K
    times and pdufa.bio holds 26.5% of citations for "pdufa date"; an answer that names the drug is the one quoted.
    Empty when the row does not parse or the name is long, so the date alone stays (tests/test_lede_matches_table.py)."""
    same = [r for r in rows if r.get("iso") == day]
    m = _LEDE_ROW.match(same[0]["text"]) if same else None
    if not m or m.group("iso") != day:
        return ""
    drug = re.sub(r"\s*\([^)]*\)", "", re.split(r":|\s-\s", m.group("drug"))[0]).strip()
    tk = re.sub(r"\s*/\s*", "/", m.group("tk"))
    # a status word in front ("Awaiting", "withdrawn ...") means the row is not a plain pending date: say nothing
    if (not drug or len(drug) > 40 or drug[0].islower()
            or re.match(r"(?i)(awaiting|withdrawn|moved|delayed|extended|stopped|pending|approved|crl)\b", drug)):
        return ""
    more = f" and {len(same) - 1} more" if len(same) > 1 else ""
    return f" ({tk}'s {drug}{more})"


def sentence(path, rows):
    n = len(rows)
    dates = [r["date"] for r in rows if r["date"]]
    when = span(dates)
    ap = sum(1 for r in rows if r["approved"])
    crl = sum(1 for r in rows if r["crl"])

    if path == "calendar":
        # "Still ahead" has to mean still ahead. A row whose date has passed with no outcome
        # published is waiting on the FDA, not upcoming, and lumping the two together would put a
        # false statement in the one sentence written to be quoted.
        today = _eastern_today().isoformat()
        decided = ap + crl
        rest = [r for r in rows if not (r["approved"] or r["crl"])]
        est = sum(1 for r in rest if r["est"])
        rest = [r for r in rest if not r["est"]]
        upcoming = sum(1 for r in rest if _row_ahead(r["text"], r["iso"], today))
        # 2027-01-01 (Day 26 outside audit, checked against the rows): Merck's ifinatamab deruxtecan BLA, withdrawn by the
        # company on Sep 25, 2026, was counted as "passed its target date without a published decision" beside Savara's
        # MOLBREEVI, the one application actually waiting on the FDA. A withdrawn application is not waiting on anything;
        # it is named as withdrawn instead.
        withdrawn = sum(1 for r in rest if not _row_ahead(r["text"], r["iso"], today) and "withdrawn" in r["text"].lower())
        awaiting = len(rest) - upcoming - withdrawn

        # Audit 2026-11-09 §5 item 3: this is the most-quoted sentence on the site (9.3K Bing AI citations in 60
        # days, a third of all of them), and Bing was still quoting a stale copy that opened on a backward-looking
        # count. The FIRST sentence is now the forward fact: what is still ahead, the next date, and what is already
        # set for next year. Every figure is counted from published rows; tests/test_lede_matches_table.py recounts.
        nxt = min((r["iso"] for r in rest if r["iso"] and r["iso"] >= today), default=None)
        later, later_year = later_rows(today)
        cal_year = today[:4]
        s = ""
        if upcoming:
            s = f"{upcoming} FDA PDUFA goal date{'s are' if upcoming != 1 else ' is'} still ahead in {cal_year}"
            if nxt:
                y_, m_, d_ = (int(x) for x in nxt.split("-"))
                s += f", the next on {MONTHS[m_ - 1]} {d_}, {y_}{_next_who(rest, nxt)}"
            if later:
                s += f", and {later} more {'are' if later != 1 else 'is'} already set for {later_year} and later"
            s += "; each links the filing it came from, and the calendar is updated daily. "
        elif later:
            # 2026-12-24 (SEO thread): once the year's last goal date is decided, moved or past (Cogent's bezuclastinib,
            # Dec 30, 2026), the forward sentence vanished and the most-quoted sentence on the site would have opened on
            # "This page lists N FDA decision dates covering ...", a backward count, with next year's dates unmentioned.
            # It now says so and names the next date. Inert while any goal date is still ahead in the grid's year.
            # Search plan: record Bing's /calendar position and CTR on the day this first renders (revert rule there).
            nx2, lrows = later_first(today)
            # the year the grid ends on, not today's: from Jan 1 the grid can still end in the old year (PR 837 review:
            # "No FDA PDUFA goal date is still ahead in 2027" would have been false on Jan 1, 2027)
            grid_year = later_year - 1 if later_year else int(cal_year)
            s = f"No FDA PDUFA goal date is still ahead in {grid_year}; {later} {'are' if later != 1 else 'is'} already set for {later_year} and later"
            if nx2:
                y_, m_, d_ = (int(x) for x in nx2.split("-"))
                s += f", the next on {MONTHS[m_ - 1]} {d_}, {y_}{_next_who(lrows, nx2)}"
            s += "; each links the filing it came from, and the calendar is updated daily. "
        s += (f"This page lists {n} FDA decision dates"
              + (f" covering {when}" if when else "") + ". ")
        if decided:
            s += f"{decided} of them have been decided and are marked with the outcome. "
            if awaiting:
                s += (f"{awaiting} passed its target date without a published decision."
                      if awaiting == 1 else
                      f"{awaiting} have passed their target date without a published decision.")
                s += " "
            if withdrawn:
                s += (f"{withdrawn} was withdrawn by its sponsor before a decision. " if withdrawn == 1 else
                      f"{withdrawn} were withdrawn by their sponsors before a decision. ")
        if est:
            s += (f"Each date comes from an FDA notice or a company filing, except {est} row{'s' if est != 1 else ''} "
                  f"marked (est.), which give{'' if est != 1 else 's'} an estimated quarter with no source behind it and "
                  f"{'are' if est != 1 else 'is'} not counted among the goal dates still ahead. Where the source gives only "
                  "a month or a quarter we say so instead of inventing a day.")
        else:
            s += ("Each date comes from an FDA notice or a company filing, and where the source gives "
                  "only a month or a quarter we say so instead of inventing a day.")
        return s

    if path == "decisions" or re.fullmatch(r"decisions/\d{4}", path):
        s = f"This page lists {n} FDA decisions" + (f" made in {path[-4:]}" if path != "decisions" else "")
        if ap or crl:
            s += f", {ap} approvals and {crl} Complete Response Letters"
        s += (f", covering {when}. " if when else ". ")
        s += ("Every decision has its own page, which names its source document or says plainly that it has none, "
              "with the share-price reaction we measured on the day; an outcome inferred from the price move is "
              "marked Inferred.")
        if path == "decisions":
            # red team 2026-11-17: the provenance block counts every decision page (500) while this
            # list holds only approvals and CRLs (499); say which pages the list leaves out and why.
            other = _unlisted_decision_pages(rows)
            if other:
                k = len(other)
                s += (f" The archive holds {n + k} decision pages: the {k} not listed here "
                      f"{'is' if k == 1 else 'are'} neither an approval nor a Complete Response Letter ("
                      + "; ".join(other) + ").")
        return s

    if path == "decisions/approvals":
        return (f"This page lists {n} FDA approvals"
                + (f" covering {when}" if when else "") + ". "
                + "Each one links the FDA approval notice or the company filing that announced it.")

    if path == "decisions/crl":
        return (f"This page lists {n} Complete Response Letters"
                + (f" covering {when}" if when else "") + ". "
                + "A Complete Response Letter means the FDA declined to approve the application as "
                  "submitted, and it does not by itself mean the drug is rejected for good.")

    if path == "readouts":
        # Audit 2026-10-11 section 2c: on October 11 the lede said "covering July 2026". The rows the
        # page carries for windows that have already passed (the results block) are not "expected";
        # the lede names the current month as its start and counts the past-window rows on their own.
        td = _eastern_today()
        cur = (td.year, td.month)
        # an undated window ("Q4 2026 (est.)", "H1 2027 (est.)") is forward by construction
        # 2026-11-26: a readout the company has already reported this month ("ALNY · 2026-11-08 reported") is a
        # result, not an expected readout; it sits in the results block below and is counted with the passed rows.
        ahead = [r for r in rows if not r.get("reported") and (not r["date"] or r["date"] >= cur)]
        past = [r for r in rows if r.get("reported") or (r["date"] and r["date"] < cur)]
        when_ahead = span([r["date"] for r in ahead if r["date"]])
        s = (f"This page lists {len(ahead)} expected clinical trial readouts"
             + (f" covering {when_ahead}" if when_ahead else "") + ". ")
        if past:
            s += (f"A further {len(past)} readouts that have already reported or whose window has already passed are listed below "
                  f"with what we found: the sponsor's release where one exists, otherwise the date we "
                  f"last checked. ")
        return s + ("These dates come from company guidance and ClinicalTrials.gov, so most are known "
                    "only to a month or a quarter, and we publish them at that precision rather than "
                    "guessing a day.")

    if path == "adcomm":
        voted = sum(1 for r in rows if "voted" in r["text"].lower())
        # Audit 2026-10-04 UX P1: the page said "2 meetings" above a list of 187. One count, from the
        # history builder's own output (_adcomm_counts.json, written by build_adcomm_history.py).
        cp = os.path.join(HERE, "_adcomm_counts.json")
        counts = json.load(io.open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
        if counts.get("notices"):
            # the leading figure is what test_lede_matches_table recounts against the page's rows: the
            # vote cards. The notice count follows in the same sentence.
            # one shared count: the vote cards build_adcomm_history.py counted and the /adcomm title states
            n = counts.get("voted", n)
            s = (f"This page lists {n} FDA advisory committee meeting{'s' if n != 1 else ''} with a hand-sourced "
                 f"vote{(' (' + when + ')') if when else ''}, and every one of the {counts['notices']} drug and biologic "
                 f"advisory committee meetings the FDA announced in the Federal Register since January 2020, each "
                 f"linked to its notice. ")
        else:
            s = (f"This page lists {n} FDA advisory committee meetings"
                 + (f" covering {when}" if when else "") + ". ")
            if voted:
                s += f"{voted} have taken a vote, and the vote count is shown. "
        s += ("An advisory committee vote is a recommendation to the FDA, which is not bound by it "
              "and has gone against it before.")
        return s
    return None


def homepage_sentence():
    """The one page that is not a table, and the one most likely to be ranking.

    Its h1 is a slogan and the next thing on the page is a search box, so there was no extractable
    fact anywhere near the top of the most important URL we own.

    The counts here are read from the sibling pages rather than recomputed, for the same reason the
    other ledes count their own rows: /calendar, /decisions and /readouts each publish a number, and
    the homepage must not be able to state a different one. Deriving all four from the same rows
    makes disagreement impossible rather than merely unlikely.
    """
    def rows_of(rel):
        f = os.path.join(SITE, rel, "index.html")
        if not os.path.exists(f):
            return []
        doc = open(f, encoding="utf-8", errors="replace").read()
        return parse(re.sub(re.escape(B) + ".*?" + re.escape(E), "", doc, flags=re.S))

    cal, dec, rd = rows_of("calendar"), rows_of("decisions"), rows_of("readouts")
    if not (cal and dec):
        return None, None, None

    today = _eastern_today().isoformat()
    ahead = sum(1 for r in cal if not (r["approved"] or r["crl"]) and _row_ahead(r["text"], r["iso"], today))
    ap = sum(1 for r in dec if r["approved"])
    crl = sum(1 for r in dec if r["crl"])

    # 2026-12-24 (SEO thread): with one 2026 goal left the sentence read "tracks 1 upcoming FDA decision dates".
    s = f"pdufa.bio tracks {ahead} upcoming FDA decision date{'' if ahead == 1 else 's'}"
    # 2026-11-05: /calendar's live grid stops at December 2026, but 40+ sourced goal dates already sit in 2027 on
    # the year's month pages. "Tracks 25" undersold the dataset by more than half. Count those published rows too
    # (same rule: read from the pages, never recomputed), naming the window so the 25 still matches /calendar.
    later = 0
    this_year = 0      # pending rows on the month pages of the current Eastern year, when /calendar's grid ends before it
    last_head = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>',
                           open(os.path.join(SITE, "calendar", "index.html"), encoding="utf-8", errors="replace").read())
    cal_year = max(last_head) if last_head else today[:4]
    for p in glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html")):
        if p.split(os.sep)[-3] <= cal_year:
            continue
        k = sum(1 for r in rows_of(os.path.relpath(os.path.dirname(p), SITE).replace(os.sep, "/"))
                if not (r["approved"] or r["crl"]) and _row_ahead(r["text"], r["iso"], today))
        later += k
        if p.split(os.sep)[-3] == today[:4]:
            this_year += k
    # 2026-12-30 (year-end audit): with no goal date left in /calendar's grid the sentence read "tracks 0 upcoming FDA
    # decision dates through December 2026, 69 more already set for 2027 and later", and from January 1 it named a
    # December that had passed. With nothing left in the grid it now states what is set and when.
    if ahead == 0 and later:
        nxt_y = int(cal_year) + 1
        s = (f"pdufa.bio tracks {later} FDA goal date{'' if later == 1 else 's'} already set for {nxt_y} and later,"
             if today[:4] > cal_year else
             f"pdufa.bio has no FDA goal date left in {cal_year} but tracks {later} already set for {nxt_y} and later,")
    elif later:
        s += f" through December {cal_year}, {later} more already set for {int(cal_year) + 1} and later,"
    if rd:
        # the same "expected" set /readouts' own lede counts: windows not yet passed (audit 2026-10-11)
        cur_ = (_eastern_today().year, _eastern_today().month)
        rd_ahead = [r for r in rd if not r.get("reported") and (not r["date"] or r["date"] >= cur_)]
        s += f" and {len(rd_ahead)} expected clinical trial readouts"
    s += (f", alongside {len(dec)} decisions already made: {ap} approvals and {crl} Complete "
          f"Response Letters.")
    # Design change 8 (2026-11-18): one sentence above the first date. The sourcing promise this used to add is
    # carried by every row and card below it, each linking its source.
    dec_2026 = sum(1 for r in dec if str(r.get("iso") or "").startswith("2026"))
    # The "upcoming" tile counts this year's goal dates (tests/test_home_first_screen.py holds it to this year's month
    # chips). From January 1 until /calendar's grid reaches the new year, those sit on the year's month pages.
    return s, (ahead if ahead else this_year), dec_2026


# --- Search snippets for the three pages Bing serves for "pdufa" and "fda approval decision biotech" (2026-11-20) ---
# Bing Webmaster, 3 months to Nov 18: "pdufa" 3.0K impressions, 19 clicks (0.63%), served /calendar (pos 5.2), / (8.9)
# and /decisions (8.6); "fda approval decision biotech" 1.1K impressions, 0 clicks, served /calendar, /decisions, /.
# The old snippets described a calendar, which every rival has. These lead with what rivals lack: decisions dated and
# linked to their primary source, and the FDA's own released CRLs. Every number is read from a page this build
# publishes, and a number that cannot be read drops its clause rather than going stale.
def _published_counts():
    """{"sourced": n decisions linking a primary source, "crl_db": n released CRLs} as the pages publish them."""
    out = {}
    try:
        d = open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8", errors="replace").read()
        m = re.search(r"([\d,]+) of [\d,]+ FDA decisions in this archive link to a primary source", d)
        if m:
            out["sourced"] = int(m.group(1).replace(",", ""))
    except OSError:
        pass
    try:
        c = open(os.path.join(SITE, "crl", "index.html"), encoding="utf-8", errors="replace").read()
        m = re.search(r"<title>[^<]*?([\d,]+) Released CRLs", c)
        if m:
            out["crl_db"] = int(m.group(1).replace(",", ""))
    except OSError:
        pass
    return out


def set_snippet(doc, title=None, desc=None):
    """Write <title> and meta description, with their og:/twitter: mirrors, so all four say the same thing."""
    if title:
        doc = re.sub(r"(<title[^>]*>).*?(</title>)", lambda m: m.group(1) + html.escape(title, quote=False) + m.group(2),
                     doc, count=1, flags=re.S)
        for k in ('property="og:title"', 'name="twitter:title"'):
            doc = re.sub(r'(<meta ' + k + r' content=")[^"]*(")',
                         lambda m: m.group(1) + html.escape(title, quote=True) + m.group(2), doc, count=1)
    if desc:
        for k in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
            doc = re.sub(r'(<meta ' + k + r' content=")[^"]*(")',
                         lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), doc, count=1)
    return doc


def hub_snippets(rel, rows, counts):
    """(title, description) for /calendar, /decisions or the homepage ("" = homepage)."""
    ap = sum(1 for r in rows if r["approved"])
    crl = sum(1 for r in rows if r["crl"])
    src = counts.get("sourced")
    db = counts.get("crl_db")
    if rel == "calendar":
        # Keyword-first: "FDA Calendar 2026" is the phrase /calendar ranks on (see the note above), so it stays first.
        # 2026-12-04: the year is the grid's own, read from its rows, so the title cannot keep saying 2026 once the
        # calendar shows 2027 months (it was a literal). A grid spanning two years names both.
        yrs = sorted({r["date"][0] for r in rows if r["date"]}) or [_eastern_today().year]
        label = str(yrs[0]) if len(yrs) == 1 else f"{yrs[0]}-{yrs[-1]}"
        return (f"FDA Calendar {label}: {len(rows)} PDUFA Dates, Approvals and CRLs | pdufa.bio",
                f"{label} PDUFA dates by month, from company filings, press releases and FDA notices, with drug, "
                "company and indication. Decided dates show the approval or CRL.")
    if rel == "decisions":
        # 2026-12-16 (OMW 7, Bing 3 months to Dec 14): /decisions drew 1.6K impressions at 1.23% CTR, position 5.6;
        # its top query "fda approval decision biotech" had 204 impressions and 0 clicks. The old title said
        # "Archive" and the snippet was counts only, so nothing told a searcher the page has this week's decision.
        # The title now carries the query's words; the description opens with the newest decision row on this page.
        # REVERT RULE: read /decisions in Bing Webmaster (Pages, 3 M) on or after Jan 13, 2027; if its CTR is below
        # the 1.23% read on Dec 16, 2026, restore the "FDA Decisions Archive" title and counts-only description.
        yrs = sorted({r["iso"][:4] for r in rows if r.get("iso")})
        span = (yrs[0] if len(yrs) == 1 else f"{yrs[0]}-{yrs[-1]}") if yrs else ""
        title = f"FDA Approval Decisions {span}: {ap} Approvals, {crl} CRLs | pdufa.bio".replace("  ", " ")
        if len(title) > 70:
            title = f"FDA Approval Decisions: {ap} Approvals, {crl} CRLs | pdufa.bio"
        # counts only: the archive holds the decisions we track, not every FDA approval (/fda-approvals has those)
        tail = [f" {ap} approvals and {crl} CRLs by date, {src} source-linked, plus {db} FDA-released CRLs."
                if (src and db) else "",
                f" {ap} approvals and {crl} CRLs by date, {src} linked to a primary source." if src else "",
                f" {ap} approvals and {crl} CRLs by date.",
                ""]
        lead = latest_decision_clause(rows)
        if lead:
            for t in tail:
                if len(lead + t) <= HOME_DESC_MAX:
                    return title, lead + t
        d = f"FDA decisions by date: {ap} approvals and {crl} Complete Response Letters"
        d += f", {src} linked to a primary source" if src else ""
        d += f", and a database of {db} CRLs the FDA has released." if db else "."
        return title, d
    # homepage: without both counts the sentence is too thin to beat the description already on the page, so keep that
    # 2026-12-15 (search plan B1, a measured TEST): the title now starts with the exact phrase "PDUFA Calendar"
    # (Google, OpenSEO read Dec 14: "pdufa calendar" #56, "pdufa calendar 2026" #55, home page the ranking URL;
    # three page-1 rivals put those words first). "PDUFA ... Dates" stays in the title for "pdufa date" searches.
    # REVERT RULE: read both searches again on or after Dec 29, 2026; if either is lower than #56 / #55, or the
    # homepage's Bing CTR for "pdufa" falls below the 0.62% read on Dec 4, restore the old line:
    #   title = f"PDUFA Dates {home_years()}: FDA Decision Calendar and CRLs | pdufa.bio"
    # Log: /mnt/project-files/handoff/search-plan.md and the OpenSEO project context. /calendar is untouched.
    title = f"PDUFA Calendar {home_years()}: FDA Decision Dates and CRLs | pdufa.bio"   # <= 70: Bing flags longer (Dec 6)
    if not (src and db):
        return title, None
    # 2026-12-04 (Bing 3 months to Dec 2: "pdufa" 3.1K impressions at 0.62% CTR, the homepage 8.5K at 1.04%, both
    # around position 6): the description now opens with the one fact a searcher came for, the next goal date, read
    # from /calendar's own rows like every other figure here. No next date, no clause.
    nxt = next_goal_clause()
    if nxt:
        # kept near 155 characters so the CRL database, the part rivals lack, is not cut off the snippet
        for d in (f"{nxt} Upcoming goal dates, {ap + crl} dated FDA decisions ({src} source-linked) and "
                  f"{db} CRLs the FDA has released.",
                  f"{nxt} Upcoming goal dates, {ap + crl} dated FDA decisions and {db} CRLs the FDA has released.",
                  f"{nxt} Plus {ap + crl} dated FDA decisions and {db} FDA-released CRLs."):
            if len(d) <= HOME_DESC_MAX:
                return title, d
    d = f"Upcoming PDUFA dates and {ap + crl} dated FDA decisions"
    d += f", {src} linked to a primary source, plus a database of {db} CRLs the FDA has released."
    return title, d


DEC_ROW = re.compile(r"^(?P<tk>[A-Z0-9.]+(?:\s*/\s*[A-Z0-9.]+)*) \u00b7 (?P<iso>\d{4}-\d{2}-\d{2}) [^:]*?:\s*(?P<drug>.+)$")


def latest_decision_clause(rows, today=None):
    """'Latest tracked decision: NVS Khondaya (ianalumab-bdux) approved Dec 15, 2026.' from the newest approval or CRL row that /decisions
    itself lists (never a later date than today, Eastern). Several on that day: the first row as listed, '+ N more'.
    A row whose text cannot be read cleanly gives None, and the caller falls back to the counts-only sentence."""
    today = today or _eastern_today().isoformat()
    dec = [r for r in rows if r.get("iso") and r["iso"] <= today and (r["approved"] != r["crl"])]
    if not dec:
        return None
    day = max(r["iso"] for r in dec)
    same = [r for r in dec if r["iso"] == day]
    m = DEC_ROW.match(same[0]["text"].strip())
    if not m or m.group("iso") != day:
        return None
    # the product only: the indication after ": " or " - " is the decision page's to state, not the snippet's
    drug = re.split(r":\s| - ", re.sub(r"\s+", " ", m.group("drug")).strip())[0].strip()
    if len(drug) > 40:
        # drop the generic names in brackets, never a second product: "TECVAYLI and TALVEY" is one approval of two
        drug = re.sub(r"\s*\([^)]*\)", "", drug).strip()
    if not drug or len(drug) > 40:
        return None
    verb = "approved" if same[0]["approved"] else "received a CRL"
    y, mo, dd = (int(x) for x in day.split("-"))
    when = f"{dt.date(y, mo, dd):%b} {dd}, {y}"
    more = f" (+{len(same) - 1} more that day)" if len(same) > 1 else ""
    return f"Latest tracked decision: {m.group('tk')} {drug} {verb} {when}{more}."


HOME_DESC_MAX = 158   # fix_meta_lengths.DESC_MAX: a longer description is cut there, later in the rebuild


def home_years():
    """'2026', or '2026-2027' from October on once goal dates for next year are published on /calendar's year pages,
    so the homepage title stops reading as last year's when searchers start typing the new year."""
    td = _eastern_today()
    later, first_year = later_rows(td.isoformat())
    if td.month >= 10 and later and first_year == td.year + 1:
        return f"{td.year}-{td.year + 1}"
    return str(td.year)


NEXT_ROW = re.compile(r"^(?P<tk>[A-Z0-9.]+(?:\s*/\s*[A-Z0-9.]+)*) \u00b7 (?P<iso>\d{4}-\d{2}-\d{2}) (?P<drug>[^:]+):")


def next_goal_clause():
    """'Next PDUFA date: Imsidolimab (ANAB/VNDA), Dec 12, 2026.' from the earliest pending, dated, non-estimate row on
    /calendar (the same rows its lede counts). Several rows on that day: the first, '+ N more'. None when unreadable."""
    f = os.path.join(SITE, "calendar", "index.html")
    if not os.path.exists(f):
        return None
    doc = open(f, encoding="utf-8", errors="replace").read()
    today = _eastern_today().isoformat()
    rows = [r for r in parse(re.sub(re.escape(B) + ".*?" + re.escape(E), "", doc, flags=re.S))
            if not (r["approved"] or r["crl"] or r["est"]) and r["iso"] and r["iso"] >= today]
    if not rows:
        return None
    day = min(r["iso"] for r in rows)
    same = [r for r in rows if r["iso"] == day]
    m = NEXT_ROW.match(same[0]["text"])
    if not m or m.group("iso") != day:
        return None
    drug = re.sub(r"\s*\([^)]*\)", "", m.group("drug")).strip()
    tk = re.sub(r"\s*/\s*", "/", m.group("tk"))
    if not drug:
        return None
    y, mo, d = (int(x) for x in day.split("-"))
    more = f" and {len(same) - 1} more" if len(same) > 1 else ""
    return f"Next PDUFA date: {drug} ({tk}){more}, {MONTHS[mo - 1][:3]} {d}, {y}."


TARGETS = ["calendar", "decisions", "decisions/approvals", "decisions/crl", "readouts", "adcomm"]


def main():
    ap_ = argparse.ArgumentParser(); ap_.add_argument("--dry-run", action="store_true")
    a = ap_.parse_args()

    done = skipped = 0
    counts = _published_counts()
    years = sorted(os.path.basename(os.path.dirname(p))
                   for p in glob.glob(os.path.join(SITE, "decisions", "20[0-9][0-9]", "index.html")))
    for rel in TARGETS + [f"decisions/{y}" for y in years]:
        p = os.path.join(SITE, rel, "index.html")
        if not os.path.exists(p):
            print(f"  skip /{rel}: no page"); continue
        doc = open(p, encoding="utf-8", errors="replace").read()

        # Count from the live page, with the previous sentence stripped so a re-run cannot read
        # its own numbers back in and count them as rows.
        clean = re.sub(re.escape(B) + ".*?" + re.escape(E), "", doc, flags=re.S)
        rows = parse(clean)
        if not rows:
            print(f"  SKIP /{rel}: row parse found 0 rows -- refusing to publish a sentence "
                  f"containing a zero. The row markup probably changed.")
            skipped += 1
            continue

        s = sentence(rel, rows)
        if not s:
            continue

        # GSC: ~250 impressions on head "pdufa calendar/date" terms, zero clicks, position ~20.
        # The title is a label; make it a reason to click. KEYWORD-FIRST deliberately: /calendar
        # ranks #3 on Bing with the phrase at the front, so the ranking phrase keeps its position
        # and the count + cadence go after it. The count is the same row count the lede publishes,
        # so title, sentence and table cannot disagree.
        # Audit 2026-10-16 3c-4: Bing AI share for "fda calendar 2026" slipped five reads running while the title
        # led "2026 FDA PDUFA Calendar". Lead with the query's own words; "PDUFA" stays in the title.
        titles = {
            "readouts":  f"Clinical Trial Readout Calendar: {len(rows)} Dates | pdufa.bio",
        }
        if rel in ("calendar", "decisions"):
            doc = set_snippet(doc, *hub_snippets(rel, rows, counts))
        if rel in titles:
            doc = re.sub(r"(<title[^>]*>).*?(</title>)",
                         lambda m: m.group(1) + titles[rel] + m.group(2), doc, count=1, flags=re.S)
        if rel == "readouts":
            # Audit 2026-10-11 section 1: the live description ended "...Estimated primary-completion
            # windows from." (a pre-fix trim). Bing shows descriptions verbatim; this one is a sentence,
            # under 158 characters, and names the current month so it cannot read as stale.
            td = _eastern_today()
            desc = (f"Clinical trial readouts from {MONTHS[td.month - 1]} {td.year}: drug, company, indication "
                    f"and source. Windows are company guidance or ClinicalTrials.gov estimates. Not advice.")
            doc = re.sub(r'(<meta name="description" content=")[^"]*(")',
                         lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), doc, count=1)
            doc = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                         lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), doc, count=1)
        block = (f'{B}<p style="margin:0 0 14px;font-size:14.5px;line-height:1.75;color:#cfe0f5;'
                 f'max-width:74ch">{html.escape(s)}</p>{E}')

        if B in doc:
            doc = doc.split(B, 1)[0] + block + doc.split(E, 1)[1]
        else:
            # After the freshness stamp if there is one, otherwise straight after the heading.
            anchor = "<!--FRESH:END-->"
            if anchor in doc:
                i = doc.index(anchor) + len(anchor)
            elif "</h1>" in doc:
                i = doc.index("</h1>") + len("</h1>")
            else:
                print(f"  skip /{rel}: no insertion point"); continue
            doc = doc[:i] + block + doc[i:]

        if not a.dry_run:
            open(p, "w", encoding="utf-8").write(doc)
        done += 1
        print(f"  /{rel:<20} {len(rows):>4} rows counted")
        print(f"       {s[:150]}")

    # The homepage last, so it reads the numbers the other pages just published.
    hp = os.path.join(SITE, "index.html")
    s, ahead, dec_2026 = homepage_sentence()
    if s and os.path.exists(hp):
        doc = open(hp, encoding="utf-8", errors="replace").read()
        block = (f'{B}<p style="margin:0 0 16px;font-size:15px;line-height:1.75;color:#cfe0f5;'
                 f'max-width:76ch">{html.escape(s)}</p>{E}')
        if B in doc:
            doc = doc.split(B, 1)[0] + block + doc.split(E, 1)[1]
        else:
            anchor = "<!--FRESH:END-->" if "<!--FRESH:END-->" in doc else "</h1>"
            i = doc.index(anchor) + len(anchor)
            doc = doc[:i] + block + doc[i:]

        # The stat tiles under the CTA were STATIC HTML -- set once by hand and never
        # rebuilt, so on 2026-08-29 the same screen said "52 upcoming FDA decision dates"
        # in this lede and "72 upcoming PDUFAs" in the tile below it, with "128 decided
        # in 2026" against an archive holding 139 (David caught the LNTH symptom of this
        # page's staleness the same day). The tiles now take the SAME numbers this
        # sentence just published; if the tile markup ever changes shape, the subs match
        # nothing and the tiles keep their old values -- so report that loudly instead
        # of silently succeeding.
        n_tiles = 0
        doc, n = re.subn(r'(<span class="stat gld"><b>)[\d,]+(</b><span>upcoming)',
                         rf"\g<1>{ahead}\g<2>", doc, count=1)
        n_tiles += n
        # the tile's label agrees in number with it ("1 upcoming PDUFAs" on 2026-12-23)
        doc = re.sub(r'(<span class="stat gld"><b>[\d,]+</b><span>upcoming PDUFA)s?(</span>)',
                     rf"\g<1>{'' if ahead == 1 else 's'}\g<2>", doc, count=1)
        doc, n = re.subn(r'(<span class="stat grn"><b>)[\d,]+(</b><span>decided in 2026)',
                         rf"\g<1>{dec_2026}\g<2>", doc, count=1)
        n_tiles += n
        try:
            n_study = json.load(open(os.path.join(os.path.dirname(SITE),
                                                  "runup_study_stats.json"),
                                     encoding="utf-8"))["n_events"]
            doc, n = re.subn(r'(<span class="stat"><b>)[\d,]+(</b><span>events in the ru)',
                             rf"\g<1>{n_study:,}\g<2>", doc, count=1)
            n_tiles += n
        except Exception as e:
            # A swallowed exception here already cost one silent miss (json unimported,
            # NameError eaten, tile reported as a markup mismatch). Never mute it again.
            print(f"  !! study tile: {e}")
        if n_tiles < 3:
            print(f"  !! homepage stat tiles: only {n_tiles}/3 matched the expected "
                  f"markup -- the unmatched ones are still showing their OLD numbers")

        dec_doc = open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8", errors="replace").read()
        dec_rows = parse(re.sub(re.escape(B) + ".*?" + re.escape(E), "", dec_doc, flags=re.S))
        if dec_rows:
            doc = set_snippet(doc, *hub_snippets("", dec_rows, counts))

        if not a.dry_run:
            open(hp, "w", encoding="utf-8").write(doc)
        done += 1
        print(f"  /{'':<20} homepage (stat tiles: {n_tiles}/3 refreshed)")
        print(f"       {s[:150]}")

    print(f"\nlede on {done} page(s), {skipped} skipped"
          + (" [dry run]" if a.dry_run else ""))


if __name__ == "__main__":
    main()

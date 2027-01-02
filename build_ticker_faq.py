# -*- coding: utf-8 -*-
"""build_ticker_faq.py -- answer the questions people actually type, in a form Google can lift.

The competitive read is that the hub-page war ("fda calendar 2026") is crowded and we are behind on
authority, while the long tail is empty: no competitor has a per-ticker URL at all, because their
event data lives behind query parameters. The queries nobody is contesting look like:

    when is the SLS phase 3 readout        <- Google's own People-Also-Ask question
    VKTX PDUFA date
    Replimune FDA decision date

Those are questions. Google surfaces question-shaped content through PAA boxes, and PAA eligibility
is driven by FAQPage structured data plus an answer written to be extracted. Zero of our 209 ticker
hubs had FAQPage on them.

Every answer here is generated from data we already hold and can show: the next catalyst and its
date precision, the decision history with outcomes, and the measured run-up. Nothing is written by
hand per ticker, so this cannot drift from the pages it describes.

Two rules that matter more than the schema:

  * ANSWER FIRST, EVIDENCE SECOND. Both Google and the AI assistants lift the first clean sentence.
    A paragraph that warms up before answering gets skipped.
  * NEVER ANSWER WHAT WE DO NOT KNOW. A ticker with no dated catalyst gets an answer that says so.
    Inventing a plausible date is how a site loses the trust that is the entire moat here.

    python build_ticker_faq.py [--dry-run] [--limit N]
"""
import argparse, datetime as dt, glob, html, json, os, re, sys
from held_rows import held as _held  # 2026-12-24

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from refresh_provenance_counts import page_kind  # noqa: E402
from site_dates import eastern_today  # noqa: E402  (RULE 1: "today" is Eastern, not the runner's UTC clock)
try:  # one rule for "past its goal date", shared with the home box and the ticker hubs
    from build_home_past_due import past_due as _past_due  # noqa: E402
except Exception:  # noqa: BLE001
    _past_due = None
_PD = None



def _srblk(doc):
    """The STOCKRUNUP block of a hub, or "" when the hub has none."""
    b = re.search(r"<!--STOCKRUNUP:BEGIN-->(.*?)<!--STOCKRUNUP:END-->", doc, re.S)
    return b.group(1) if b else ""

def past_due_for(tk):
    """The ticker's PDUFA rows whose goal date passed with no decision on record (build_home_past_due rule)."""
    global _PD
    if _PD is None:
        _PD = {}
        try:
            for x in (_past_due() if _past_due else []):
                _PD.setdefault(x["t"], []).append(x)
        except Exception as ex:  # noqa: BLE001
            print(f"  past-due list unavailable: {ex}")
    return _PD.get(str(tk).upper(), [])
_KIND = {}


def decision_kind(tk, day):
    """page_kind() of /fda-decision/<tk>-<day>, the reader /decisions counts with."""
    slug = f"{tk}-{day}"
    if slug not in _KIND:
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        _KIND[slug] = page_kind(open(p, encoding="utf-8", errors="replace").read()) if os.path.exists(p) else "unsourced"
    return _KIND[slug]
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
STATS = os.path.join(HERE, "runup_study_stats.json")
B, E = "<!--TICKERFAQ:BEGIN-->", "<!--TICKERFAQ:END-->"

# Company deep-dives that live at the site root rather than under /ticker/.
# directory -> ticker symbol
STANDALONE = {"vktx": "VKTX", "sls": "SLS"}

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def pretty(d, precision):
    """A date rendered at the precision we actually have. Never invent a day."""
    y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
    if precision == "day":
        return f"{MONTHS[m - 1]} {day}, {y}"
    if precision == "month":
        return f"{MONTHS[m - 1]} {y}"
    if precision == "year":
        return str(y)  # 2026-11-30 (red team): a year window printed as "Q4 2027", a quarter nobody stated
    return f"Q{(m - 1) // 3 + 1} {y}"


def when_of(r):
    """(when, how precise) for a row, at the precision the source gave. 2026-11-30 (red team): 130 hubs said
    "Q4 2027 ... That date is ." for rows guided only to a year or a half-year ("expected in 2027", "2H 2027"):
    pretty() had no year case and the precision phrase had no year entry."""
    dp = r.get("dp") or "day"
    if dp == "day":
        # 2026-12-24 (upkeep red team, ORGO and COGT): a stated day the sponsor itself expects to be extended is not
        # "a confirmed date"; say so in the sponsor's terms (inject_sponsor_caveat.date_caveat, tied to this date).
        try:
            from inject_sponsor_caveat import date_caveat
            note = date_caveat(r)
        except Exception:
            note = ""
        if note:
            return pretty(r["d"], dp), f"the last one stated, and {note}"
        # 2027-01-02 (OMW): a day the company only expects a decision by is not called "a confirmed date"
        import goal_wording as _gw
        _x = _gw.expected_by(r)
        if _x:
            return pretty(r["d"], dp), f"the day by which {_x['who']} expects an FDA decision, not a stated PDUFA goal date"
    if dp != "year":
        return pretty(r["d"], dp), {"day": "a confirmed date", "month": "known to the month only",
                                    "quarter": "known to the quarter only"}.get(dp, "known to the quarter only")
    gw = str((r.get("_d") or {}).get("guided_window") or "")
    hm = re.match(r"^(\d{4})-H([12])$", gw)
    if hm:
        return (f"{'the first' if hm.group(2) == '1' else 'the second'} half of {hm.group(1)}",
                "known to the half-year only")
    wm = re.match(r"^(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})$", gw)
    if wm:
        return (f"between {pretty(wm.group(1), 'month')} and {pretty(wm.group(2), 'month')}",
                "a window, not a specific day")
    return f"sometime in {r['d'][:4]}", "known to the year only"


OUTCOME = {"APPROVAL": "an approval", "CRL": "a Complete Response Letter"}


def short_table(doc):
    """(n, tbody html) of the hub's own run-up study table when it is too short for a median.

    Only inside the STOCKRUNUP block, and only below build_stock_runup's MIN_N_FOR_MEDIAN (3), so
    a phrase elsewhere on the page or a reworded median line can never turn a 12-row table into
    "too few for a meaningful median".
    """
    blk = re.search(r"<!--STOCKRUNUP:BEGIN-->(.*?)<!--STOCKRUNUP:END-->", doc, re.S)
    if not blk:
        return None
    m = re.search(r"FDA decisions in the run-up study \(n=(\d+)\)</div>(.*?)</tbody>",
                  blk.group(1), re.S)
    if not m or "no median is shown" not in blk.group(1) or not 1 <= int(m.group(1)) < 3:
        return None
    return int(m.group(1)), m.group(2)


def move(pct):
    """'+51.7%' -> '51.7% above', '-15.6%' -> '15.6% below', '+0.0%' -> 'level with'."""
    v = pct.strip("%+-")
    if float(v) == 0:
        return "level with"
    return f"{v}% {'below' if pct.startswith('-') else 'above'}"


def study_rows(doc, tk):
    """The run-up sentence for a hub whose study table is too short for a median.

    Red team 2026-11-30: 87 hubs showed a table of their own measured study decisions (n=1 or 2),
    yet the FAQ below it said "We have no measured history for KPTI itself", because only the
    median sentence was read and a short table prints none. This reads the table's own rows, so
    the answer quotes exactly the figures shown above it. "T-120 to eve" is the close on the last
    trading session before the decision (often a Friday), so the sentence says that, not "the day
    before". Outcomes are the study's own labels, and many study rows have no decision page, so
    they are given as "recorded in the study as". Returns "" when there is no such table and None
    when a table is there but a row does not parse: main then asks no run-up question at all,
    because the cohort fallback would deny the history the table shows.
    """
    t = short_table(doc)
    if not t:
        return ""
    n, body = t
    parts = []
    for r in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
             for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) != 4 or not re.fullmatch(r"20\d\d-\d\d-\d\d", c[0]) or c[1] not in OUTCOME \
                or not all(re.fullmatch(r"[+-]\d+(?:\.\d)?%|0\.0%", x) for x in c[2:]):
            # 2026-12-24: a zero now prints as "0.0%", with no sign (PR 911); the old pattern needed a sign, so a
            # row with a zero no longer parsed and the hub lost its run-up answer (GLPG, INO, ONC, SIGA, SPRO).
            return None
        parts.append(f"into its {pretty(c[0], 'day')} decision, recorded in the study as "
                     f"{OUTCOME[c[1]]}, the stock closed {move(c[2])} its T-120 baseline on the last "
                     f"trading day before it, and its highest close in that window was "
                     f"{move(c[3])} the baseline")
    if len(parts) != n:
        return None
    head = (f"{tk} has 1 FDA decision in our run-up study." if n == 1 else
            f"{tk} has {n} FDA decisions in our run-up study, too few for a meaningful median.")
    body = "; ".join(parts)
    return f"{head} {body[0].upper()}{body[1:]}."


def company_of(html_doc, tk):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html_doc, re.S)
    if not m:
        return tk
    name = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
    name = re.sub(r"\s+", " ", name).strip()
    name = re.split(r"\s+FDA\b|\s*\(", name)[0].strip()
    return name or tk


def faqs(tk, company, rows, decisions, runup, cohort):
    today = eastern_today().isoformat()
    out = []

    # 1. The timing question. This is the query.
    upcoming = sorted([r for r in rows if (r.get("d") or "") >= today
                       and str(r.get("st") or "").lower() not in ("decided", "withdrawn", "reported", "ended")
                       and not _held(r)],   # 2026-12-24 (held_rows.py): a held row is not the next catalyst
                      key=lambda r: r["d"])
    # 2026-11-30 (live check): a readout reported today keeps today's date, so /ticker/SLGL answered "the next catalyst
    # is SGT-610 ... That date is a confirmed date" hours after Sol-Gel released the results. Reported/ended rows are
    # results, not catalysts ahead.
    # 2026-11-27 (Savara): a goal date that has passed with no decision is the first thing a reader asking "when is the
    # next FDA decision" needs. /ticker/SVRA answered "June 2027 ... Molgramostim (readout)" and left out the pending
    # MOLBREEVI BLA, whose Nov 22 goal had passed (Savara said Nov 20 the FDA would not act by it). State it first.
    overdue = past_due_for(tk)
    if overdue:
        parts = []
        for x in overdue:
            s = (f"The FDA goal date for {x['drug']} was {pretty(x['goal'], x.get('dp') or 'day')} and has passed "
                 f"with no FDA decision on record as of {pretty(today, 'day')}")
            if x.get("miss_date") and x.get("miss_text"):
                who = company if company and str(company).upper() != str(tk).upper() else "the sponsor"
                s += (f"; on {pretty(x['miss_date'], 'day')} {who} said the FDA would not act by that date"
                      + (" and that the review is ongoing" if "ongoing" in x["miss_text"].lower() else ""))
            parts.append(s + ".")
        nxt = ""
        if upcoming:
            n = upcoming[0]
            raw = str(n.get("type") or "catalyst")
            typ = raw.upper() if raw.lower() == "pdufa" else raw.lower()
            nm = n.get("name") or "an undisclosed program"
            nxt = (f" The next dated catalyst on our calendar is {nm if typ.lower() in nm.lower() else f'{nm} ({typ})'}"
                   f", {when_of(n)[0]}.")
        out.append((
            f"When is the next FDA decision or readout for {company} ({tk})?",
            f"No new FDA goal date is on record. {' '.join(parts)}{nxt} Dates are taken from FDA notices, company filings "
            f"or ClinicalTrials.gov, and we do not publish a specific day when the source only gives a month or a "
            f"quarter."))
    elif upcoming:
        n = upcoming[0]
        when, conf = when_of(n)
        when = when[:1].upper() + when[1:]

        # Everything sharing the earliest date, not just whichever sorted first. SELLAS has its
        # Phase 2 AML readout and its REGAL Phase 3 both guided to Q4 2026, and the tiebreak was
        # arbitrarily naming the Phase 2 -- so the answer buried the Phase 3 that "when is the SLS
        # phase 3 readout", the People-Also-Ask question this page exists to win, is asking about.
        same = [r for r in upcoming if r["d"] == n["d"]]

        def label(r):
            # "PDUFA" is an acronym and looks illiterate lowercased. This text is written to be
            # lifted verbatim into a search result or an assistant answer, so the copy has to hold
            # up out of context.
            raw = str(r.get("type") or "catalyst")
            typ = raw.upper() if raw.lower() == "pdufa" else raw.lower()
            nm = r.get("name") or "an undisclosed program"
            return nm if typ.lower() in nm.lower() else f"{nm} ({typ})"

        if len(same) > 1:
            body = (f"{company} has {len(same)} catalysts guided to that date: "
                    f"{'; '.join(label(r) for r in same)}. That date is {conf}.")
        else:
            # Not "{company}'s": most of these names end in s ("Viking Therapeutics's"), and the
            # possessive reads badly for exactly the sentence most likely to be quoted.
            body = f"The next catalyst for {company} is {label(n)}. That date is {conf}."

        rest = len(upcoming) - len(same)
        extra = ("" if not rest else
                 f" One further catalyst is scheduled after it." if rest == 1 else
                 f" {rest} further catalysts are scheduled after it.")
        out.append((
            f"When is the next FDA decision or readout for {company} ({tk})?",
            f"{when}. {body}{extra} Dates are taken from FDA notices, company filings or "
            f"ClinicalTrials.gov, and we do not publish a specific day when the source only gives "
            f"a month or a quarter."))
    else:
        out.append((
            f"When is the next FDA decision for {company} ({tk})?",
            f"{company} has no dated FDA catalyst on our calendar right now. That means no "
            f"scheduled decision or readout date has been published in a source we can point to, "
            f"not that none exists. We would rather say that than estimate one."))

    # 2. History. Answers "has X been approved before".
    if decisions:
        # 2026-11-18 (design red team, change 5): an outcome inferred from the price move, or one whose decision page
        # cites no source, is reported apart from the sourced ones, never counted as an approval or a CRL
        good = [d for d in decisions if decision_kind(d[0], d[1]) == "sourced"]
        other = len(decisions) - len(good)
        ap = sum(1 for _, _, o in good if o == "ap")
        crl = len(good) - ap
        parts = []
        if good:
            parts.append(f"{ap} approval(s) and {crl} Complete Response Letter(s) read from a cited source")
        if other:
            parts.append(f"{other} whose outcome was inferred from the stock's move or whose page cites no source "
                         f"yet, marked Inferred or Unsourced")
        ans = f"Yes, {len(decisions)} in our archive: " + ", and ".join(parts) + "."
        if good:
            last_t, last_d, last_o = good[0]
            ans += (f" The most recent with a cited source was on {pretty(last_d, 'day')} and was "
                    f"{'an approval' if last_o == 'ap' else 'a Complete Response Letter'}.")
        _nopx = any("closes through the decision day are not loaded yet" in
                    (open(os.path.join(SITE, "fda-decision", f"{d[0]}-{d[1]}", "index.html"), encoding="utf-8").read()
                     if os.path.exists(os.path.join(SITE, "fda-decision", f"{d[0]}-{d[1]}", "index.html")) else "")
                    for d in decisions)
        ans += (" Each one has its own page, which names its source document or says plainly that it has none, "
                + ("and gives the share-price reaction we measured where daily closes are loaded."
                   if _nopx else "and gives the share-price reaction we measured."))
        out.append((f"Has {company} ({tk}) had an FDA decision before?", ans))

    # 3. The run-up question, answered with measurement rather than opinion.
    if runup:
        out.append((
            f"How has {tk} stock moved into its FDA decisions?",
            f"Measured from this company's own daily closing prices: {runup} These are historical "
            f"measurements of what already happened, not forecasts, and we publish no price targets "
            f"or probability of approval."))
    elif cohort:
        out.append((
            f"How do stocks like {tk} move into an FDA decision?",
            f"We have no measured history for {tk} itself. Across the whole study of "
            f"{cohort.get('n_events', 0):,} FDA decisions, the median stock rose "
            f"{cohort.get('T-120_peak_median_pct', 0):.1f}% at its best point in the 120 trading "
            f"days before the decision, but was only "
            f"{cohort.get('T-120_T-1_median_pct', 0):.1f}% higher the day before it. Most of the "
            f"move happened before the answer arrived and was largely given back."))

    # 4. Provenance. The differentiator, stated plainly.
    out.append((
        f"Where does this {tk} data come from?",
        f"FDA publications, company filings with the SEC, company press releases and "
        f"ClinicalTrials.gov, with share prices measured from daily closing data. Each FDA decision "
        f"links its own page, which names its source or says plainly that it has none. Where an "
        f"outcome was inferred from the price reaction rather than read from a filing, it is marked "
        f"Inferred wherever it is listed."))

    return out


def render(items):
    body = "".join(
        f'<details style="border-top:1px solid var(--line);padding:11px 0">'
        f'<summary style="cursor:pointer;font-weight:600;color:#eef4fc;font-size:14px"'
        f'>{esc(q)}</summary>'
        f'<p style="margin:8px 0 0;font-size:13.5px;line-height:1.75;color:var(--mut2)">'
        f'{esc(a)}</p></details>' for q, a in items)
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
    return (f'{B}<section style="margin:26px 0">'
            f'<h2 style="font-size:17px;margin:0 0 6px">Common questions</h2>{body}'
            f'</section>'
            f'<script type="application/ld+json">{json.dumps(ld, separators=(",", ":"))}</script>'
            f'{E}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()

    src = open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(re.search(r"export default (\[.*\])", src, re.S).group(1))
    by_tk = {}
    for r in rows:
        if r.get("t"):
            by_tk.setdefault(str(r["t"]).upper(), []).append(r)

    cohort = {}
    if os.path.exists(STATS):
        try:
            cohort = json.load(open(STATS, encoding="utf-8"))
        except Exception:
            pass

    dec_by_tk = {}
    darch = os.path.join(SITE, "decisions", "index.html")
    if os.path.exists(darch):
        dh = open(darch, encoding="utf-8", errors="replace").read()
        seen = set()
        for m in re.finditer(r'href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"', dh):
            key = (m.group(1), m.group(2))
            if key in seen:
                continue
            seen.add(key)
            tail = dh[m.end():m.end() + 160].lower()
            dec_by_tk.setdefault(m.group(1), []).append(
                (m.group(1), m.group(2), "crl" if ("crl" in tail or "complete response" in tail)
                 else "ap"))
    for v in dec_by_tk.values():
        v.sort(key=lambda x: x[1], reverse=True)

    pages = sorted(glob.glob(os.path.join(SITE, "ticker", "*", "index.html")))

    # The two flagship deep-dives do not live under /ticker/. /vktx is 301'd to from /ticker/VKTX
    # and /sls is linked from the nav, so the glob above missed both -- which meant the single most
    # valuable page we own for "when is the SLS phase 3 readout" (Google's own People-Also-Ask
    # question, quoted in the competitive brief) had no FAQPage on it at all.
    pages += [os.path.join(SITE, d, "index.html") for d in STANDALONE
              if os.path.exists(os.path.join(SITE, d, "index.html"))]
    if a.limit:
        pages = pages[:a.limit]

    n = 0
    for p in pages:
        d = os.path.basename(os.path.dirname(p))
        tk = STANDALONE.get(d, d.upper())
        doc = open(p, encoding="utf-8", errors="replace").read()

        # Pull the measured run-up sentence straight off the page, so the FAQ can never disagree
        # with the table above it.
        # Unescape after stripping tags. The page text is already HTML-escaped, and escaping it a
        # second time on the way out rendered "company&#x27;s" as literal punctuation-gibberish in
        # both the visible answer and the JSON-LD an assistant would quote.
        runup = ""
        m = re.search(r"Median across these (\d+) decisions:.*?</div>", _srblk(doc), re.S)
        if m:
            runup = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(0)))).strip()
            runup = runup.split("A median over")[0].strip()
        # 2026-12-22: read the live sentence from the STOCKRUNUP block only. Searched across the whole page, it
        # found this FAQ's own earlier answer, so the 2026-11-09 run-up stayed in the FAQ (and its JSON-LD) on 20
        # hubs after build_stock_runup stopped drawing the box: the FAQ quoted itself.
        elif "Since its T-120 baseline" in _srblk(doc):
            mm = re.search(r"Since its T-120 baseline.*?</div>", _srblk(doc), re.S)
            if mm:
                runup = html.unescape(
                    re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", mm.group(0)))).strip()[:320]
        # A hub can show both a live run-up into its next decision and a short table of past ones;
        # the answer then quotes both, so neither figure on the page goes unanswered.
        hub_cohort = cohort
        if not m:
            few = study_rows(doc, tk)
            if few is None:
                # A short table is on the page but a row did not parse: say nothing rather than
                # let the cohort answer claim the company has no measured history.
                print(f"  {tk}: run-up table did not parse, run-up question left out")
                hub_cohort = None
            runup = " ".join(x for x in (runup, few) if x)

        items = faqs(tk, company_of(doc, tk), by_tk.get(tk, []), dec_by_tk.get(tk, []),
                     runup, hub_cohort)
        block = render(items)

        if B in doc:
            doc = doc.split(B, 1)[0] + block + doc.split(E, 1)[1]
        else:
            anchor = '<div class="legal"'
            if anchor not in doc:
                anchor = "<footer"
            if anchor not in doc:
                continue
            doc = doc.replace(anchor, block + anchor, 1)

        if not a.dry_run:
            open(p, "w", encoding="utf-8").write(doc)
        n += 1

    print(f"FAQ blocks on {n} ticker hub(s), FAQPage schema included"
          + (" [dry run]" if a.dry_run else ""))


if __name__ == "__main__":
    main()

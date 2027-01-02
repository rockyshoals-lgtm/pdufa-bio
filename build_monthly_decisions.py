# -*- coding: utf-8 -*-
"""/fda-this-month -- the month's FDA decisions as dated SENTENCES, rebuilt daily.

Strategy audit 2026-09-05b section 3: Pharmacy Times' "8 PDUFA Dates to Watch" is a
prose walk through the quarter, published Aug 21, already cited by Google's AI
Overview -- while our better-sourced dates sit in a table extractors skip. This page
is the same shape generated from the dataset: every date a sentence, every sentence
linked to its event row, decided outcomes stated in words, precision honesty kept
(month/quarter rows say so instead of inventing a day). Evergreen URL so authority
accrues; the daily rebuild is what makes it better than a frozen article.
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
# Audit 09-05 (0800 slot) P2-7: every date a page prints is the EASTERN calendar date of
# the build, from one shared function (site_dates.py), never the runner's UTC clock.
import sys as _sys; _sys.path.insert(0, HERE)
from site_dates import eastern_today as _eastern_today
from site_dates import eastern_stamp as _eastern_stamp
from site_windows import is_day, window_label_long   # one owner for how a non-day date is written

SITE = os.path.join(HERE, "pdufa_site_src")
OUT = os.path.join(SITE, "fda-this-month")
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def esc(s):
    return html.escape(str(s), quote=False)


def load_rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def ev_sentence(r, decided=False):
    tk = str(r.get("t") or "").upper()
    # A partner-held application is one FDA decision listed under two tickers. Counting it
    # twice made /fda-this-month read "8 remain" against /calendar's 7 (audit 09-06 NEW-3,
    # zilurgisertib: Incyte filed the NDA, Mirum in-licensed worldwide rights in May 2026).
    partners = r.get("_partners") or []
    tk_label = " / ".join([tk] + [p for p in partners if p != tk])
    from drug_names import display_name   # 2026-12-23: the approved brand in front (KLADGLO, ZENDDMYA)
    name = display_name(r) or str(r.get("name") or "the application").strip()
    company = str(r.get("company") or "").strip()
    who = (f"{esc(name)}"
           + (f" ({esc(company)}, {esc(tk_label)})" if company else f" ({esc(tk_label)})"))
    ind = str((r.get("_d") or {}).get("indication") or "").strip()
    if ind[:1].isupper() and ind[1:2].islower():
        ind = ind[0].lower() + ind[1:]          # "in adult patients", not "in Adult patients" (red team 10-04)
    # Red team 2026-11-01: indications that already open with a preposition or regimen word published
    # "in in combination with..." and "in with BCG..." -- no extra "in" before those.
    lead = re.match(r"(?i)(in|with|for|as|after|plus|and|to)\b", ind)
    # 2026-11-25: an indication that opens with a verb ("reduce the occurrence of surgical site infections", PYPD
    # Bacfenssi) published "in reduce the occurrence ..."; it takes "to".
    verb = re.match(r"(?i)(reduce|prevent|treat|lower|delay|improve|maintain|increase|decrease)\b", ind)
    ind_txt = (f" {esc(ind)}" if lead else f" to {esc(ind)}" if verb else f" in {esc(ind)}") if ind else ""
    d = str(r.get("d") or "")
    day = dt.date.fromisoformat(d)
    href = str(r.get("url") or f"/ticker/{tk}")
    # Audit 09-20 P0-B: the dataset keeps a coarse row's `d` as the END of its window (the API
    # nulls `date` unless precision is day). This renderer read `d` as a goal DAY and wrote
    # "Ahead of its September 30 goal date" for TAK, PFE, PTGX (sponsor-stated Q3) and
    # "November 30" for BAYRY (withdrawn 09-14, no Bayer filing states it). A window is a span,
    # not a point: site_windows owns the label, and no earliness is ever stated against it.
    coarse = not is_day(r)
    win = window_label_long(r) if coarse else ""
    if decided:
        oc = str(r.get("oc") or "").strip()
        dcd = str(r.get("dcd") or "")[:10]
        page_dcd = dcd                     # the decision page's slug keeps the announcement day
        # 2026-09-26: the FDA's own action date (Drugs@FDA / letter) where held, not the day the
        # sponsor announced it (MRK WINREVAIR: FDA Sep 21, Merck's release Sep 22).
        _fd = str((r.get("_d") or {}).get("fda_action_date") or "")
        if re.match(r"^\d{4}-\d{2}-\d{2}$", _fd) and not (r.get("_d") or {}).get("decision_date_unsourced"):
            dcd = _fd
        when = ""
        if re.match(r"^\d{4}-\d{2}-\d{2}$", dcd):
            dd = dt.date.fromisoformat(dcd)
            # 2026-12-30 (year-end audit): January 2027's page read "Ahead of its January 4 goal date, on September 16,
            # the FDA approved ..." for a 2026 decision. A decision day in another year than the goal carries its year.
            ddt = f"{MONTHS[dd.month]} {dd.day}" + (f", {dd.year}" if dd.year != day.year else "")
            when = f"On {ddt}"
            if (r.get("_d") or {}).get("decision_date_unsourced"):
                # Audit 09-20 P0-A: an announcement day is not an FDA action day.
                when = (f"As announced by the sponsor on {ddt} (the filing "
                        f"does not state the day the agency acted)")
            elif coarse:
                when = (f"On {ddt}, within the window the sponsor had "
                        f"given ({win}; no goal day was published)")
            # OBS-1: a row counted in this month by its GOAL date may have been decided in
            # an earlier month, which is the normal case (the FDA is not obliged to use its
            # full clock). Say why it is here rather than leaving two dates unexplained.
            elif d and dcd < d:
                when = (f"Ahead of its {MONTHS[day.month]} {day.day} goal date, on "
                        f"{ddt}")
        else:
            when = (f"Within the window the sponsor gave ({win})" if coarse
                    else f"By its {MONTHS[day.month]} {day.day} goal date")
        if oc.lower() == "approved":
            verb = "approved"
        elif oc.upper() == "CRL":
            verb = "issued a Complete Response Letter for"
        elif oc.lower().startswith("not approvable"):
            # 2026-11-17 currency audit: NVCR's PMA Not Approvable Letter read "the FDA acted on" -- the outcome
            # was in the row and the sentence dropped it. A device PMA letter is named as what it is, not as a CRL.
            verb = "issued a Not Approvable Letter for"
        else:
            verb = "acted on"
        link = f"/fda-decision/{tk}-{(page_dcd if decided else '') or dcd or d}"
        return (f'<p>{when}, the FDA {verb} <a class="lit" href="{esc(link)}">{who}</a>'
                f"{ind_txt}.</p>")
    # 2026-11-21 (Savara): the sponsor has said the FDA will not act by this goal date (hand ledger, sourced)
    try:
        _led = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_goal_date_passed.json"),
                              encoding="utf-8")).get("passed", [])
    except Exception:  # noqa: BLE001
        _led = []
    _miss = next((e for e in _led if e.get("announced_miss_date")
                  and str(href).rstrip("/") == "/pdufa/" + str(e.get("slug"))), None)
    if _miss:
        _md = dt.date.fromisoformat(_miss["announced_miss_date"])
        return (f'<p><b>{MONTHS[day.month]} {day.day}</b>: the FDA goal date for '
                f'<a class="lit" href="{esc(href)}">{who}</a>{ind_txt}. On {MONTHS[_md.month]} {_md.day} the sponsor '
                f"said the FDA will not act by that date; the review is ongoing.</p>")
    import goal_wording as _gw
    _x = _gw.expected_by(r)
    if _x:
        # 2027-01-02 (OMW): the company only expects a decision by this day; it names no PDUFA goal date
        return (f'<p><b>{MONTHS[day.month]} {day.day}</b>: {esc(_x["who"])} expects an FDA decision on '
                f'<a class="lit" href="{esc(href)}">{who}</a>{ind_txt} by this day. It has not called it a PDUFA '
                f"goal date; the agency can act earlier or later.</p>")
    return (f'<p><b>{MONTHS[day.month]} {day.day}</b>: the FDA is due to decide on '
            f'<a class="lit" href="{esc(href)}">{who}</a>{ind_txt}. That is the goal '
            f"date; the agency can act earlier or extend it.</p>")


def merge_partners(rows):
    """One application listed under several tickers is ONE decision. Group on (goal date,
    normalized drug name); the first ticker keeps the row and the rest become _partners.

    Audit 09-06 NEW-3/OBS-1: without this, PFE+ROIV (brepocitinib) and INCY+MIRM
    (zilurgisertib) each counted twice here while /calendar rendered them as one row, so
    the two pages disagreed on every September number. Same convention as the calendar's
    multi-ticker label ("JAZZ / ONC / ZYME")."""
    def key(r):
        # Audit 09-20 item 4: the parenthesis was being stripped BEFORE the split on it, so
        # "Zilurgisertib (licensed to Mirum; MIRM holds the NDA)" and "zilurgisertib" never
        # merged and the lede counted three dates for two decisions. Split first, then
        # normalise, then take the first token: the molecule.
        nm = re.split(r"\s*[\(\-:]", str(r.get("name") or "").lower())[0]
        nm = re.sub(r"[^a-z0-9]+", " ", nm).strip()
        return (str(r.get("d") or ""), nm[:28])
    seen, out = {}, []
    for r in rows:
        k = key(r)
        if k in seen and k[1]:
            seen[k].setdefault("_partners", []).append(str(r.get("t") or "").upper())
            continue
        c = dict(r)
        seen[k] = c
        out.append(c)
    return out


def month_events(rows, y, m):
    """Membership is by GOAL DATE, the same rule /calendar uses (audit 09-06 OBS-1).

    /fda-this-month used to count a decision in the month it was ANNOUNCED, so September
    read 10/2/8 while /calendar read 13/6/7 for the same month -- both defensible, two
    pages disagreeing. A decision that came early still belongs to the month of its goal
    date; the sentence says it was decided ahead of that date. Archive-only decisions have
    no goal date and are keyed by their decision date, exactly as the calendar restores them."""
    pre = f"{y}-{m:02d}"
    day_up, coarse, decided = [], [], []
    for r in merge_partners([x for x in rows if x.get("type") == "PDUFA"]):
        d = str(r.get("d") or "")
        st = str(r.get("st") or "").lower()
        dcd = str(r.get("dcd") or "")[:10]
        if st == "withdrawn":       # 2026-10-09: no decision is coming; rendered in its own section
            continue
        if st == "decided":
            key = d if d.startswith(pre) else (dcd if re.match(r"^\d{4}-\d{2}", dcd) else "")
            if key.startswith(pre):
                decided.append(r)
            continue
        if not d.startswith(pre):
            continue
        if (r.get("dp") or "day") == "day":
            day_up.append(r)
        else:
            coarse.append(r)
    day_up.sort(key=lambda r: r.get("d") or "")
    decided.sort(key=lambda r: str(r.get("dcd") or r.get("d") or ""))
    return day_up, coarse, decided


def archive_only_decisions(y, m, have):
    """Decisions in the /fda-decision archive for this month that have NO dataset row
    (the camizestrant class: approved with no tracked event). Rendered from the
    archive page's own answer-format title, so nothing is claimed twice."""
    out = []
    droot = os.path.join(SITE, "fda-decision")
    if not os.path.isdir(droot):
        return out
    pre = f"{y}-{m:02d}"
    for slug in os.listdir(droot):
        mm = re.match(r"^([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", slug)
        if not mm or not mm.group(2).startswith(pre) or (mm.group(1), mm.group(2)) in have:
            continue
        p = os.path.join(droot, slug, "index.html")
        if not os.path.isfile(p):
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        mt = re.search(r"<title>([^<]+)</title>", doc)
        ttl = html.unescape(mt.group(1)) if mt else ""
        md = re.search(r"^(.*?)\s+(Approved|CRL|Withdrawn)\b", ttl)
        if not md:
            continue
        out.append({"t": mm.group(1), "d": mm.group(2), "dcd": mm.group(2),
                    "oc": "Approved" if md.group(2) == "Approved" else md.group(2),
                    "name": md.group(1).strip(), "company": "",
                    "url": f"/fda-decision/{slug}"})
    return out


def fda_days(rows, today, span=45):
    """Audit 2026-10-03 item 3.1: what the FDA approved, per day, by the FDA's OWN action date (API rows'
    fda_action_date, and archive pages dated by Drugs@FDA), over the last `span` days. Co-listed partner
    rows are one FDA action (same record + date). JUVMO sits under September 25 (the letter), not 28."""
    from drug_names import clean_drug_name
    acts = {}
    for r in rows:
        d = r.get("_d") or {}
        fd = str(d.get("fda_action_date") or "")
        if r.get("type") != "PDUFA" or str(r.get("oc") or "") != "Approved" or not re.match(r"^\d{4}-\d{2}-\d{2}$", fd):
            continue
        if d.get("decision_date_unsourced"):
            continue
        k = (d.get("fda_action_record") or d.get("fda_action_source_url") or r.get("id"), fd)
        e = acts.setdefault(k, {"date": fd, "name": clean_drug_name(r.get("name")), "tks": [],
                                "page": f"/fda-decision/{str(r.get('t')).upper()}-{r.get('dcd')}",
                                "rec": d.get("fda_action_record") or "", "url": d.get("fda_action_source_url") or ""})
        e["tks"].append(str(r.get("t") or "").upper())
    ap = os.path.join(HERE, "_fda_action_archive.json")
    for slug, e0 in (json.load(io.open(ap, encoding="utf-8")) if os.path.exists(ap) else {}).items():
        mm = re.match(r"([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", slug)
        if not (mm and e0.get("date")) or not os.path.exists(os.path.join(SITE, "fda-decision", slug, "index.html")):
            continue
        k = (e0.get("record") or e0.get("source_url"), e0["date"])
        e = acts.setdefault(k, {"date": e0["date"], "name": clean_drug_name(e0.get("name")), "tks": [],
                                "page": f"/fda-decision/{slug}", "rec": e0.get("record") or "", "url": e0.get("source_url") or ""})
        if mm.group(1) not in e["tks"]:
            e["tks"].append(mm.group(1))
    out = {}
    for e in acts.values():
        if 0 <= (today - dt.date.fromisoformat(e["date"])).days <= span:
            out.setdefault(e["date"], []).append(e)
    return out


def main():
    rows = load_rows()
    today = _eastern_today()
    y, m = today.year, today.month
    ny, nm = (y, m + 1) if m < 12 else (y + 1, 1)
    mon = f"{MONTHS[m]} {y}"
    nmon = f"{MONTHS[nm]} {ny}"

    up, coarse, dec = month_events(rows, y, m)
    have = {(str(r.get("t") or "").upper(), str(r.get("dcd") or r.get("d") or "")[:10])
            for r in dec}
    dec += archive_only_decisions(y, m, have)
    dec.sort(key=lambda r: str(r.get("dcd") or r.get("d") or ""))
    up2, coarse2, _ = month_events(rows, ny, nm)

    ahead = [r for r in up if str(r.get("d")) >= today.isoformat()]
    # Audit 09-20 item 4: count DATES and DECISIONS, never rows. `ahead` is already one row per
    # decision (merge_partners); the number of distinct days can be smaller still.
    n_dates = len({str(r.get("d")) for r in ahead})
    n_dec = len(ahead)
    remain = (f"{n_dates} FDA decision date{'s' if n_dates != 1 else ''}"
              + (f" (covering {n_dec} decisions)" if n_dec != n_dates else ""))
    # 2027-01-01: rows belong to the month of their GOAL date, so "23 December 2026 decisions have already been made" and
    # "23 FDA decisions so far in December 2026" counted decisions the FDA made in September to November. The count is
    # now of decisions due in the month, and says how many of them came before the month began.
    # 2027-01-01 (OMW): "before the month began" is said of the FDA's decision, so it is measured on the FDA's action day
    # where an FDA record holds it (an action on the last day of a month announced on the 1st was counted as in-month).
    def _act(r):
        _d = r.get("_d") or {}
        _f = str(_d.get("fda_action_date") or "")[:10]
        return _f if (re.match(r"^\d{4}-\d{2}-\d{2}$", _f) and not _d.get("decision_date_unsourced")) \
            else str(r.get("dcd") or "9999")[:10]
    early = sum(1 for r in dec if _act(r) < f"{y}-{m:02d}-01")
    cnt = f"{len(dec)} decision{'s' if len(dec) != 1 else ''} on it {'have' if len(dec) != 1 else 'has'} already been made"
    if early:
        cnt += (", before the month began" if len(dec) == 1 else ", both before the month began" if early == len(dec) == 2
                else ", all before the month began" if early == len(dec) else f", {early} of them before the month began")
    made = cnt if dec else "no decision on it has been made yet"
    intro = (f"{remain} remain{'s' if n_dates == 1 else ''} on the {mon} calendar, and {made}. "
             f"Every date below comes from a company filing or FDA notice "
             f"and links its event record. The FDA publishes no forward calendar of "
             f"these dates. Rebuilt from the dataset and updated {_eastern_stamp()}.")
    # 2026-11-27 (run 577): late in a month nothing on this page changed from one day to the next, so its
    # content-change date stayed on the day before and tests/test_one_date_per_page.py blocked the deploy. The
    # page is rebuilt daily and says so; the build's Eastern date is now in its own text, as on /calendar.

    dec_html = "".join(ev_sentence(r, decided=True) for r in dec) or \
        f"<p>No {mon} decision is in the record yet.</p>"
    up_html = "".join(ev_sentence(r) for r in ahead) or \
        (f"<p>No day-precision PDUFA date remains on the {mon} calendar.</p>")
    # 2026-10-09 (audit P0, MRK I-DXd): an application the sponsor WITHDREW is neither still ahead
    # nor decided. It gets its own dated, sourced line and never enters a count above.
    def _long(iso):
        dd = dt.date.fromisoformat(iso)
        return f"{MONTHS[dd.month]} {dd.day}, {dd.year}"
    wd = []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st") or "").lower() != "withdrawn":
            continue
        x = r.get("_d") or {}
        wdd, gd = str(x.get("withdrawn_date") or "")[:10], str(r.get("d") or "")[:10]
        if not (gd.startswith(f"{y}-{m:02d}") or wdd.startswith(f"{y}-{m:02d}")):
            continue
        if not (re.match(r"^\d{4}-\d{2}-\d{2}$", wdd) and re.match(r"^\d{4}-\d{2}-\d{2}$", gd)):
            continue
        src = x.get("withdrawn_source_url") or ""
        wd.append(f'<p><a class="lit" href="{esc(str(r.get("url") or "/calendar"))}">{esc(str(r.get("name") or ""))}</a> '
                  f'({esc(str(r.get("t") or "").upper())}): the application was withdrawn by the sponsor on '
                  f'{_long(wdd)}, before its {_long(gd)} goal date. No FDA decision was issued'
                  + (f' (<a href="{esc(src)}" rel="noopener">sponsor release</a>)' if src else "") + ".</p>")
    if wd:
        up_html += f"<h2>Withdrawn before a decision</h2>{''.join(wd)}"
    coarse_html = ""
    if coarse:
        names = "; ".join(
            f'<a class="lit" href="{esc(str(r.get("url") or "/calendar"))}">'
            f'{esc(str(r.get("name") or r.get("t")))}</a> ({esc(str(r.get("t") or "").upper())})'
            for r in coarse)
        coarse_html = (f"<p>Also expected this month, without a company-disclosed day: "
                       f"{names}. Where the source gives only a month or quarter, we say "
                       f"so instead of inventing a day.</p>")
    nxt_html = ""
    if up2:
        nxt = "".join(ev_sentence(r) for r in up2[:10])
        nxt_html = f"<h2>Looking ahead to {esc(nmon)}</h2>{nxt}"
        if len(up2) > 10:
            nxt_html += (f'<p>Plus {len(up2) - 10} more on the '
                         f'<a class="lit" href="/calendar">full calendar</a>.</p>')

    fdd = fda_days(rows, today)
    fda_html = ""
    if fdd:
        lines = []
        for day_ in sorted(fdd, reverse=True):
            dd = dt.date.fromisoformat(day_)
            its = "; ".join(f'<a class="lit" href="{esc(e["page"])}">{esc(e["name"])}</a> ({esc("/".join(e["tks"]))}'
                            + (f', <a href="{esc(e["url"])}" rel="noopener">{esc(e["rec"])}</a>' if e["url"] and e["rec"] else "")
                            + ")" for e in fdd[day_])
            lines.append(f'<p id="fda-{day_}"><b>{MONTHS[dd.month]} {dd.day}, {dd.year}</b>: the FDA approved {its}.</p>')
        fda_html = ("<h2>What the FDA approved, by FDA action date (last 45 days)</h2>"
                    "<p class=\"note\">Dated by the FDA's own record (the approval letter, Drugs@FDA or the FDA's approval notice), not the "
                    "company's announcement. These are approvals pdufa.bio tracks; "
                    "<a href=\"/fda-approvals\">every FDA approval by date</a> is listed by month. "
                    "Every letter: <a href=\"/fda-approval-letters\">FDA approval letters</a>.</p>"
                    + "".join(lines))

    title = f"What the FDA Decides in {mon}: PDUFA Dates in Plain Language | pdufa.bio"
    # 2026-11-26 (Google Search Console, 28 days to Nov 24): this page drew 353 impressions at position 6.1 and one
    # click, and late in the month its snippet opened "0 FDA decision dates remain in November 2026". The description
    # now leads with the month's decisions when none remain, and names next month's dated decisions either way.
    nxt_s = (f"{len(up2)} more decision{'s are' if len(up2) != 1 else ' is'} dated for {nmon}" if up2 else "")
    if n_dates:
        first_up = ahead[0]
        from drug_names import clean_drug_name as _cdn
        nm = re.split(r"\s+-\s+|\s*\(|:\s", _cdn(first_up.get("name")))[0].strip()
        fd = dt.date.fromisoformat(str(first_up["d"]))
        desc = (f"{remain} remain{'s' if n_dates == 1 else ''} in {mon}"
                + (f", next {nm} ({str(first_up.get('t')).upper()}) on {MONTHS[fd.month]} {fd.day}" if nm and len(nm) <= 40 else "")
                + (f"; {len(dec)} on the month's calendar already decided" if dec else "")
                + (f"; {len(up2)} dated for {nmon}" if up2 else "") + ". Updated daily.")
    else:
        desc = (f"{len(dec)} FDA decision{'s' if len(dec) != 1 else ''} on the {mon} calendar {'have' if len(dec) != 1 else 'has'} been made"
                + (f", {early} before the month began" if early else "") + ". "
                + (f"None remain this month; {nxt_s}." if nxt_s else "None remain this month.") + " Updated daily.")
    if len(desc) > 158:
        desc = desc[:158].rsplit(" ", 1)[0].rstrip(",;:. ") + "."

    qa = [(f"How many FDA decisions are scheduled for {mon}?",
           f"{len(ahead) + len(dec)} tracked PDUFA events fall in {mon}: {len(dec)} "
           f"already decided{f' ({early} before the month began)' if early else ''} and {len(ahead)} still ahead, plus "
           f"{len(coarse)} expected without a company-disclosed day. The FDA does not "
           f"publish a forward calendar; every date here comes from a company filing "
           f"or FDA notice."),
          ("Can these dates change?",
           "Yes. A PDUFA date is the FDA's review goal, not a fixed announcement "
           "date. The agency can decide early, and it can extend the date by three "
           "months when a sponsor submits a major amendment during review.")]
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer",
                                                            "text": re.sub(r"<[^>]+>", "", ans)}}
                                        for q, ans in qa]}, ensure_ascii=False)
    faq = "".join(
        f'<div style="background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;'
        f'padding:14px 16px;margin:12px 0"><b>{esc(q)}</b>'
        f'<div style="color:#9db3d4;font-size:14px;margin-top:6px">{ans}</div></div>'
        for q, ans in qa)

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="https://www.pdufa.bio/fda-this-month"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#02060d"><link rel="icon" type="image/svg+xml" href="/favicon.svg"><meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="https://www.pdufa.bio/fda-this-month"><style>*{{box-sizing:border-box}}body{{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.6}}a{{color:#6fb6ff;text-decoration:none}}a:hover{{text-decoration:underline}}.wrap{{max-width:820px;margin:0 auto;padding:22px 18px 60px}}.top{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;padding-bottom:12px}}.brand{{font-size:19px;font-weight:800}}.brand b{{color:#e3ba5e}}.nav a{{color:#a7bcd9;font-size:13px;margin-left:14px}}h1{{font-size:27px;line-height:1.18;margin:10px 0 6px}}h2{{font-size:18px;color:#e3ba5e;margin:26px 0 8px}}.bc{{font-size:12px;color:#94a9c9;margin:16px 0 4px}}.bc a{{color:#94a9c9}}.sub{{color:#a7bcd9;font-size:15px}}p{{max-width:76ch}}.note{{font-size:12px;color:#94a9c9;line-height:1.6}}footer{{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;font-size:11.5px;color:#94a9c9;line-height:1.6}}footer b{{color:#a7bcd9}}</style><script type="application/ld+json">{jsonld}</script></head><body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav"><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a><a href="/readouts">Readouts</a><a href="/research">Research</a></div></div><div class="bc"><a href="/">Home</a> &rsaquo; What the FDA decides in {esc(mon)}</div><h1>What the FDA decides in {esc(mon)}</h1><div class="sub">{intro}</div><h2>Already decided on the {esc(mon)} calendar</h2>{dec_html}<h2>Still ahead in {esc(mon)}</h2>{up_html}{coarse_html}{nxt_html}{fda_html}<h2>Questions</h2>{faq}<p class="note">Dates and outcomes only, each linked to its record; see <a href="/fda-approval-decisions-this-week">this week&#x27;s decisions</a>, the <a href="/calendar">full calendar</a> and <a href="/learn/what-is-a-pdufa-date">what a PDUFA date is</a>. Not a prediction about any pending application, and not investment advice.</p><footer><b>Not affiliated with or endorsed by the FDA.</b> pdufa.bio is an independent publication with no affiliation with, endorsement by, sponsorship by, or connection to the U.S. Food and Drug Administration. <b>Informational and educational purposes only. Not investment advice.</b> Verify every date and outcome against primary FDA, SEC or company filings.<br><br>&copy; {y} pdufa.bio. All rights reserved.</footer></div><script src="/cmdk.js" defer></script></body></html>"""

    os.makedirs(OUT, exist_ok=True)
    io.open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
    print(f"wrote /fda-this-month ({mon}: {len(dec)} decided, {len(ahead)} ahead, "
          f"{len(coarse)} coarse; {nmon} preview: {len(up2)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

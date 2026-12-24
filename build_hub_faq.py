# -*- coding: utf-8 -*-
"""build_hub_faq.py -- FAQPage on every hub, answered with numbers the pages already publish.

2026-08-12 audit, the mechanism proven by our own pages: /drug/rusfertide (363 words, FAQPage)
holds 16.67% AI citation share on its query; /calendar (1,612 words, ranks #1, no FAQPage) earns
zero citations. The unit an engine lifts is one declarative sentence containing a number and a
date. This builder puts that unit on every hub, visible text and FAQPage JSON-LD mirroring each
other exactly.

Two rules keep it honest:

  1. Numbers come from what the page or dataset already states -- the calendar FAQ parses the
     calendar's own lede so the two can never disagree; the decisions FAQ parses the archive's
     own published counts, including the refusal to compute an approval rate over price-inferred
     records. A question we cannot answer from held data is skipped, not padded.
  2. The next-decision answer bakes a real countdown ("in N days"). That sentence changes every
     day, so /calendar and /decisions genuinely change daily and their honest dateModified stops
     reading four days stale next to competitors' "16 hours ago" (audit section 3). This is the
     approved additive change: nothing above the fold, no title, H1, URL or lede touched -- the
     Bing #1 lives on /calendar and stays untouched for four weeks by standing order.

Idempotent via HUBFAQ markers; runs daily after build_hub_lede.

    python build_hub_faq.py [--dry-run]
"""
import argparse, datetime as dt, html, io, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
# Audit 09-05 (0800 slot) P2-7: every date a page prints is the EASTERN calendar date of
# the build, from one shared function (site_dates.py), never the runner's UTC clock.
import sys as _sys; _sys.path.insert(0, HERE)
from site_dates import eastern_today as _eastern_today

SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"



def _px_clause(tk, day):
    """2026-12-11: a decision page built with no_prices (price feed down) has no share-price reaction yet."""
    p = os.path.join(SITE, "fda-decision", f"{tk}-{day}", "index.html")
    doc = open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
    return ("; its share-price chart is added once daily closes load." if "closes through the decision day are not "
            "loaded yet" in doc else " and the measured share-price reaction.")

def study_n(slug, pat):
    """A study's sample size as its own page's <title> states it (the study builders keep that title current), so
    /research never quotes a frozen count. 2026-12-06 (audit of Dec 2): /research said "763 decisions" for the
    market-cap study while the study's own page said 555. None when the title does not state it."""
    fp = os.path.join(SITE, "research", slug, "index.html")
    if not os.path.exists(fp):
        return None
    m = re.search(r"<title>[^<]*?(\d[\d,]*) " + pat, io.open(fp, encoding="utf-8").read())
    return m.group(1) if m else None
B, E = "<!--HUBFAQ:BEGIN-->", "<!--HUBFAQ:END-->"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def pretty(d):
    return f"{MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"


def load_rows():
    src = open(os.path.join(SITE, "api", "v1", "dataset.mjs"),
               encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    return rows


def read(rel):
    p = os.path.join(SITE, rel, "index.html")
    return (p, open(p, encoding="utf-8", errors="replace").read()) \
        if os.path.exists(p) else (p, None)


NEXT_DUE = {}   # {"when": "in 6 days", "date": "2026-12-30"}: the countdown words of the next-decision answer


def live_countdown(a_html):
    """2026-12-24 (OMW, after an outside audit saw /calendar's FAQ still say "tomorrow" the day after): the visible copy
    of the next-decision answer carries its goal date in data-due, so build_freshness_stamp.py's script recounts the
    words at view time in Eastern time, as it does for every row countdown. The JSON-LD copy keeps the build-day words
    (it is the dated answer that lets the page's dateModified move daily)."""
    w, d = NEXT_DUE.get("when"), NEXT_DUE.get("date")
    if not (w and d):
        return a_html
    tail = f", {html.escape(w)}."
    return a_html.replace(tail, f', <span data-due="{d}">{html.escape(w)}</span>.', 1) if tail in a_html else a_html


def block(url, qa):
    """Visible FAQ section + FAQPage JSON-LD, mirrored, wrapped in markers."""
    vis = ('<section style="max-width:820px;margin:28px auto 0;padding:0 2px">'
           '<h2 style="font-size:17px;margin:0 0 4px">Questions</h2>'
           + "".join(
               f'<h3 style="font-size:14.5px;margin:14px 0 3px">{html.escape(q)}</h3>'
               f'<p style="margin:0;font-size:14px;line-height:1.6;opacity:.85">'
               f'{live_countdown(html.escape(a))}{link}</p>'
               for q, a, link in qa)
           + "</section>")
    ld = ('<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage", "url": url,
         "mainEntity": [
             {"@type": "Question", "name": q, "acceptedAnswer":
                 {"@type": "Answer", "text": a}} for q, a, _ in qa]},
        separators=(",", ":")) + "</script>")
    return B + vis + ld + E


def inject(rel, qa, dry):
    p, doc = read(rel)
    if doc is None:
        print(f"  missing page: /{rel}")
        return False
    blk = block(f"{BASE}/{rel}".rstrip("/"), qa)
    if B in doc:
        doc2 = re.sub(re.escape(B) + ".*?" + re.escape(E), lambda _: blk, doc, flags=re.S)
    else:
        anchor = "<footer" if "<footer" in doc else '<div class="legal"'
        if anchor not in doc:
            anchor = "</body>"
        doc2 = doc.replace(anchor, blk + anchor, 1)
    if doc2 != doc and not dry:
        open(p, "w", encoding="utf-8").write(doc2)
    print(f"  faq -> /{rel}  ({len(qa)} questions)")
    return True



def announced_miss_note(row):
    """2026-11-21 (Savara): when the sponsor has said the FDA will not act by the goal date (_goal_date_passed.json,
    hand-verified, sourced), a sentence naming that goal date as the next decision says so."""
    try:
        import json as _j
        led = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_goal_date_passed.json"),
                           encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return ""
    url = str(row.get("url") or "").rstrip("/")
    for e in led.get("passed", []):
        if e.get("announced_miss_date") and url == "/pdufa/" + str(e.get("slug")):
            who = str(row.get("company") or row.get("t") or "The sponsor").split(",")[0].replace(" Inc.", "").strip()
            return f" {who} said on {pretty(e['announced_miss_date'])} that the FDA will not act by that date."
    return ""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = _eastern_today()
    tstr = pretty(today.isoformat())
    rows = load_rows()

    # the one countdown sentence, shared by /calendar and /decisions: changes daily, honestly
    up = sorted((r for r in rows if r.get("type") == "PDUFA"
                 and str(r.get("d", "")) >= today.isoformat()
                 and str(r.get("st", "")).lower() not in ("decided", "withdrawn")), key=lambda r: r["d"])
    nxt = ""
    if up:
        n = up[0]
        days = (dt.date.fromisoformat(n["d"]) - today).days
        when = "today" if days == 0 else ("tomorrow" if days == 1 else f"in {days} days")
        NEXT_DUE.update(when=when, date=n["d"])
        nxt = (f"{str(n.get('t', '')).upper()}'s "
               f"{re.split(r'[(]', str(n.get('name') or 'application'))[0].strip()} "
               f"on {pretty(n['d'])}, {when}." + announced_miss_note(n))

    ok = True

    # /calendar -- numbers parsed from its own lede so page and FAQ cannot disagree
    _, cal = read("calendar")
    # red team 2026-11-18: the lede's forward-first rewrite (11-09) put "N FDA PDUFA goal dates are still ahead"
    # BEFORE "This page lists", so the old "lists ... are still ahead" pattern ran on into this FAQ's own previous
    # answer and kept re-quoting it: the page said 16 ahead while the FAQ said 25. Both numbers are now read from
    # the lede alone (the FAQ block is cut out first), each with its own pattern.
    caltxt = re.sub(r"<[^>]+>", " ", re.sub(r"HUBFAQ:BEGIN.*?HUBFAQ:END", "", cal or "", flags=re.S))
    m = re.search(r"lists\s+([\d,]+)\s+FDA decision dates", caltxt)
    ah = re.search(r"([\d,]+)\s+FDA PDUFA goal dates?\s+(?:are|is)\s+still ahead in \d{4}", caltxt)
    # the WINDOW must ride with the number (red team 2026-08-12: the FAQ said '67 on the 2026
    # calendar' while the lede said 'covering June 2026 to December 2026' -- half a year
    # silently became a full year, in the exact sentence offered to AI engines to repeat)
    w = re.search(r"covering\s+([A-Z][a-z]+ \d{4})\s+to\s+([A-Z][a-z]+ \d{4})", caltxt)
    window = f", covering {w.group(1)} to {w.group(2)}," if w else ""
    qa = []
    if m:
        # no forward sentence in the lede means nothing is ahead, or the lede changed shape: either way the
        # FAQ states only what it can read, rather than guess a count
        tail = (f" and {ah.group(1)} {'is' if ah.group(1) == '1' else 'are'} still ahead as of {tstr}." if ah
                else ".")
        qa.append(("How many FDA decisions are scheduled in 2026?",
                   f"{m.group(1)} FDA decision dates are on this calendar{window.rstrip(',') if not ah else window}"
                   + tail, ""))
    if nxt:
        qa.append(("When is the next FDA decision?", nxt, ""))
    qa += [("How often is this calendar updated?",
            "Daily. Dates come from FDA announcements, sponsor press releases and SEC filings, "
            "and each row links its own page, which names its source or says plainly that it has none.", ""),
           ("What happens on a PDUFA date?",
            "The FDA approves the application, issues a Complete Response Letter, or extends "
            "the review.",
            ' <a href="/learn/what-is-a-pdufa-date" style="opacity:.9">What a PDUFA date is</a>.')]
    ok &= inject("calendar", qa, a.dry_run)

    # /decisions -- published counts + the quotable refusal. Parsed from the page's OWN
    # three-way provenance bars. Red team 2026-08-12g: the body was updated to 285/109/63
    # while this FAQ still said 150/307 -- 'the page learned something the schema didn't',
    # actively citing ourselves down to AI engines. Reading the bars means the two can never
    # disagree again.
    _, dec = read("decisions")
    dtxt = re.sub(r"<[^>]+>", " ", dec or "")
    srcd = re.search(r"([\d,]+)\s+link a primary source", dtxt)
    infd = re.search(r"([\d,]+)\s+read from the price reaction", dtxt)
    unsrc = re.search(r"([\d,]+)\s+asserted, no source", dtxt)
    first = re.search(r'href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"', dec or "")
    qa = []
    if srcd and infd and unsrc:
        s_ = int(srcd.group(1).replace(",", ""))
        i_ = int(infd.group(1).replace(",", ""))
        u_ = int(unsrc.group(1).replace(",", ""))
        t = s_ + i_ + u_
        qa.append(("How many FDA decisions are in this archive?",
                   f"{s_} of {t} FDA decisions in this archive link to a primary source. "
                   f"{i_} are inferred from the share-price reaction and {u_} carry no "
                   f"source; all three states are labelled on every row.", ""))
        qa.append(("What share of FDA decisions are approvals?",
                   f"We do not publish an overall approval rate. {i_ + u_} of the {t} records "
                   f"are price-inferred or unsourced, and a rate computed over unverified "
                   f"outcomes would be false precision; outcome counts are shown for sourced "
                   f"records only.", ""))
    if first:
        qa.append(("What was the most recent FDA decision?",
                   f"{first.group(1)} on {pretty(first.group(2))}; its decision page carries "
                   f"the source document" + _px_clause(first.group(1), first.group(2)), ""))
    if nxt:
        qa.append(("When is the next FDA decision?", nxt, ""))
    ok &= inject("decisions", qa, a.dry_run)

    # /decisions/crl + /decisions/approvals (red team 2026-08-29j: both sat at Q=0 while
    # every other hub carries a FAQ). Counts come from the FDA's own published CRL corpus
    # (openFDA transparency dataset, refreshed 2026-08-29) plus each page's own rows.
    # THE RULE FROM THE CORPUS README, NON-NEGOTIABLE: publish the counts, NEVER a rate.
    # 309 of 458 letters belong to later-approved applications *by construction* -- the
    # FDA's first transparency batches were letters for products it had since approved,
    # and the 2024-2026 letters are mostly still-pending resubmissions. A "% approved
    # after CRL" from this file would be the decision-timing selection bias all over again.
    crl_counts = None
    try:
        from capture_crl_corpus import newest_corpus as _nc
        _cp = _nc() or os.path.join(HERE, "CRL_corpus_openFDA_2026-08-29.json")
        _cd = json.load(open(_cp, encoding="utf-8"))
        _recs = (_cd.get("results") if isinstance(_cd, dict) else _cd) or []
        _ap = sum(1 for r in _recs if r.get("approval_status") == "Approved")
        _apps = {}
        for r in _recs:
            k = json.dumps(r.get("application_number"))
            _apps[k] = _apps.get(k, 0) + 1
        crl_counts = (len(_recs), _ap, sum(1 for v in _apps.values() if v > 1))
    except Exception as e:
        print(f"  !! CRL corpus unreadable ({e}); corpus questions skipped, page "
              f"questions still injected")
    crl_qa = [
        ("What is a Complete Response Letter?",
         "A Complete Response Letter (CRL) is the FDA telling a company its application "
         "cannot be approved in its present form and what must be resolved first. It is "
         "not a final rejection: companies routinely address the deficiencies and "
         "resubmit.", "")]
    if crl_counts:
        n_all, n_ap, n_multi = crl_counts
        crl_qa.append(("How many Complete Response Letters has the FDA published?",
                       f"The FDA's transparency dataset holds {n_all} Complete Response "
                       f"Letters, from 2002 through 2026, published as the agency's own "
                       f"redacted letters.", ""))
        crl_qa.append(("Do drugs get approved after a Complete Response Letter?",
                       f"Many do: {n_ap} of the {n_all} published letters belong to "
                       f"applications the FDA later approved. That count is not an "
                       f"approval rate -- the FDA's first transparency releases were "
                       f"letters for products it had since approved, and most recent "
                       f"letters belong to resubmissions still under way, so the "
                       f"published set over-represents happy endings by construction.",
                       ""))
        crl_qa.append(("Can a drug receive more than one Complete Response Letter?",
                       f"Yes. {n_multi} applications in the FDA's published set received "
                       f"more than one letter across successive review cycles.", ""))
    ok &= inject("decisions/crl", crl_qa, a.dry_run)
    ok &= inject("decisions/approvals", [
        ("Are these FDA approvals verified?",
         "Each row links its decision page, which states whether the outcome was read "
         "from a primary document or inferred from the share-price reaction; the two "
         "are never mixed in one count.", ""),
        ("Does an FDA approval mean the drug is on the market?",
         "Not immediately. Approval authorises marketing; launch timing is the "
         "company's, and some approved drugs launch months later or carry post-approval "
         "requirements.", ""),
        ("Do approvals ever follow a Complete Response Letter?",
         "Yes, routinely: a CRL sets out deficiencies, the company resubmits, and the "
         "FDA sets a new action date. The CRL archive on this site lists the published "
         "letters and what happened next.", "")], a.dry_run)

    # /readouts
    # 2026-11-26: the answer said "477 expected readouts ... each with its company-guided window" while the page's
    # lede said 195 and its footer 728, and about a quarter of the rows are registry estimates, not company windows.
    # It now counts the two tables the page actually shows, the same rows the lede counts.
    _ro_doc = open(os.path.join(SITE, "readouts", "index.html"), encoding="utf-8", errors="replace").read()
    n_guided = sum(len(re.findall(r'<tr><td class="dt">', b_))
                   for b_ in re.findall(r"<!--GUIDED:BEGIN-->(.*?)<!--GUIDED:END-->", _ro_doc, re.S))
    _fe = re.search(r"<!--FWDEST:BEGIN-->(.*?)<!--FWDEST:END-->", _ro_doc, re.S)
    n_est = len(re.findall(r'<a class="row"', _fe.group(1))) if _fe else 0
    ok &= inject("readouts", [
        ("How many clinical trial readouts are tracked?",
         f"{n_guided + n_est} expected readouts are on this page as of {tstr}: {n_guided} with a window the "
         f"company stated itself, each linking that release, and {n_est} estimated from the primary-completion "
         f"month ClinicalTrials.gov gives, each linking its trial record.", ""),
        ("Does pdufa.bio predict readout outcomes?",
         "No. We publish dates, trial designs and measured stock reactions, each linked to its "
         "source; we do not publish outcome predictions or approval probabilities.", ""),
        ("What is a readout?",
         "The date a clinical trial's results become public, usually announced by the sponsor; "
         "unlike a PDUFA date it is an estimate until the company fixes it.", "")], a.dry_run)

    # /drug
    n_drug = sum(1 for x in os.scandir(os.path.join(SITE, "drug")) if x.is_dir())
    ok &= inject("drug", [
        ("How many drugs are in this index?",
         f"{n_drug} drug programs have pages as of {tstr}, rebuilt daily from the catalyst "
         f"dataset and the decisions archive.", ""),
        ("What is on each drug page?",
         "The program's next FDA decision or readout date, its catalyst history with outcomes, "
         "the sponsor, and links to every source.", ""),
        ("How current are these pages?",
         "Rebuilt daily; a decided event moves from upcoming to history with its outcome the "
         "day it resolves.", "")], a.dry_run)

    # /tickers
    n_tk = sum(1 for x in os.scandir(os.path.join(SITE, "ticker")) if x.is_dir())
    ok &= inject("tickers", [
        ("How many companies are tracked?",
         f"{n_tk} companies have catalyst hubs as of {tstr}.", ""),
        ("What is on a company hub?",
         "Every tracked FDA decision date, readout window and conference presentation for that "
         "ticker, with outcomes and sources.", ""),
        ("Where does the data come from?",
         "FDA announcements, sponsor press releases and SEC filings. Each FDA decision links its own page, which names "
         "its source or says plainly that it has none; one inferred from the stock's move is marked Inferred.",
         "")], a.dry_run)

    # /research (counts read from each study's own title, never typed here)
    _c, _r, _f = (study_n("pdufa-stock-run-up-by-market-cap", "FDA Decisions"),
                  study_n("readout-reaction", "Readouts"), study_n("conference-runup", "Biotech Presentations"))
    _n_cap = f" ({_c} decisions)" if _c else ""
    _n_ro = f" ({_r} readouts)" if _r else ""
    _n_cf = f" ({_f} presentations)" if _f else ""
    ok &= inject("research", [
        ("What datasets does pdufa.bio publish?",
         "Studies on how biotech stocks traded around catalysts, each with its data: PDUFA stock "
         f"run-up by market cap{_n_cap}, readout reactions{_n_ro}, conference "
         f"run-ups{_n_cf}, short interest into FDA decisions, FDA action weekdays and decision "
         "timing. The research page lists every study.", ""),
        ("Can the data be reused?",
         "Yes. The study data tables are published under CC BY 4.0; reuse with attribution to "
         "pdufa.bio.", ""),
        ("Do the studies predict outcomes?",
         "No. They measure what happened, with n and interquartile ranges stated; we do not "
         "publish predictions or approval probabilities.", "")], a.dry_run)

    # /conferences
    ok &= inject("conferences", [
        ("What does this page track?",
         "Upcoming presentations of tracked drug programs at major medical conferences, with "
         "dates, presenting companies and sources.", ""),
        ("Why do conference presentations matter?",
         "Abstract acceptance is public, scheduled information about a program's data; our "
         "conference run-up study measures how stocks have behaved around 1,425 such "
         "presentations.",
         ' <a href="/research/conference-runup" style="opacity:.9">The study</a>.'),
        ("Where do the dates come from?",
         "Conference programs and sponsor announcements; every entry links its source.", "")],
        a.dry_run)

    # /adcomm
    # Only per-meeting pages (TICKER-YYYY-MM-DD) are documented meetings; /adcomm/votes is a listing, not a meeting
    # (counting every directory made the FAQ say 3 against 2 vote cards once /adcomm/votes shipped, run 568).
    # The FAQ takes the vote-card count from _adcomm_counts.json, the one count build_adcomm_history.py writes and
    # the /adcomm title and lede use; n_ac is only the fallback when that file is missing.
    n_ac = sum(1 for x in os.scandir(os.path.join(SITE, "adcomm"))
               if x.is_dir() and re.match(r"^[A-Z]{1,6}-\d{4}-\d{2}-\d{2}$", x.name))
    ok &= inject("adcomm", [
        ("What is an FDA advisory committee?",
         "A panel of outside experts convened to review an application's evidence and vote on "
         "questions the FDA poses.", ""),
        ("Is the FDA bound by the vote?",
         "No. The vote is advisory; the FDA usually follows it but is free not to.", ""),
        ("How many meetings are on record here?",
         (lambda c: (f"{c['notices']} FDA advisory committee meetings announced in the Federal Register since "
                     f"January 2020 are listed, each linked to its notice; {c.get('voted', n_ac)} of them are documented with "
                     f"their votes and outcomes as of {tstr}.") if c.get("notices") else
                    f"{n_ac} advisory committee meetings are documented with their votes and outcomes as of {tstr}.")(
             json.load(io.open(os.path.join(HERE, "_adcomm_counts.json"), encoding="utf-8"))
             if os.path.exists(os.path.join(HERE, "_adcomm_counts.json")) else {}), "")], a.dry_run)

    # /developers
    ok &= inject("developers", [
        ("Is the pdufa.bio API free?",
         "Yes. The read API at /api/v1/ is free, and /llms.txt documents it for AI agents.", ""),
        ("What does the API return?",
         "The tracked catalyst dataset: PDUFA dates, readout windows, conference presentations "
         "and advisory committee meetings, each record with its canonical page URL.", ""),
        ("How current is the API?",
         "Rebuilt daily with the site; the as_of field carries the build date.", "")], a.dry_run)

    # the cross-trial explainer: already Q&A-shaped prose with Article schema; the audit calls
    # it the most citable asset on the site. Static answers drawn from its own text.
    ok &= inject("learn/why-cross-trial-comparisons-mislead", [
        ("Can you compare response rates from two different trials?",
         "No. Trials of different drugs enroll different populations, use different endpoints "
         "and run in different eras, so cross-trial efficacy comparison is not valid and we do "
         "not publish one.", ""),
        ("What can honestly be compared between two drugs?",
         "Trial design, the approved label, route and dosing frequency, and any head-to-head "
         "result that actually exists.", "")], a.dry_run)

    # Dataset/DataCatalog (audit 2.3): the four research pages already carry Dataset schema;
    # the gaps verified today are /research (no catalog tying them together) and /developers
    # (the API itself, the only surface Google Dataset Search can find it by). Same markers,
    # same daily run, so regeneration of either page can never strip the nodes.
    DS, DE = "<!--DSCAT:BEGIN-->", "<!--DSCAT:END-->"
    studies = [
        ("PDUFA Stock Run-Up by Market Cap", "pdufa-stock-run-up-by-market-cap",
         (f"{_c} FDA decisions" if _c else "FDA decisions") + " (2024-2026) with pre-decision stock run-up by "
         "market-cap cohort."),
        ("Clinical Trial Readout Reactions", "readout-reaction",
         (f"{_r} phase readouts" if _r else "Phase readouts") + " with measured next-day stock reactions."),
        ("Conference Run-up Study", "conference-runup",
         (f"{_f} biotech conference presentations" if _f else "Biotech conference presentations")
         + " (2017-2026) with pre-event run-up data."),
        ("Short Interest into FDA Decisions", "short-interest-fda",
         "Short interest positioning ahead of FDA decisions and what followed.")]
    def ds_node(name, slug, desc):
        return {"@type": "Dataset", "name": name, "url": f"{BASE}/research/{slug}",
                "description": desc, "license": "https://creativecommons.org/licenses/by/4.0/",
                "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE + "/"}}
    for rel, node in (
            ("research", {"@context": "https://schema.org", "@type": "DataCatalog",
                          "name": "pdufa.bio research datasets",
                          "url": f"{BASE}/research",
                          "license": "https://creativecommons.org/licenses/by/4.0/",
                          "creator": {"@type": "Organization", "name": "pdufa.bio",
                                      "url": BASE + "/"},
                          "dataset": [ds_node(*s) for s in studies]}),
            ("developers", {"@context": "https://schema.org", "@type": "Dataset",
                            "name": "pdufa.bio FDA catalyst dataset",
                            "url": f"{BASE}/developers",
                            "description": "Tracked FDA catalyst events: PDUFA decision dates, "
                                           "clinical trial readout windows, conference "
                                           "presentations and advisory committee meetings, "
                                           "rebuilt daily, each record with its canonical "
                                           "page URL.",
                            # GSC 2026-09-20 "Missing field license" (Dataset enhancement report):
                            # the page itself says "Attribution + link-back required", which is
                            # CC BY 4.0, the licence every research dataset already declares.
                            "license": "https://creativecommons.org/licenses/by/4.0/",
                            "isAccessibleForFree": True,
                            "creator": {"@type": "Organization", "name": "pdufa.bio",
                                        "url": BASE + "/"},
                            "distribution": [{"@type": "DataDownload",
                                              "encodingFormat": "application/json",
                                              "contentUrl": f"{BASE}/api/v1/"}]})):
        p, doc = read(rel)
        if doc is None:
            ok = False
            continue
        blk = (DS + '<script type="application/ld+json">'
               + json.dumps(node, separators=(",", ":")) + "</script>" + DE)
        if DS in doc:
            doc2 = re.sub(re.escape(DS) + ".*?" + re.escape(DE), lambda _: blk, doc, flags=re.S)
        else:
            doc2 = doc.replace("</head>", blk + "</head>", 1)
        if doc2 != doc and not a.dry_run:
            open(p, "w", encoding="utf-8").write(doc2)
        print(f"  dataset schema -> /{rel}")

    print("all targets present" if ok else "SOME TARGETS MISSING")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

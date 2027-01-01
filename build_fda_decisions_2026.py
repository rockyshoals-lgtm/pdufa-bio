# -*- coding: utf-8 -*-
"""build_fda_decisions_2026.py -- /research/fda-decisions-2026: the year 2026 on pdufa.bio, from data the site holds.

OMW 2026-12-31 (moat piece, facts only). One page that sums up 2026 from files already in this repo. Every figure is
computed here at build time from the file named beside it, never typed in, and each section links the page that
lists the rows it counts:

  1. Decisions: the 2026 section of /decisions (pdufa_site_src/decisions/index.html, the rows /decisions/2026 is cut
     from by build_decision_subhubs.py), approvals and Complete Response Letters, with how many of those rows were
     read from the share price (badged Inferred). Goal-date extensions: the sourced extensions on
     /pdufa-date-changes (build_date_changes.collect_extensions: pdufa_extensions_sourced.json and the 2024-2025
     census) whose extension document is dated 2026, how many ended in an FDA action (by FDA record or the sponsor's
     announcement) and how; plus the other goal-date changes that page lists from the dataset rows
     (build_date_changes.collect_changes) whose earlier goal date was in 2026.
  2. Timing: the 2026 decision-timing census CSV (research/fda-decision-timing/fda-decision-timing-2026.csv, written
     by build_early_decisions.py): before, on or after the PDUFA goal date, by margin_days, with n.
  3. Novel approvals: _fda_novel_approvals.json (sync_novel_approvals.py's copy of the FDA's Novel Drug Approvals
     2026 page), with the date it was read and the FDA page's own "content current as of" date. Not fetched here.
  4. CRLs: the FDA's released Complete Response Letters dated 2026 in the newest openFDA snapshot
     (build_crl_facts.load_letters, the /crl and /crl/facts rule), and the 2026 row of the signing-times study
     (build_fda_signature_times.collect: letters whose signature page prints a time).

Left out (2026-12-31): readouts. The dataset's readout rows mix reported results with guided windows whose sentinel
day has passed, and no page on the site lists the 2026 rows as one set, so no figure could link the rows it counts.

FACTS ONLY. Counts of past events. Nothing here says what the FDA will do on any pending application, and no count is
offered as odds for any drug. Not investment advice.

Writes the page and a card on /research. tests/test_fda_decisions_2026.py recounts every figure from the source files
with its own parsers.

    python build_fda_decisions_2026.py
"""
import csv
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
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
YEAR = 2026
SLUG = "/research/fda-decisions-2026"
ROOT = os.path.join(SITE, "research", "fda-decisions-2026")
INDEX = os.path.join(ROOT, "index.html")
BASE = "https://www.pdufa.bio"
TIMING_CSV = os.path.join(SITE, "research", "fda-decision-timing", f"fda-decision-timing-{YEAR}.csv")
NOVEL = os.path.join(HERE, "_fda_novel_approvals.json")
CARD_BEGIN, CARD_END = "<!--DEC2026-CARD:BEGIN-->", "<!--DEC2026-CARD:END-->"
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

from build_crl_companies import page  # noqa: E402
from build_crl_facts import esc, load_letters  # noqa: E402
from cite_box import cite_box  # noqa: E402
from site_dates import eastern_today  # noqa: E402


def long_date(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{MONTHS[m]} {d}, {y}"


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def decisions():
    """The 2026 rows of /decisions, read the way build_decision_subhubs.py cuts /decisions/2026 from them."""
    import build_decision_subhubs as H
    secs = dict(H.sections(H.read("decisions")))
    rows = secs.get(str(YEAR), [])
    return {"n": len(rows), "approved": sum(1 for r in rows if H.is_ok(r)),
            "crl": sum(1 for r in rows if H.is_crl(r)), "inferred": sum(1 for r in rows if H.is_inferred(r))}


def extensions():
    """Sourced goal-date extensions whose extension document is dated YEAR, and other recorded goal-date changes whose
    earlier date was in YEAR (both as /pdufa-date-changes lists them)."""
    import build_date_changes as D
    exts = D.collect_extensions()
    keys = {(x["t"], x["new"]) for x in exts}
    mine = [x for x in exts if x["new_doc"][:4] == str(YEAR)]
    acted = [x for x in mine if x["act"] and D.outcome_word(x["outcome"])]
    others = [c for c in D.collect_changes() if (c["t"], c["now"]) not in keys and c["prior"][:4] == str(YEAR)]
    return {"n": len(mine), "acted": len(acted),
            "approved": sum(1 for x in acted if x["outcome"].lower().startswith("approv")),
            "crl": sum(1 for x in acted if x["outcome"].lower().startswith("crl")),
            "split": sum(1 for x in acted if x["outcome"].lower() == "split"),
            "pending": len(mine) - len(acted), "others": len(others), "listed": len(exts)}


def timing():
    """Before, on and after the goal date in the 2026 decision-timing census CSV."""
    with io.open(TIMING_CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    m = [int(r["margin_days"]) for r in rows]
    crl = [int(r["margin_days"]) for r in rows if r["outcome"].strip().upper() == "CRL"]
    return {"n": len(rows), "early": sum(1 for x in m if x < 0), "on": sum(1 for x in m if x == 0),
            "late": sum(1 for x in m if x > 0), "crl": len(crl), "crl_early": sum(1 for x in crl if x < 0),
            "crl_on": sum(1 for x in crl if x == 0), "crl_late": sum(1 for x in crl if x > 0)}


def novel():
    doc = json.load(io.open(NOVEL, encoding="utf-8"))
    rows = [r for r in doc.get("rows") or [] if str(r.get("date") or "")[:4] == str(YEAR)]
    if int(doc.get("year") or 0) != YEAR or not rows:
        return None
    return {"n": len(rows), "last": max(r["date"] for r in rows), "read": str(doc.get("read_at") or "")[:10],
            "current": str(doc.get("fda_content_current_as_of") or "")[:10], "src": doc["source"]}


def crls():
    R = load_letters()
    yr = [L for L in R["crl"] if L["date"].year == YEAR]
    import build_fda_signature_times as S
    _, rows, _ = S.collect()
    ts = [r["t"] for r in rows if r["t"].year == YEAR]
    return {"n": len(yr), "first": min(L["date"] for L in yr).isoformat() if yr else "",
            "last": max(L["date"] for L in yr).isoformat() if yr else "", "snap": R["snap"],
            "upd": R["last_updated"], "signed": len(ts), "at4": sum(1 for t in ts if t.hour >= 16),
            "fri": sum(1 for t in ts if t.weekday() == 4), "median": S.median_clock(ts) if ts else ""}


def main():
    built = eastern_today().isoformat()
    asof = f"As of the data built {long_date(built)} (US Eastern date)"
    D, X, T, N, C = decisions(), extensions(), timing(), novel(), crls()
    if D["n"] < 20 or T["n"] < 1 or C["n"] < 1:
        print(f"{SLUG}: a source came back empty (decisions {D['n']}, timing {T['n']}, CRLs {C['n']}); page left as it was")
        return 0
    os.makedirs(ROOT, exist_ok=True)

    # 2026-12-31 red team (PR 1032): the tracked set, not every FDA action; late-December decisions may lag
    dec_txt = (f"{asof}, pdufa.bio tracks {D['n']} FDA decisions with a {YEAR} action date on the PDUFA-dated "
               f"applications it follows: {D['approved']} approvals and {D['crl']} Complete Response Letters"
               + (f" ({D['inferred']} of them read from the share price and marked Inferred)" if D["inferred"] else "")
               + ". The count includes biosimilar applications, which the FDA reviews under BsUFA, its user-fee "
               "program for biosimilars"
               + f". That is this site's tracked set, not every FDA action in {YEAR}, and decisions from the last "
               "days of December may not be recorded here yet.")
    time_core = (f"of the {T['n']} decisions of {YEAR} whose outcome, PDUFA goal date and FDA action date are "
                 f"checked against a primary source, {T['early']} came before the goal date, {T['on']} on it and "
                 f"{T['late']} after it.")
    time_txt = time_core[0].upper() + time_core[1:]
    nov_txt = (f"The FDA's Novel Drug Approvals for {YEAR} page listed {N['n']} novel drugs, the latest approved "
               f"{long_date(N['last'])}, when this site read it on {long_date(N['read'])}"
               + (f" (the FDA page says its content is current as of {long_date(N['current'])})" if N["current"] else "")
               + ".") if N else ""
    crl_txt = (f"The FDA's released set of Complete Response Letters holds {C['n']} letters dated in {YEAR}, from "
               f"{long_date(C['first'])} to {long_date(C['last'])} (openFDA snapshot of {long_date(C['snap'])}"
               + (f", last updated by the FDA {long_date(C['upd'])}" if re.match(r"\d{4}-\d{2}-\d{2}$", C["upd"]) else "")
               + ").")

    # 2026-12-31 red team: /decisions/{YEAR} owns "FDA decisions {YEAR}"; this page is the year in review
    title = f"{YEAR} FDA Year in Review: Goal Dates, Timing, Letters | pdufa.bio"
    if len(title) >= 60:
        title = f"{YEAR} FDA Year in Review: Goal Dates, Timing and Letters"
    desc = (f"{YEAR} in review: {X['n']} goal-date extensions, {T['early']} of {T['n']} sourced decisions before "
            f"the goal date" + (f", {N['n']} novel drugs" if N else "") + f", {C['n']} released CRLs.")
    if len(desc) >= 158:
        desc = f"{YEAR} in review: {X['n']} goal-date extensions and {C['n']} released CRLs, counted from sourced pages."
    sum_txt = (f"{asof}: {X['n']} sourced PDUFA goal-date extensions were announced in {YEAR}, and {X['acted']} of "
               f"them have ended in an FDA action. {time_txt}"
               + (f" The FDA's own novel approvals list for {YEAR} shows {N['n']} novel drugs, the latest approved "
                  f"{long_date(N['last'])}." if N else "")
               + f" The FDA has released {C['n']} Complete Response Letters dated in {YEAR}.")

    faq = [(f"How many FDA decisions did pdufa.bio track in {YEAR}?", dec_txt),
           (f"How often did the FDA act before the PDUFA goal date in {YEAR}?",
            f"{asof}, {time_core} These are counts of past decisions, not a forecast for any pending application.")]
    if N:
        faq.append((f"How many novel drugs did the FDA approve in {YEAR}?", nov_txt))
    faq.append((f"How many Complete Response Letters did the FDA release for {YEAR}?",
                f"{crl_txt} {C['signed']} of them are counted in the signing-times study; {C['at4']} were e-signed at or after 4:00 PM "
                f"Eastern and {C['fri']} on a Friday."))

    B = [f'<h1>{YEAR} in review: <span class="g">FDA goal dates, timing and letters</span></h1>',
         f'<p class="sub" data-dec2026="lede">{esc(sum_txt)}</p>',
         f'<p class="sub" data-dec2026="what">This page sums up {YEAR} from the data this site already publishes. '
         'Every figure is counted at build time from the file behind the page it links, and each section links the '
         'page that lists the rows. Counts of past events only: nothing here says what the FDA will do on any pending '
         'application, and no figure is odds for any drug.</p>']

    # 1. decisions and goal-date extensions
    B.append(f'<h2>Decisions tracked in {YEAR}</h2>')
    B.append(f'<p class="sub" data-dec2026="decisions">{esc(dec_txt)} Every decision has its own page, which links '
             f'the document it is dated from. For every approval Drugs@FDA lists, new uses included, see '
             f'<a href="/fda-approvals/{YEAR}">FDA approvals in {YEAR}</a>. <a href="/decisions/{YEAR}">All {D["n"]} decisions of {YEAR}</a> '
             f'&middot; <a href="/decisions/approvals">approvals</a> &middot; '
             f'<a href="/decisions/crl">Complete Response Letters</a>.</p>')
    out = []
    if X["approved"]:
        out.append(plural(X["approved"], "approval"))
    if X["crl"]:
        out.append(plural(X["crl"], "Complete Response Letter"))
    if X["split"]:
        out.append(plural(X["split"], "split action"))
    ext_txt = (f"{asof}, {X['n']} of the {X['listed']} sourced goal-date extensions on this site's date-changes page "
               f"were announced in a document dated {YEAR} (both the original and the extended date quoted from a "
               f"document). {X['acted']} of them ended in an FDA action on record, by an FDA record or the sponsor's "
               f"announcement" + (f" ({', '.join(out)})" if out else "") + f"; {X['pending']} "
               f"{'has' if X['pending'] == 1 else 'have'} no FDA action on record.")
    if X["others"]:
        ext_txt += (f" The same page lists {plural(X['others'], 'more goal-date change')} recorded on this site's "
                    f"calendar rows whose earlier goal date was in {YEAR}.")
    B.append(f'<p class="sub" data-dec2026="extensions">{esc(ext_txt)} '
             f'<a href="/pdufa-date-changes">Every goal-date change, with its sources</a>.</p>')

    # 2. timing
    B.append(f'<h2>Before, on or after the goal date</h2>')
    B.append(f'<table data-dec2026="timing"><tr><th>FDA action</th><th>All decisions</th><th>Complete Response '
             f'Letters</th></tr><tr><td>Before the goal date</td><td>{T["early"]}</td><td>{T["crl_early"]}</td></tr>'
             f'<tr><td>On the goal date</td><td>{T["on"]}</td><td>{T["crl_on"]}</td></tr>'
             f'<tr><td>After the goal date</td><td>{T["late"]}</td><td>{T["crl_late"]}</td></tr>'
             f'<tr><td>All (n)</td><td>{T["n"]}</td><td>{T["crl"]}</td></tr></table>')
    B.append(f'<p class="sub" data-dec2026="timing-note">{esc(asof)}, {esc(time_core)} The census counts only the '
             f'{YEAR} decisions whose dates are both stated in a document the site links, so it is a smaller set than '
             f'the {D["n"]} above. <a href="/research/fda-decision-timing">The {YEAR} decision timing study, every '
             f'case listed</a> (<a href="/research/fda-decision-timing/fda-decision-timing-{YEAR}.csv">CSV</a>).</p>')

    # 3. novel approvals
    if N:
        B.append(f'<h2>FDA novel drug approvals in {YEAR}</h2>')
        B.append(f'<p class="sub" data-dec2026="novel">{esc(nov_txt)} The list is the FDA drug center\'s (CDER); '
                 f'products the FDA\'s biologics center (CBER) approves are not on it. '
                 f'<a href="{esc(N["src"])}">The FDA\'s own list</a> &middot; '
                 f'<a href="/fda-approval-rate">FDA approval rate, by year</a>.</p>')

    # 4. CRLs
    B.append(f'<h2>Complete Response Letters the FDA released for {YEAR}</h2>')
    B.append(f'<p class="sub" data-dec2026="crl">{esc(crl_txt)} The FDA releases letters after it sends them, so '
             f'the count for a year can still grow. <a href="/crl/{YEAR}">Every released {YEAR} letter</a> &middot; '
             f'<a href="/crl/facts">CRL facts</a>.</p>')
    if C["signed"]:
        B.append(f'<p class="sub" data-dec2026="signing">Of the {C["n"]} letters dated in {YEAR}, {C["signed"]} are counted '
                 f'in the signing-times study, which times each letter by the stamp on its signature page: {C["at4"]} were e-signed at or after 4:00 PM Eastern time, '
                 f'{C["fri"]} on a Friday, and the median signing time is {esc(C["median"])}. '
                 f'<a href="/research/fda-letter-signing-times">When the FDA signs its letters, by year</a>.</p>')

    # FAQ, shown on the page word for word as in the structured data
    B.append('<h2>Questions</h2><div data-dec2026="faq">')
    for q, a in faq:
        B.append(f'<h3>{esc(q)}</h3><p class="sub">{esc(a)}</p>')
    B.append('</div>')
    B.append('<h2>Method</h2>')
    B.append('<p class="sub" data-dec2026="method">Decisions are the rows of the site\'s decision archive with a '
             f'{YEAR} action date, each dated by the FDA\'s own record where the site holds it. Goal-date extensions '
             'are counted from the date-changes page\'s sourced rows by the date of the document that announced the '
             'extension. Timing is the decision timing census: margin is the FDA action date minus the PDUFA goal '
             'date. Novel approvals are the FDA\'s own list as last read, not fetched again for this page. Letters are '
             'counted once each from the FDA\'s openFDA release (a repeated record counted once). Times are US '
             'Eastern. Facts only, not investment advice.</p>')
    B.append(cite_box(f"{YEAR} in review: FDA goal dates, timing and letters", SLUG, long_date(built),
                      'the FDA\'s approval letters and Complete Response Letters, sponsors\' filings and releases, '
                      f'each linked from its decision page; <a href="https://open.fda.gov/apis/transparency/'
                      f'completeresponseletters/">openFDA</a>'
                      + (f'; <a href="{esc(N["src"])}">FDA Novel Drug Approvals {YEAR}</a>' if N else '')))
    B.append('<p class="sub"><a href="/decisions">All FDA decisions</a> &middot; <a href="/calendar">PDUFA '
             'calendar</a> &middot; <a href="/research">All research</a></p>')
    ld = [{"@context": "https://schema.org", "@type": "Dataset",
           "name": f"{YEAR} in review: FDA goal dates, timing and letters",
           "description": (f"Counts for {YEAR} from pdufa.bio's published data: {D['n']} FDA decisions tracked "
                           f"({D['approved']} approvals, {D['crl']} Complete Response Letters), {X['n']} sourced "
                           f"goal-date extensions announced, the timing of {T['n']} sourced decisions against the "
                           f"goal date, and {C['n']} released Complete Response Letters. Counts of past events, "
                           "not a forecast."),
           "url": BASE + SLUG, "license": "https://creativecommons.org/licenses/by/4.0/",
           "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE + "/"},
           "temporalCoverage": f"{YEAR}-01-01/{min(built, f'{YEAR}-12-31')}", "dateModified": built},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                          for q, a in faq]}]
    for j in ld:
        B.append('<script type="application/ld+json">' + json.dumps(j, separators=(",", ":")) + '</script>')
    io.open(INDEX, "w", encoding="utf-8").write(page(title, desc, SLUG, B))

    # double-quoted href: the crawl guard (tests/test_reachability.py) follows href="..." links
    card = (f'{CARD_BEGIN}<a class="row" href="{SLUG}"><div class="t">{YEAR} in review: FDA goal dates, timing and '
            f'letters</div><div class="d">{X["n"]} goal-date extensions announced in {YEAR}; {T["early"]} of {T["n"]} '
            f'sourced decisions came before the goal date; {C["n"]} released CRLs dated in {YEAR}; '
            f'{D["n"]} FDA decisions tracked in {YEAR}, each figure counted from the page it links.</div></a>{CARD_END}')
    hub = os.path.join(SITE, "research", "index.html")
    if os.path.exists(hub):
        t = io.open(hub, encoding="utf-8", errors="replace").read()
        if CARD_BEGIN in t:
            t2 = re.sub(re.escape(CARD_BEGIN) + ".*?" + re.escape(CARD_END), lambda m: card, t, flags=re.S)
        else:
            t2 = t.replace("<div class='grid'>", "<div class='grid'>" + card, 1)
        if t2 != t:
            io.open(hub, "w", encoding="utf-8").write(t2)
    print(f"{SLUG}: built {built} ET; decisions {D}; extensions {X}; timing {T}; novel {N}; "
          f"CRLs {C['n']} (signed {C['signed']}, 4 PM+ {C['at4']}, Friday {C['fri']}, median {C['median']}); "
          f"title {len(title)} chars, description {len(desc)} chars")
    return 0


LINK_BEGIN, LINK_END = "<!--DEC2026-LINK:BEGIN-->", "<!--DEC2026-LINK:END-->"
LINK_PAGES = (("decisions", str(YEAR), "index.html"), ("fda-approvals", str(YEAR), "index.html"))


def link_in():
    """--links: one line on /decisions/{YEAR} and /fda-approvals/{YEAR} pointing at this page (red team, PR 1032).
    Runs after inject_site_links.py, because build_decision_subhubs.py rewrites /decisions/{YEAR} late in the
    rebuild. Only when this page exists; idempotent; placed before the site links block or the footer."""
    if not os.path.exists(INDEX):
        print(f"{SLUG}: not built, no links added")
        return 0
    blk = (f'{LINK_BEGIN}<p class="sub" data-dec2026-link="1">The {YEAR} year in review, with goal-date extensions, '
           f'timing against the goal date and released Complete Response Letters: <a href="{SLUG}">{YEAR} in review: '
           f'FDA goal dates, timing and letters</a>.</p>{LINK_END}')
    n = 0
    for parts in LINK_PAGES:
        fp = os.path.join(SITE, *parts)
        if not os.path.exists(fp):
            continue
        t = io.open(fp, encoding="utf-8", errors="replace").read()
        if LINK_BEGIN in t:
            t2 = re.sub(re.escape(LINK_BEGIN) + ".*?" + re.escape(LINK_END), lambda m: blk, t, flags=re.S)
        else:
            k = t.find("<!--SITELINKS:BEGIN-->")
            if k < 0:
                k = t.find("<footer")
            if k < 0:
                continue
            t2 = t[:k] + blk + t[k:]
        if t2 != t:
            io.open(fp, "w", encoding="utf-8").write(t2)
            n += 1
    print(f"{SLUG}: link added or refreshed on {n} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(link_in() if "--links" in sys.argv[1:] else main())

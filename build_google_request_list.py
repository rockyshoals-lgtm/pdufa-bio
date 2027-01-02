# -*- coding: utf-8 -*-
"""build_google_request_list.py -- the 10 URLs most worth a manual "Request indexing" today (audit 2026-11-11 order 3).

Google Search Console allows about 10 indexing requests a day per property, and a requested page was indexed within a
day three times out of three (Nov 10-11). This writes `_google_request_indexing.txt` each run, in priority order:

  1. decision pages for FDA actions in the last 7 days (Eastern);
  2. event pages for goal dates in the next 120 days, soonest first (60 until 2026-12-31, when Google had crawled
     none of the ten April 2027 pages);
  2b. search-demand pages (`_google_demand.json`): drug pages whose names already draw Google impressions on a hub
     page because the drug page itself is not indexed, most impressions first, until the file is 45 days old; and
     pages Bing shows searchers often (`_bing_page_demand.json`, 2026-12-31) that Google has not indexed;
  3. the month pages people search for now: this month and the next two (PDUFA calendar, readouts), and last month
     and this month (FDA approvals, CRLs), this month first;
  4. the studies and hubs (calendar, decisions/2026, CRL, timing study, run-up study);
  0. pinned recrawls (PINNED below): an indexed page whose facts changed, asked for once until the pin's end date;
     and (2026-12-31) any open event page whose goal date moved after Google last crawled it, so Google's copy still
     shows the old date;
  5. every other hub (sitemap-hubs.xml, plus the /crl and /fda-approvals hubs), by kind of page (studies and
     explainers first, per-company earnings pages last), then shallowest first.

2026-12-02 (OMW "sharpen the plow"): Search Console showed every page requested Nov 20-27 indexed within days, while
97% of Google's own crawl went to re-crawling pages it already had and 2,355 sitemap URLs sat "Discovered - currently
not indexed". So the 10 requests a day are what moves pages into the index, and they go to the pages people search
for. Tier 5 used to sort by sitemap lastmod, which the nightly refresh bumps on hundreds of hubs at once, so the list
fell back to alphabetical conference pages; the month pages in tier 3 were only reached when nothing else was left.

URLs known to be indexed (`_google_indexed.json`, list of paths, kept by whoever reads the console) and URLs requested
in the last 7 days (`_google_requested.json`, {path: "YYYY-MM-DD"}) are skipped, so the list moves on each day. Mark a
request done with:  python build_google_request_list.py --requested /pdufa/CAPR-deramiocel /crl
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

OUT = os.path.join(HERE, "_google_request_indexing.txt")
IDX = os.path.join(HERE, "_google_indexed.json")
REQ = os.path.join(HERE, "_google_requested.json")
DEMAND = os.path.join(HERE, "_google_demand.json")
BING = os.path.join(HERE, "_bing_page_demand.json")
STATUS = os.path.join(HERE, "_google_index_status.json")
DEMAND_DAYS = 45
AHEAD_DAYS = 120
HUBS = ["/calendar", "/decisions/2026", "/fda-decisions-today", "/crl", "/research/fda-decision-timing", "/research/fda-decision-timing/2027", "/runup-by-year",
        "/fda-approval-decisions-this-week", "/calendar/2027", "/readouts/oncology", "/sitemap", "/fda-approval-letters"]
N = 10
# Tier 0 (2026-12-17, David "Add it"): pages Google has indexed but whose facts changed, so the indexed copy is stale.
# A pin skips the indexed check but not the 7-day requested check, and drops off after its end date (Eastern).
PINNED = [
    ("/pdufa/CORT-relacorilant", "recrawl: goal date moved to 2027-03-17 (Corcept release 2026-12-11)", "2026-12-24"),
    # 2026-12-24 (SEO thread, round 4): pages that now answer a tracked AI question in their first sentence and that
    # Google has not indexed (Search Console: /fda-approvals "Discovered - currently not indexed", /fda-approvals/2026
    # unknown to Google, /learn/what-is-a-crl crawled Dec 16 and not indexed). These go first until each is requested.
    ("/fda-approvals", "recrawl: first sentence now answers: approvals by month and year (PR 872)", "2027-01-07"),
    ("/fda-approvals/2026", "recrawl: new page, 2026 approvals count in its first sentence (PR 872)", "2027-01-07"),
    ("/learn/what-is-a-crl", "recrawl: CRL explainer now quotes the FDA's released-letter counts (PR 872)", "2027-01-07"),
    ("/crl/review-clock", "recrawl: opens with the 304-day median, receipt to CRL (PR 872)", "2027-01-07"),
    ("/research/fda-decision-timing", "recrawl: headline gives the early, on-time and late shares (PR 872)", "2027-01-07"),
    # 2026-12-24 (PR 890): the run-up study's by-size figures came down while company sizes are re-measured at each
    # decision date; its title and description changed, and an indexed copy would still quote the old figures.
    ("/research/pdufa-stock-run-up-by-market-cap", "recrawl: by-size figures held, new title and description (PR 890)",
     "2027-01-07"),
]


def load(p, d):
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else d


MON = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
       "december"]
# Tier 5 order: lower first. Unlisted top-level pages sit with the explainers; unlisted deeper pages after conferences.
KINDS = [("/research", "study"), ("/learn", "explainer"), ("/readouts", "readouts"), ("/calendar", "calendar"),
         ("/condition", "condition"), ("/decisions", "decisions"), ("/crl", "CRLs"), ("/fda-approvals", "approvals"),
         ("/devices", "devices"), ("/conferences", "conferences"), ("/conference/", "conference"),
         ("/patent-cliff", "patent cliff"), ("/earnings", "earnings")]


def kind(u):
    for i, (pre, name) in enumerate(KINDS):
        if u == pre or u.startswith(pre + "/") or (pre.endswith("/") and u.startswith(pre)):
            return (i, name)
    return (1.5, "page") if u.count("/") <= 1 else (len(KINDS) - 2.5, "page")


def name_ok(u):
    """Tier 5 takes hubs only: decision, event and ticker leaves come through tiers 1-2 or not at all."""
    return not u.startswith(("/fda-decision/", "/pdufa/", "/adcomm/", "/ticker/", "/drug/", "/fda-application/"))


def moved_since_crawl(rows, status):
    """Tier 0 (2026-12-31): (path, why) for open event pages Google indexed before their goal date last moved.

    Corcept's relacorilant page was the case: crawled Nov 27, goal date extended Dec 11 from Dec 17 to Mar 17, 2027, so
    Google's copy gave a passed date for weeks. Reads the row's own date history and Google's last crawl date."""
    out = []
    for r in rows:
        u, st = str(r.get("url") or ""), status.get(str(r.get("url") or "")) or {}
        hist = [h for h in (r.get("_d") or {}).get("date_history") or [] if h.get("changed")]
        if r.get("type") != "PDUFA" or r.get("st") not in ("Upcoming", "Awaiting") or len(hist) < 2 or not st.get("crawled"):
            continue
        moved = max(str(h["changed"]) for h in hist)
        if st.get("verdict") == "PASS" and st["crawled"] < moved:
            out.append((u, f"recrawl: goal date moved {moved} to {r.get('d')}, Google's copy is from {st['crawled']}"))
    return sorted(set(out))


def bing_demand_pages(today, doc=None):
    """Tier 2b, second source (2026-12-31): (path, why) for pages Bing shows searchers, most impressions first."""
    doc = load(BING, {}) if doc is None else doc
    try:
        as_of = dt.date.fromisoformat(str(doc.get("as_of") or ""))
    except ValueError:
        return []
    if (today - as_of).days > DEMAND_DAYS:
        return []
    rows = sorted(doc.get("pages") or [], key=lambda r: (-int(r.get("impressions") or 0), str(r.get("path"))))
    return [(r["path"], f"search demand: {int(r['impressions']):,} Bing impressions ({as_of.isoformat()} read)")
            for r in rows if str(r.get("path") or "").startswith("/") and int(r.get("impressions") or 0) >= 50]


def demand_pages(today, doc=None):
    """Tier 2b (2026-12-20, OMW): (path, why) for pages with proven search demand, most impressions first.

    Search Console showed Google answering drug-name queries (vanrafia, ibudilast, tolebrutinib...) with /sitemap at
    positions 1-8 while the drug pages sat 'Discovered - currently not indexed'; only 8 of 1,008 drug pages were known
    indexed and the list's tiers never reached a drug page. A file older than DEMAND_DAYS is ignored, so stale demand
    never crowds out the tiers below."""
    doc = load(DEMAND, {}) if doc is None else doc
    try:
        as_of = dt.date.fromisoformat(str(doc.get("as_of") or ""))
    except ValueError:
        return []
    if (today - as_of).days > DEMAND_DAYS:
        return []
    rows = sorted(doc.get("pages") or [], key=lambda r: (-int(r.get("impressions") or 0), str(r.get("path"))))
    return [(r["path"], f"search demand: '{r.get('query')}' {int(r.get('impressions') or 0)} impressions on other pdufa.bio pages "
                        f"({as_of.isoformat()} read)") for r in rows if str(r.get("path") or "").startswith("/")]


def month_pages(today):
    """Tier 3: (path, why) for the month pages people search for around today, this month first."""
    out = []
    for k in (0, 1, 2, -1):
        y, m = divmod(today.month - 1 + k, 12)
        y, m = today.year + y, MON[m]
        ym = f"{m.capitalize()} {y}"
        if k >= 0:
            out += [(f"/calendar/{y}/{m}", f"PDUFA dates in {ym}"), (f"/readouts/{y}/{m}", f"readouts in {ym}")]
        if k < 0 or (k == 0 and today.day >= 8):   # this month's approvals/CRLs page is near-empty in its first week
            out += [(f"/fda-approvals/{y}/{m}", f"FDA approvals in {ym}"), (f"/crl/{y}/{m}", f"CRLs in {ym}")]
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--requested", nargs="*"); a = ap.parse_args()
    today = eastern_today()
    req = load(REQ, {})
    if a.requested:
        for u in a.requested:
            req[u.rstrip("/") or "/"] = today.isoformat()
        io.open(REQ, "w", encoding="utf-8").write(json.dumps(req, indent=1, sort_keys=True) + "\n")
    indexed = set(load(IDX, {"indexed": []}).get("indexed", []))
    recent = {u for u, d in req.items() if (today - dt.date.fromisoformat(d)).days < 7}
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    exists = lambda u: os.path.exists(os.path.join(SITE, *u.strip("/").split("/"), "index.html"))
    week = (today - dt.timedelta(days=7)).isoformat()
    soon = (today + dt.timedelta(days=AHEAD_DAYS)).isoformat()
    cand = moved_since_crawl(rows, load(STATUS, {}))
    cand += [(u, why) for u, why, until in PINNED if today.isoformat() <= until]
    pinned = {u for u, _ in cand}
    for r in sorted(rows, key=lambda r: str(r.get("dcd") or ""), reverse=True):
        u = str(r.get("url") or "")
        if r.get("st") == "Decided" and u.startswith("/fda-decision/") and str(r.get("dcd") or "") >= week:
            cand.append((u, f"decision {r.get('dcd')}: {r['t']} {str(r.get('name') or '')[:50]}"))
    for r in sorted(rows, key=lambda r: str(r.get("d") or "")):
        u = str(r.get("url") or "")
        if (r.get("type") == "PDUFA" and r.get("st") in ("Upcoming", "Awaiting") and u.startswith("/pdufa/")
                and today.isoformat() <= str(r.get("d") or "") <= soon):
            cand.append((u, f"goal date {r['d']}: {r['t']} {str(r.get('name') or '')[:50]}"))
    cand += bing_demand_pages(today) + demand_pages(today)
    cand += month_pages(today)
    cand += [(u, "hub / study") for u in HUBS]
    # 5. (2026-11-27) any other hub, so the list never runs dry while hubs Google has not indexed remain (on 11-27
    #    tiers 1-3 left 2 URLs and 10 slots). 2026-12-02: ordered by kind of page, not by lastmod (see the docstring).
    paths = []
    for name in ("sitemap-hubs.xml", "sitemap-decisions.xml"):
        sm = os.path.join(SITE, name)
        if os.path.exists(sm):
            paths += re.findall(r"<loc>https://www\.pdufa\.bio([^<]*)</loc>", io.open(sm, encoding="utf-8").read())
    paths = [u or "/" for u in paths if name_ok(u or "/")]
    cand += [(u, f"hub ({kind(u)[1]})") for u in sorted(set(paths), key=lambda u: (kind(u)[0], u.count("/"), u))]
    out, seen = [], set()
    for u, why in cand:
        if u in seen or (u in indexed and u not in pinned) or u in recent or not exists(u):
            continue
        seen.add(u)
        out.append((u, why))
        if len(out) == N:
            break
    body = (f"# Google Search Console: request indexing for these, in order ({today.isoformat()} Eastern).\n"
            f"# About 10 requests a day per property. Then run: python build_google_request_list.py --requested <paths>\n"
            f"# Skipped: {len(indexed)} known indexed (_google_indexed.json), {len(recent)} requested in the last 7 days.\n")
    body += "".join(f"https://www.pdufa.bio{u}\t# {why}\n" for u, why in out)
    io.open(OUT, "w", encoding="utf-8").write(body)
    print(f"google request list: {len(out)} URL(s) -> {os.path.basename(OUT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

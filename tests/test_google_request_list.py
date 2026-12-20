# -*- coding: utf-8 -*-
"""CI guard: the daily Google "Request indexing" list goes to the pages people search for, and requested pages get
re-inspected so the list learns which of them Google indexed.

WHY (2026-12-02, OMW "sharpen the plow"): Search Console showed every page requested Nov 20-27 indexed within days,
while 97% of Google's own crawl re-crawled pages it already had and 2,355 sitemap URLs sat "Discovered - currently not
indexed". The 10 requests a day are what moves pages into the index. But the list's last tier sorted hubs by sitemap
lastmod, which the nightly refresh bumps on hundreds of pages at once, so on Dec 1 it offered ten alphabetical
conference pages while the month's readout page waited. And gsc_index_status.py never re-inspected a requested page
soon after the request, so /research/fda-decision-timing/since-2024 (requested Nov 27, ranking ~5th by Dec 1) still read
"unknown to Google" and stayed on offer. Checks:

  1. month pages: this month and the next two for PDUFA dates and readouts; last month for approvals and CRLs, and
     this month's only from the 8th (in its first week that page reads "0 approvals");
  2. last-tier order is by kind of page: studies and explainers before conferences, earnings pages last;
  3. the list built from the real site has 10 URLs (or the tiers ran dry), each an existing page, none known indexed,
     none requested in the last 7 days, and its tiers come in order (no month page after a last-tier hub);
  4. gsc_index_status.pick puts a page requested 5 days ago and not yet found indexed ahead of never-inspected pages,
     and skips one already indexed.

  5. (2026-12-20) search-demand pages (_google_demand.json) come most impressions first, right after goal-date pages,
     and a demand file older than DEMAND_DAYS offers nothing.

Plants (must FAIL): PLANT=flat (every page the same kind, the old near-alphabetical order); PLANT=stale (the demand
file never expires).

    python tests/test_google_request_list.py
"""
import datetime as dt
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_google_request_list as g  # noqa: E402
import gsc_index_status as s  # noqa: E402

TIER = {"recrawl": 0, "decision": 1, "goal date": 2, "search demand": 2.5, "PDUFA dates in": 3, "readouts in": 3, "FDA approvals in": 3, "CRLs in": 3,
        "hub / study": 4, "hub (": 5}


def tier(why):
    return next(v for k, v in TIER.items() if why.startswith(k))


def test_google_request_list():
    plant = os.environ.get("PLANT", "")
    if plant == "flat":
        g.kind = lambda u: (0, "page")
    if plant == "stale":
        g.DEMAND_DAYS = 10 ** 6
    bad = []
    d1 = [u for u, _ in g.month_pages(dt.date(2026, 12, 1))]
    for u in ("/calendar/2026/december", "/readouts/2026/december", "/calendar/2027/february", "/readouts/2027/january",
              "/fda-approvals/2026/november", "/crl/2026/november"):
        if u not in d1:
            bad.append(f"Dec 1 month pages miss {u}")
    for u in ("/fda-approvals/2026/december", "/crl/2026/december", "/calendar/2026/november"):
        if u in d1:
            bad.append(f"Dec 1 month pages include {u}")
    if "/fda-approvals/2026/december" not in [u for u, _ in g.month_pages(dt.date(2026, 12, 10))]:
        bad.append("Dec 10 month pages miss /fda-approvals/2026/december")
    order = sorted(["/earnings/AMGN", "/conference/AAN", "/research/conference-runup", "/learn/what-is-pdufa",
                    "/patent-cliff/2027"], key=lambda u: (g.kind(u)[0], u.count("/"), u))
    if order.index("/research/conference-runup") > order.index("/conference/AAN") or order[-1] != "/earnings/AMGN":
        bad.append(f"last-tier order by kind is wrong: {order}")

    doc = {"as_of": "2026-12-20", "pages": [{"path": "/drug/b", "query": "b", "impressions": 5},
                                             {"path": "/drug/a", "query": "a", "impressions": 25}]}
    got = [u for u, _ in g.demand_pages(dt.date(2026, 12, 21), doc)]
    if got != ["/drug/a", "/drug/b"]:
        bad.append(f"demand pages not most-impressions first: {got}")
    if g.demand_pages(dt.date(2027, 3, 1), doc):
        bad.append("a demand file 71 days old still offers pages")
    if g.demand_pages(dt.date(2026, 12, 21), {"pages": doc["pages"]}):
        bad.append("a demand file with no as_of date still offers pages")

    out = os.path.join(tempfile.mkdtemp(), "list.txt")
    g.OUT, argv = out, sys.argv
    sys.argv = ["build_google_request_list.py"]
    try:
        g.main()
    finally:
        sys.argv = argv
    rows = [ln.rstrip("\n").split("\t# ") for ln in io.open(out, encoding="utf-8") if ln.startswith("https://")]
    indexed = set(g.load(g.IDX, {"indexed": []}).get("indexed", []))
    req = g.load(g.REQ, {})
    today = g.eastern_today()
    for url, why in rows:
        p = url[len("https://www.pdufa.bio"):] or "/"
        if not os.path.exists(os.path.join(g.SITE, *p.strip("/").split("/"), "index.html")):
            bad.append(f"list offers {p}, which has no page")
        if p in indexed and not why.startswith("recrawl"):   # a tier 0 pin re-asks for an indexed page on purpose
            bad.append(f"list offers {p}, already indexed")
        if p in req and (today - dt.date.fromisoformat(req[p])).days < 7:
            bad.append(f"list offers {p}, requested {req[p]}")
    tiers = [tier(why) for _, why in rows]
    if tiers != sorted(tiers):
        bad.append(f"list tiers out of order: {list(zip(tiers, [u for u, _ in rows]))}")
    if len(rows) != g.N:
        bad.append(f"list has {len(rows)} URLs, expected {g.N}")

    st = {"/a/requested": {"state": "URL is unknown to Google", "checked": "2026-11-27"},
          "/a/indexed": {"state": "Submitted and indexed", "checked": "2026-11-27"}}
    s.load, real = (lambda p, d: {"/a/requested": "2026-11-27", "/a/indexed": "2026-11-27"}
                    if p.endswith("_google_requested.json") else real(p, d)), s.load
    try:
        s.REQ_LIST = os.path.join(tempfile.mkdtemp(), "none.txt")
        got = s.pick({"/a/requested", "/a/indexed", "/b/new1", "/b/new2"}, st, "2026-12-02", 3)
    finally:
        s.load = real
    if not got or got[0] != "/a/requested" or "/a/indexed" in got:
        bad.append(f"gsc pick order {got}: the recently requested, unindexed page must come first, the indexed one never")
    assert not bad, "Google request list:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_google_request_list()
    print("OK Google request list")

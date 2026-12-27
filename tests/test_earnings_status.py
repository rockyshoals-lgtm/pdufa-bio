# -*- coding: utf-8 -*-
"""CI guard for the "status" map in _earnings_manual.json (OMW earnings currency audit, 2026-12-27).

A tracked ticker whose company was acquired, combined into another company or renamed with a new ticker (kind
"ended"), or that is not a drug, biotech or medical company at all (kind "not_tracked"), must never be shown as a
company with a report day ahead or passed. Checks:

  * every entry: a tracked ticker, a known kind, a plain sentence with no dashes the site's style bars, an https
    source, an ISO date, read_by_hand starting with the day read, and a "see" ticker that exists in the cache
  * rule check on constructed data: an "ended" ticker's announced days, ahead or passed, leave gather()'s lists; a
    "not_tracked" ticker leaves every list and the quarter statistics
  * against the built pages (when they exist): no ended or not-tracked ticker in the hub's ahead or passed rows; each
    ended ticker with a page states its status; a not-tracked ticker is in neither the hub's index nor the CSV; and
    every status ticker that qualifies for a page still has one (no URL is dropped)

PLANT=1 marks the first upcoming reporter as ended in memory, and the rule check must fail.

    python tests/test_earnings_status.py
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_earnings_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src", "earnings")


def entry_checks():
    f = []
    if not os.path.exists(B.MANUAL):
        return f
    raw = json.load(io.open(B.MANUAL, encoding="utf-8")).get("status") or {}
    cache = json.load(io.open(B.CACHE, encoding="utf-8")).get("tickers") or {}
    for tk, st in raw.items():
        if tk not in cache:
            f.append(f"{tk}: not in the earnings cache")
        if not isinstance(st, dict) or st.get("kind") not in B.STATUS_KINDS:
            f.append(f"{tk}: kind must be one of {B.STATUS_KINDS}")
            continue
        line = str(st.get("line") or "")
        if not line.strip() or re.search("[\u2013\u2014]", line):
            f.append(f"{tk}: line missing or carries an en or em dash")
        if not B.ok_url(st.get("url")):
            f.append(f"{tk}: source must be https")
        if not B.d_of(st.get("date")):
            f.append(f"{tk}: date must be YYYY-MM-DD")
        if not re.match(r"^20\d\d-\d\d-\d\d: ", str(st.get("read_by_hand") or "")):
            f.append(f"{tk}: read_by_hand must start with the day read")
        if st.get("see") and st["see"] not in cache:
            f.append(f"{tk}: see {st['see']} is not a tracked ticker")
        if tk not in B.statuses():
            f.append(f"{tk}: entry not read by build_earnings_pages.statuses")
    return f


def R(kind, pub, k, **kw):
    r = {"kind": kind, "published_et": pub, "period_key": k, "period": k, "url": "https://example.com/" + pub[:10],
         "title": "t"}
    r.update(kw)
    return r


def rule_checks(plant=False):
    f = []
    today = dt.date(2026, 12, 27)
    rel_a = [R("schedule", "2026-12-20 08:00", "2026Q4", report_date="2027-02-10")]
    rel_p = [R("schedule", "2026-10-20 08:00", "2026Q3", report_date="2026-11-10")]
    rel_q = [R("results", f"2026-{m:02d}-10 07:00", f"2026Q{q}") for q, m in ((1, 5), (2, 8), (3, 11))]
    T = {"AAA": {"name": "A", "rel": rel_a, "P": B.periods(rel_a)},
         "PPP": {"name": "P", "rel": rel_p, "P": B.periods(rel_p),
                 "status": {"kind": "ended", "line": "x", "url": "https://example.com", "date": "2026-11-01"}},
         "NNN": {"name": "N", "rel": rel_q, "P": B.periods(rel_q),
                 "status": {"kind": "not_tracked", "line": "x", "url": "https://example.com", "date": "2026-11-01"}}}
    if plant:
        T["AAA"]["status"] = {"kind": "note", "line": "x", "url": "https://example.com", "date": "2026-11-01"}
        T["PPP"].pop("status")
    ahead, recent, passed, by_q = B.gather(T, today)
    if [x[1] for x in ahead] != ["AAA"]:
        f.append(f"ahead list {[x[1] for x in ahead]}: only the live reporter AAA belongs there")
    if passed:
        f.append(f"passed list {[x[1] for x in passed]}: an ended ticker's passed day must not be listed")
    if any(tk == "NNN" for v in by_q.values() for _, tk in v):
        f.append("a not-tracked ticker is counted in the quarter statistics")
    return f


def page_checks():
    f = []
    hub = os.path.join(SITE, "index.html")
    if not os.path.isfile(hub):
        return f, "no built /earnings (skipped page checks)"
    _, T = B.load(B.CACHE, B.SEC_CACHE)
    doc = io.open(hub, encoding="utf-8").read()
    gone = {tk for tk, t in T.items() if B.ended(t)}
    for kind, tk in re.findall(r'data-earn-(ahead|passed|recent)="([^"|]+)\|', doc):
        if tk in gone and (kind != "recent" or B.off_topic(T[tk])):
            f.append(f"/earnings {kind} row: {tk} is listed though its status is {B.status_kind(T[tk])}")
    idx = re.search(r'data-earn="index">(.*?)</p>', doc, re.S)
    _dm = re.search(r'"dateModified"\s*:\s*"([\d-]{10})', doc)   # the workflow later writes the hub compactly
    today = B.d_of(_dm.group(1)) if _dm else None
    for tk, t in T.items():
        if not t.get("status"):
            continue
        pg = os.path.join(SITE, tk, "index.html")
        had = B.has_page(t, today or B.eastern_today())
        if had and not os.path.isfile(pg):
            f.append(f"/earnings/{tk}: the page was dropped; a status keeps the URL")
            continue
        if os.path.isfile(pg) and 'data-earn="status"' not in io.open(pg, encoding="utf-8").read():
            f.append(f"/earnings/{tk}: the status line is not on the page")
        if B.off_topic(t) and idx and f'/earnings/{tk}"' in idx.group(1):
            f.append(f"/earnings: not-tracked {tk} is in the index of companies")
    path = os.path.join(SITE, "data", "earnings-dates.csv")
    if os.path.isfile(path):
        off = {tk for tk, t in T.items() if B.off_topic(t)}
        for x in csv.DictReader(io.open(path, encoding="utf-8-sig")):
            if x["ticker"] in off:
                f.append(f"CSV: not-tracked {x['ticker']} has rows")
                break
    return f, f"{len(gone)} ended or not-tracked tickers checked on the built pages"


def main():
    plant = os.environ.get("PLANT") == "1"
    f = entry_checks() + rule_checks(plant)
    pf, note = page_checks()
    f += pf
    if f:
        print("FAIL test_earnings_status:\n  " + "\n  ".join(f))
        return 1
    print(f"ok test_earnings_status: {len(B.statuses())} status entries valid; {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

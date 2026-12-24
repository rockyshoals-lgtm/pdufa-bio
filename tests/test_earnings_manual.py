# -*- coding: utf-8 -*-
"""Guard for _earnings_manual.json (OMW 2026-12-23): report days and results read by hand on the company's own pages.

Each entry must name a tracked ticker, an https source on the company's own domain, the day it was read and what the
page says; a schedule needs a report day; an entry whose source is not a press release must carry the label the pages
print in its place, so an investor-events listing is never shown as "its release of". Facts only.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def test_earnings_manual():
    p = os.path.join(HERE, "_earnings_manual.json")
    if not os.path.exists(p):
        return
    cache = json.load(io.open(os.path.join(HERE, "_earnings_dates.json"), encoding="utf-8"))["tickers"]
    bad = []
    for e in json.load(io.open(p, encoding="utf-8"))["releases"]:
        tk, u = e.get("ticker"), str(e.get("url") or "")
        site = str(e.get("site") or "")
        if tk not in cache:
            bad.append(f"{tk}: not in the earnings cache")
        if not u.startswith("https://") or not site or site not in u:
            bad.append(f"{tk}: source must be https on the company's own site ({u})")
        if not re.match(r"^20\d\d-\d\d-\d\d: ", str(e.get("read_by_hand") or "")):
            bad.append(f"{tk}: read_by_hand must start with the day read")
        if e.get("kind") not in ("schedule", "results"):
            bad.append(f"{tk}: kind {e.get('kind')!r}")
        if e.get("kind") == "schedule" and not re.match(r"^20\d\d-\d\d-\d\d$", str(e.get("report_date") or "")):
            bad.append(f"{tk}: a schedule needs report_date")
        if "events" in u and not (e.get("source_label") and e.get("source_link_text")):
            bad.append(f"{tk}: an investor-events listing needs source_label and source_link_text")
    import build_earnings_pages as b
    _, T = b.load(b.CACHE)
    for e in json.load(io.open(p, encoding="utf-8"))["releases"]:
        if e["ticker"] in T and not any(r.get("url") == e["url"] and r.get("kind") == e["kind"]
                                        for r in T[e["ticker"]]["rel"]):
            bad.append(f"{e['ticker']}: entry not merged by build_earnings_pages.add_manual")
    assert not bad, "_earnings_manual.json:\n  " + "\n  ".join(bad)
    print("ok test_earnings_manual")


if __name__ == "__main__":
    test_earnings_manual()

# -*- coding: utf-8 -*-
"""The /calendar year-end sentence names the grid's own year, whatever today's date.

PR 837 review (2026-12-24): once no goal date is left in the grid's year, build_hub_lede writes "No FDA PDUFA goal
date is still ahead in {year}; N are already set for {year+1} and later, the next on ...". The year came from
today's date, so on Jan 1, 2027, with the grid still ending in December 2026, it would have read "No FDA PDUFA goal
date is still ahead in 2027" while 2027's dates were the next ones listed. This renders the sentence with the clock
set to Dec 31, 2026 and to Jan 1, 2027 against the published pages and fails if a year-end sentence names any year
other than the grid's last, or calls a later year anything but the next one.

    python tests/test_calendar_yearend_lede.py
"""
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_hub_lede as H  # noqa: E402


def main():
    cal = os.path.join(H.SITE, "calendar", "index.html")
    doc = open(cal, encoding="utf-8", errors="replace").read()
    heads = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>', doc)
    if not heads:
        print("SKIP: /calendar has no month heads")
        return 0
    grid = int(max(heads))
    rows = H.parse(re.sub(re.escape(H.B) + ".*?" + re.escape(H.E), "", doc, flags=re.S))
    real = H._eastern_today
    bad, seen = [], 0
    try:
        for day in (dt.date(grid, 12, 31), dt.date(grid + 1, 1, 1)):
            H._eastern_today = lambda d=day: d
            s = H.sentence("calendar", rows)
            m = re.search(r"No FDA PDUFA goal date is still ahead in (\d{4}); [\d,]+ (?:are|is) already set for (\d{4})",
                          s)
            if not m:
                continue
            seen += 1
            if int(m.group(1)) != grid or int(m.group(2)) != grid + 1:
                bad.append(f"{day}: \"{m.group(0)}\" (grid ends in {grid})")
    finally:
        H._eastern_today = real
    if bad:
        print("FAIL: the year-end sentence names the wrong year:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: year-end sentence checked on {seen} simulated day(s); it names {grid}, the grid's last year")
    return 0


if __name__ == "__main__":
    sys.exit(main())

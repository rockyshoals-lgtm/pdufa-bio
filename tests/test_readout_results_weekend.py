# -*- coding: utf-8 -*-
"""CI guard: a reported readout released on a non-trading day gets the next session's close, and a past day with no
price data never says "reported today".

WHY (live check 2026-11-29): MLYS (Sun Nov 8), ZYME (Sat Oct 24) and ALNY (Sun Nov 8) showed "reported today; day-of
close is logged after the market close / close pending" for weeks on /readouts, because the renderer looked only for
a bar on the release's own date. Runs offline with fixed prices.

    python tests/test_readout_results_weekend.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_readout_results as b  # noqa: E402

PRICES = {"RECENT": [("2026-11-06", 30.0)],                       # Sat Nov 7 release, built Sun Nov 8: no Monday bar yet
          "NEWSYM": [("2026-11-09", 5.0), ("2026-11-10", 5.5)],    # history starts after the release (renamed symbol)
          "HOLIDAY": [("2026-11-25", 8.0), ("2026-11-27", 8.8)],   # Thanksgiving Thursday release, no Nov 26 bar
          "WKND": [("2026-11-05", 20.0), ("2026-11-06", 21.0), ("2026-11-09", 23.1), ("2026-11-10", 22.0)],
          "WKDY": [("2026-10-20", 10.0), ("2026-10-21", 11.0), ("2026-10-22", 12.0)]}
ENTRIES = [{"id": "x1", "t": "WKND", "drug": "weekend drug", "reported_date": "2026-11-08", "outcome": "reported"},
           {"id": "x2", "t": "WKDY", "drug": "weekday drug", "reported_date": "2026-10-21", "outcome": "reported"},
           {"id": "x4", "t": "RECENT", "drug": "recent drug", "reported_date": "2026-11-07", "outcome": "reported"},
           {"id": "x5", "t": "NEWSYM", "drug": "new symbol drug", "reported_date": "2026-11-07", "outcome": "reported"},
           {"id": "x6", "t": "HOLIDAY", "drug": "holiday drug", "reported_date": "2026-11-26", "outcome": "reported"},
           {"id": "x3", "t": "NODATA", "drug": "no data drug", "reported_date": "2026-08-10", "outcome": "reported"}]


def row(sec, t):
    m = re.search(r'<div class="t">%s &middot; .*?<div class="d">(.*?)</div></div>(.*?)</a>' % t, sec)
    return (re.sub("<[^>]+>", "", m.group(1)), re.sub("<[^>]+>", "", m.group(2))) if m else (None, None)


def main():
    b.poly_daily_dated = lambda key, t, s, e: [x for x in PRICES.get(t, []) if s <= x[0] <= e]
    b.load_confirmed = lambda: ENTRIES
    b._today_et = lambda: "2026-11-30"
    sec = b.build_section([], "k", 0)
    bad = []
    d, v = row(sec, "WKND")
    if v != "+10.0%" or "2026-11-09 close" not in (d or ""):
        bad.append(f"weekend release: {d!r} {v!r} (want the Nov 9 close vs Nov 6, +10.0%)")
    d, v = row(sec, "WKDY")
    if v != "+10.0%" or "day-of close" not in (d or ""):
        bad.append(f"weekday release: {d!r} {v!r} (want day-of +10.0%)")
    d, v = row(sec, "NODATA")
    if "reported today" in (d or "") or v != "no price data":
        bad.append(f"past day without prices: {d!r} {v!r} (want 'no price data')")
    d, v = row(sec, "NEWSYM")
    if v != "no price data":
        bad.append(f"no close before a weekend release, weeks later: {d!r} {v!r} (want 'no price data', not pending)")
    d, v = row(sec, "HOLIDAY")
    if "weekend" in (d or "") or "2026-11-27 close" not in (d or "") or v != "+10.0%":
        bad.append(f"weekday holiday release: {d!r} {v!r} (want the Nov 27 close, not called a weekend)")
    # a weekend release the day after: the next session has not printed yet, so it is pending, not "no price data"
    b._today_et = lambda: "2026-11-08"
    b._day_bar_final = lambda day: day < "2026-11-08"
    sec = b.build_section([], "k", 0)
    d, v = row(sec, "RECENT")
    if v != "close pending" or "reported today" in (d or ""):
        bad.append(f"Saturday release seen on Sunday: {d!r} {v!r} (want 'close pending', not 'reported today')")
    if bad:
        print("FAIL: " + "; ".join(bad))
        return 1
    print("OK -- a weekend or holiday release gets the next session's close; a recent one stays pending; an old one "
          "without prices says so.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

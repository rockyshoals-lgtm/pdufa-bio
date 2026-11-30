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

PRICES = {"WKND": [("2026-11-05", 20.0), ("2026-11-06", 21.0), ("2026-11-09", 23.1), ("2026-11-10", 22.0)],
          "WKDY": [("2026-10-20", 10.0), ("2026-10-21", 11.0), ("2026-10-22", 12.0)]}
ENTRIES = [{"id": "x1", "t": "WKND", "drug": "weekend drug", "reported_date": "2026-11-08", "outcome": "reported"},
           {"id": "x2", "t": "WKDY", "drug": "weekday drug", "reported_date": "2026-10-21", "outcome": "reported"},
           {"id": "x3", "t": "NODATA", "drug": "no data drug", "reported_date": "2026-08-10", "outcome": "reported"}]


def row(sec, t):
    m = re.search(r'<div class="t">%s &middot; .*?<div class="d">(.*?)</div></div>(.*?)</a>' % t, sec)
    return (re.sub("<[^>]+>", "", m.group(1)), re.sub("<[^>]+>", "", m.group(2))) if m else (None, None)


def main():
    b.poly_daily_dated = lambda key, t, s, e: [x for x in PRICES.get(t, []) if s <= x[0] <= e]
    b.load_confirmed = lambda: ENTRIES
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
    if bad:
        print("FAIL: " + "; ".join(bad))
        return 1
    print("OK -- a non-trading-day release gets the next session's close; a past day without prices says so.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

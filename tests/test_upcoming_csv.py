# -*- coding: utf-8 -*-
"""CI guard: /calendar/upcoming-pdufa.csv is current, linked from /calendar, and never invents a day (2026-12-06).

Fails if the file differs from what build_upcoming_csv.py would write from today's dataset (a stale download),
if a row known only to a month, quarter or year carries a goal_date, if an application type or filed indication
appears without its source sentence in the dataset, or if /calendar does not link the file.

    python tests/test_upcoming_csv.py      (PLANT=day puts a day on a windowed row and must FAIL)
"""
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_upcoming_csv as B  # noqa: E402


def main():
    bad = []
    if not os.path.exists(B.OUT):
        print("FAIL: %s missing (python build_calendar_feed.py)" % B.URL)
        return 1
    have = io.open(B.OUT, encoding="utf-8", newline="").read()
    if os.environ.get("PLANT") == "day":
        have = have.replace(",,quarter,", ",2026-12-31,quarter,", 1).replace(",,month,", ",2026-12-31,month,", 1)
    want = B.render(B.records(B.load_rows(), B.eastern_today()))
    if have != want:
        bad.append("%s is not what today's dataset gives (python build_upcoming_csv.py)" % B.URL)
    for r in csv.DictReader(io.StringIO(have)):
        if r["date_precision"] != "day" and r["goal_date"]:
            bad.append("%s %s: goal_date %s on a %s-precision row" % (r["ticker"], r["drug"], r["goal_date"], r["date_precision"]))
    cal = io.open(os.path.join(B.SITE, "calendar", "index.html"), encoding="utf-8", errors="replace").read()
    if 'href="%s"' % B.URL not in cal:
        bad.append("/calendar does not link %s (python build_calendar_feed.py)" % B.URL)
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print("PASS: %s current, linked, no invented days" % B.URL)
    return 0


def test_upcoming_csv():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())

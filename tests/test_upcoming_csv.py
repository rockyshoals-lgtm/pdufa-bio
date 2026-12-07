# -*- coding: utf-8 -*-
"""CI guard: /calendar/upcoming-pdufa.csv is current, linked from /calendar, and never invents a day (2026-12-06).

Fails if the file differs from what build_upcoming_csv.py would write from today's dataset (a stale download),
if a row known only to a month, quarter or year carries a date, if a goal the sponsor has not announced carries a window, if an application type or filed indication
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
    have = io.open(B.OUT, encoding="utf-8-sig", newline="").read()
    if os.environ.get("PLANT") == "day":
        planted = have.replace(",,month,", ",2026-12-31,month,", 1)
        planted = planted if planted != have else have.replace(",,not_announced,", ",2026-12-31,not_announced,", 1)
        if planted == have:
            print("FAIL: PLANT=day found no windowed or unannounced row to plant a day on")
            return 1
        have = planted
    want = B.render(B.records(B.load_rows(), B.eastern_today()))
    if have != want:
        bad.append("%s is not what today's dataset gives (python build_upcoming_csv.py)" % B.URL)
    for r in csv.DictReader(io.StringIO(have)):
        if r["date_precision"] != "day" and r["date"]:
            bad.append("%s %s: date %s on a %s-precision row" % (r["ticker"], r["drug"], r["date"], r["date_precision"]))
        if r["date_precision"] == "not_announced" and r["window"]:
            bad.append("%s %s: a window on a goal the sponsor has not announced" % (r["ticker"], r["drug"]))
        if (r["application_type"] or r["filed_for"]) and not r["label_source_url"]:
            bad.append("%s %s: application type or use with no source" % (r["ticker"], r["drug"]))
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

# -*- coding: utf-8 -*-
"""CI guard (2026-12-13): an event page that a PENDING dataset row links never takes an archive decision.

/pdufa/AZN-orpathys-tagrisso-saffron, linked by the pending Orpathys row (PDUFA Q2 2027), was stamped "Approved
February 20, 2026" (a Calquence approval) by mark_event_pages_decided's archive fallback. PR 665 fixed the two
matching faults; this guard covers the class: while the dataset row is pending, the page is that row's event, so
an archive decision that matches it by name and window is still not its decision.

The guard runs main() on a throwaway site: one pending row whose url is /pdufa/ZZQ-widgetmab (target this month)
and an archive approval of "Widgetmab" ten days ago, inside the month window. It fails if the page changes.

    python tests/test_pending_page_not_archive_stamped.py
"""
import datetime as dt
import io
import json
import os
import shutil
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import mark_event_pages_decided as M  # noqa: E402


def main():
    today = dt.date.today()
    mon = f"{M._MONTHS[today.month - 1]} {today.year}"
    end = (dt.date(today.year + (today.month == 12), today.month % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
    recent = (today - dt.timedelta(days=10)).isoformat()
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "api", "v1"))
        os.makedirs(os.path.join(tmp, "decisions"))
        os.makedirs(os.path.join(tmp, "pdufa", "ZZQ-widgetmab"))
        rows = [{"id": "pdufa_zzq_test", "t": "ZZQ", "company": "Zzq Bio", "type": "PDUFA", "st": "Upcoming",
                 "d": end, "dp": "month", "name": "Widgetmab - (TEST-1)", "url": "/pdufa/ZZQ-widgetmab",
                 "_d": {"indication": "test disease"}}]
        io.open(os.path.join(tmp, "api", "v1", "dataset.mjs"), "w", encoding="utf-8").write(
            "export default " + json.dumps(rows) + ";\n")
        io.open(os.path.join(tmp, "decisions", "index.html"), "w", encoding="utf-8").write(
            f'<a href="/fda-decision/ZZQ-{recent}">Approved: Widgetmab</a>')
        page = os.path.join(tmp, "pdufa", "ZZQ-widgetmab", "index.html")
        doc = (f"<html><head><title>ZZQ PDUFA date: Widgetmab, {mon} | pdufa.bio</title></head><body>"
               f'<h1>ZZQ PDUFA date: Widgetmab</h1>'
               f'<div class="kv"><span>FDA PDUFA target date</span><b>{mon}</b></div></body></html>')
        io.open(page, "w", encoding="utf-8").write(doc)
        M.SITE = tmp
        M.load_hand_links = lambda: {}
        try:
            M.main()
        except Exception as e:  # noqa: BLE001 -- an attempt to stamp the page is the failure
            print(f"FAIL: main() tried to treat the pending page as decided and raised {e!r}")
            return 1
        after = io.open(page, encoding="utf-8").read()
        if after != doc:
            print("FAIL: /pdufa/ZZQ-widgetmab, linked by a pending row, was changed by the archive fallback")
            return 1
        print("OK -- a page that a pending dataset row links takes no archive decision.")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

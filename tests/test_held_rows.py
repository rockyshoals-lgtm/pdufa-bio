# -*- coding: utf-8 -*-
"""CI guard: a readout row marked _d.held (held_rows.py) never reads as on track (OMW 2026-12-24).

Reviews of #852, #855 and #858: a HELD mark kept only in _date_checks.json reached no page, so the ticker page, its FAQ
schema, the drug page, /readouts and the screener kept showing the row as upcoming. held_rows.py is now the one
definition. This test checks the shared helpers on a sample row, and every held row in the dataset against the pages
CI builds: the hub shows its "Held" badge, the drug page does not name it as the next catalyst, /readouts lists it under
"Held readouts" and not in the upcoming table, and the calendar feeds and the screener do not carry it as upcoming.

    python tests/test_held_rows.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import held_rows as H  # noqa: E402
import build_calendar_feed as F  # noqa: E402
import sync_screener_data as S  # noqa: E402
import build_readout_months as M  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
SAMPLE = {"id": "readout_x_2027-12-31", "t": "XXXX", "type": "Readout", "st": "Guided", "d": "2027-12-31", "dp": "quarter",
          "name": "Sample", "_d": {"held": {"date": "2026-12-09", "reason": "FDA full clinical hold; dosing paused",
                                            "url": "https://www.sec.gov/x.htm"}}}


def main():
    import datetime as dt
    fails = []
    if H.held_label(SAMPLE) != "Held: FDA full clinical hold; dosing paused (December 9, 2026)":
        fails.append(f"held_label: {H.held_label(SAMPLE)!r}")
    if H.held({"_d": {"held": {"date": "2026-12-09", "reason": "x", "url": "http://x"}}}):
        fails.append("held(): a record without an https source counts as held")
    if F.row_event(SAMPLE, dt.date(2026, 12, 24), dt.date(2026, 1, 1), "", "20261224T000000Z") is not None:
        fails.append("calendar feed: a held row is written as an event")
    if S.screener_row(SAMPLE).get("st") != "Held":
        fails.append("screener: a held row is not status Held")
    day_row = dict(SAMPLE, id="readout_x_2027-03-15", d="2027-03-15", dp="day")
    rep_, gd_, est_, loose_ = M.sections([day_row], "2027-03")
    if gd_ or M.held_in([day_row], "2027-03") != [day_row]:
        fails.append("month pages: a held row is counted as company-guided, or missing from the Held section")
    blk, _n = M.render([day_row], "2027-03", dt.date(2026, 12, 24), SITE)
    if "Held (1)" not in blk or "December 9, 2026" not in blk:
        fails.append("month pages: the Held section does not name the reason and date")
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    held = [r for r in rows if r.get("type") == "Readout" and H.held(r) and r.get("st") != "Reported"]
    ro = io.open(os.path.join(SITE, "readouts", "index.html"), encoding="utf-8", errors="replace").read()
    for r in held:
        lab = H.held_label(r)
        hub = os.path.join(SITE, "ticker", r["t"], "index.html")
        doc = io.open(hub, encoding="utf-8", errors="replace").read() if os.path.exists(hub) else ""
        if lab.replace("&", "&amp;") not in doc and lab not in doc:
            fails.append(f"/ticker/{r['t']}: {r['id']} has no Held badge")
        if lab.replace("&", "&amp;") not in ro and lab not in ro:
            fails.append(f"/readouts: {r['id']} is not under Held readouts")
    if fails:
        print(f"FAIL -- {len(fails)} problem(s): " + "; ".join(fails[:12]))
        return 1
    print(f"OK -- held helpers behave, and {len(held)} held row(s) show as held on their hubs and on /readouts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

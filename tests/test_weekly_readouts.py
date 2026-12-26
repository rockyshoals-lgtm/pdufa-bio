# -*- coding: utf-8 -*-
"""The weekly page's readout lists come from company statements only (OMW 2026-12-26).

/fda-approval-decisions-this-week lists readouts reported this week, readouts a company dated to a day this week or
next, and company windows closing by the end of next week. A registry estimate (status Estimated, a ClinicalTrials.gov
completion date) must never appear there, and each list must match what readout_sections() computes from the dataset.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def main():
    import build_weekly_decisions as W
    from site_dates import eastern_today
    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    est = {r["id"]: r for r in rows if r.get("type") == "Readout" and r.get("st") == "Estimated"}
    today = dt.date(2026, 12, 25)
    mon = today - dt.timedelta(days=today.weekday())
    sun, nmon, nsun = mon + dt.timedelta(days=6), mon + dt.timedelta(days=7), mon + dt.timedelta(days=13)
    # a fixture row: a registry estimate dated this week must not be listed
    fake = {"id": "readout_zzzz_test", "t": "ZZZZ", "type": "Readout", "st": "Estimated", "d": today.isoformat(),
            "dp": "day", "name": "registry-only test row", "_d": {}}
    # 2026-12-26 (red team, PR 988): a window with no stated last day ("around year-end 2026") is never listed as
    # closing on its sort key; a hard end ("by year-end 2026") is.
    soft = {"id": "readout_zzzy_test", "t": "ZZZY", "type": "Readout", "st": "Guided", "d": "2026-12-31", "dp": "year",
            "name": "soft window test row", "_d": {"guided_label": "around year-end 2026", "guided_precision": "year"}}
    hard = {"id": "readout_zzzx_test", "t": "ZZZX", "type": "Readout", "st": "Guided", "d": "2026-12-31", "dp": "year",
            "name": "hard window test row", "_d": {"guided_label": "by year-end 2026", "guided_precision": "year"}}
    soft2 = dict(soft, id="readout_zzzw_test", t="ZZZW", name="season window test row",
                 _d={"guided_label": "winter 2026", "guided_precision": "year"})
    soft3 = dict(soft, id="readout_zzzv_test", t="ZZZV", name="thereafter window test row",
                 _d={"guided_label": "last patient visit in December 2026 with top-line results shortly thereafter",
                     "guided_precision": "year"})
    html, n_rep, n_dated, n_close = W.readout_sections(rows + [fake, soft, soft2, soft3, hard], mon, sun, nmon, nsun,
                                                       today, W.esc, W.pretty)
    page = "".join(html)
    bad = []
    if "registry-only test row" in page:
        bad.append("a registry estimate (status Estimated) appears in the weekly readout lists")
    for r in est.values():
        if f'>{r.get("t")} &middot;' in page and str(r.get("name")) in page:
            bad.append(f"registry estimate listed: {r['id']}")
    if "soft window test row" in page:
        bad.append("a window the company called 'around' is listed as closing on an end day it never gave")
    for nm in ("season window test row", "thereafter window test row"):
        if nm in page:
            bad.append(f"{nm}: a window with no stated end is listed as closing")
    if "hard window test row" not in page:
        bad.append("a 'by year-end' window closing this week is missing from the closing list")
    if not page.count("<h2>") == 3:
        bad.append("expected three readout sections")
    # the live page, when built, carries the same counts as today's dataset
    live = os.path.join(HERE, "pdufa_site_src", W.PATH, "index.html")
    if os.path.exists(live) and "Clinical readouts reported this week" in io.open(live, encoding="utf-8").read():
        t = eastern_today()
        m = t - dt.timedelta(days=t.weekday())
        _, a, b, c = W.readout_sections(rows, m, m + dt.timedelta(days=6), m + dt.timedelta(days=7),
                                        m + dt.timedelta(days=13), t, W.esc, W.pretty)
        h = io.open(live, encoding="utf-8").read()
        for label, n in (("Clinical readouts reported this week", a), ("Readouts the companies dated for this week and next", b)):
            if f"{label} ({n})" not in h:
                bad.append(f"live page: '{label}' does not show {n} (rebuild with build_weekly_decisions.py)")
    if bad:
        print("FAIL test_weekly_readouts:\n  " + "\n  ".join(bad))
        return 1
    print(f"ok test_weekly_readouts: {n_rep} reported, {n_dated} dated, {n_close} windows closing (fixture week)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

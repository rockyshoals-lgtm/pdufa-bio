# -*- coding: utf-8 -*-
"""CI guard: the daily review lists only the passed readouts a person still has to read (2026-12-18).

check_readouts_reported.py used to list every readout whose window closed last month (37 on 2026-12-18, none of
which needed a person). It now marks a row only when a person is needed, over every past window. Pinned here on
synthetic rows (offline, nothing written): what is counted and what is marked, and that a stale automatic
no-topline check comes back to a person.

    python tests/test_readouts_review_list.py
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import check_readouts_reported as M  # noqa: E402

TODAY = dt.date(2026, 12, 18)


def ro(rid, st="Estimated", d="2026-11-15", dp="month", **dd):
    return {"id": rid, "t": "ABC", "type": "Readout", "st": st, "d": d, "dp": dp, "dm": d[:7], "name": rid,
            "_d": dd}


CASES = [
    (ro("rep", st="Reported", dp="day", reported_source_url="https://x/y"), "closed"),
    (ro("rep_nosrc", st="Reported", dp="day"), "open"),
    (dict(ro("rep_urlonly", st="Reported", dp="day"), url="https://clinicaltrials.gov/study/NCT1"), "open"),
    (ro("rev", st="Guided", resolution={"state": "sponsor_release", "reviewed": "2026-12-01"}), "closed"),
    (ro("rel", st="Guided", resolution={"state": "sponsor_release", "date": "2026-11-20", "headline": "h"}), "open"),
    (ro("reg", registry={"overall_status": "TERMINATED"}), "closed"),
    (ro("reg_done_rel", registry={"overall_status": "COMPLETED"},
        resolution={"state": "sponsor_release", "date": "2026-11-30", "headline": "h"}), "open"),
    (ro("reg_done_none", registry={"overall_status": "COMPLETED"}), "open"),
    (ro("reg_str", registry="TERMINATED"), "open"),
    (ro("nt_fresh", d="2026-09-15", resolution={"state": "no_topline", "checked": "2026-12-16",
                                                 "searched": "12 sponsor press releases (FMP)"}), "closed"),
    (ro("nt_lastmonth", resolution={"state": "no_topline", "checked": "2026-12-16"}), "open"),
    (ro("nt_zero", d="2026-09-15", resolution={"state": "no_topline", "checked": "2026-12-16",
                                                "searched": "0 sponsor press releases (FMP)"}), "open"),
    (ro("nt_rev_fresh", resolution={"state": "no_topline", "checked": "2026-12-01", "reviewed": "2026-12-01"}),
     "closed"),
    (ro("nt_rev_old", resolution={"state": "no_topline", "checked": "2026-11-01", "reviewed": "2026-11-01"}),
     "open"),
    (ro("odd_status", st="Delayed"), "open"),
    (dict(ro("bad_d"), _d="oops"), "open"),
    (dict(ro("bad_res"), _d={"resolution": "x"}), "open"),
    (ro("nt_stale", resolution={"state": "no_topline", "checked": "2026-12-01"}), "open"),
    (ro("nt_bad", resolution={"state": "no_topline", "checked": "soon"}), "open"),
    (ro("rpr", resolution={"state": "results_posted_registry", "date": "2026-11-30"}), "open"),
    (ro("none"), "open"),
    (ro("older_none", d="2026-07-15"), "open"),
]


def main():
    fails = []
    for r, want in CASES:
        got, why = M.classify(r, TODAY)
        if got != want:
            fails.append(f"{r['id']}: wanted {want}, got {got} ({why})")
    rows = [c[0] for c in CASES] + [ro("future", d="2026-12-20"), ro("this_month", d="2026-12-01"),
                                    {"id": "p", "type": "PDUFA", "t": "X", "d": "2026-10-01", "st": "Upcoming"},
                                    {"id": None, "type": "Readout", "t": "ABC", "st": "Estimated", "d": "2026-11-15",
                                     "name": "none"}, "not a row"]
    closed, opened = M.run(rows, TODAY)
    ids = {o[3] for o in opened}
    want_open = {str(r["id"]) for r, w in CASES if w == "open"} | {"None"}
    if ids != want_open:
        fails.append(f"run() marked {sorted(ids)}, wanted {sorted(want_open)}")
    if sum(closed.values()) != sum(1 for _, w in CASES if w == "closed"):
        fails.append(f"run() counted {closed}")
    if fails:
        print("FAIL readouts review list:")
        for f in fails:
            print("  " + f)
        return 1
    print(f"OK readouts review list: {len(CASES)} cases; current/future windows and non-readouts left out")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, OMW, upkeep red team): a readout whose window has closed is marked on /screener with what came
of it, in exactly the words the calendar feeds and ticker hubs use (build_calendar_feed._past_readout_label): "Results
presented <day>", "Scheduled date passed, no company results release found", the trial-in-progress wording, and so on.
A window still open gets no mark. Before this, /screener listed such a readout
as a bare date, as if it were still ahead (Immutep's TACTI-003 Part B, presented Dec 14, 2026).

Checks the live page's DATA against the dataset (every resolved readout carries its mark, no unresolved readout carries
one; entries are matched on every other key) and the entry function on fixtures. PLANT=1 drops one mark and must fail.

    python tests/test_screener_resolved_readouts.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sync_screener_data as ssd  # noqa: E402

PAGE = os.path.join(HERE, "pdufa_site_src", "screener", "index.html")
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")


def main():
    bad = []
    import datetime as dt
    T = dt.date(2026, 12, 25)
    base = {"t": "X", "d": "2026-12-14", "dp": "day", "name": "x", "type": "Readout", "st": "Guided"}
    cases = [
        ("presented", dict(base, _d={"resolution": {"state": "sponsor_release", "kind": "presentation", "date": "2026-12-14"}}),
         "Results presented Dec 14, 2026"),
        ("released", dict(base, _d={"resolution": {"state": "sponsor_release", "date": "2026-12-10"}}), "Results released Dec 10, 2026"),
        ("day row, no topline", dict(base, _d={"resolution": {"state": "no_topline"}}),
         "Scheduled date passed, no company results release found"),
        ("month row, no topline", dict(base, d="2026-11-30", dp="month", _d={"resolution": {"state": "no_topline"}}),
         "Window passed, no topline announced"),
        ("window still open", dict(base, d="2027-01-31", dp="month", _d={"resolution": {"state": "no_topline"}}), ""),
        ("trial-in-progress poster", dict(base, _d={"resolution": {"state": "sponsor_release", "kind": "presentation",
                                                                  "date": "2026-12-14", "tip": True,
                                                                  "headline": "Trial in progress"}}), None),
        ("stopped", dict(base, _d={"resolution": {"state": "company_stopped"}}), "Stopped by company"),
        ("reported row", dict(base, st="Reported"), ""),
    ]
    from build_calendar_feed import TIP_LABEL, is_tip
    for name, r, want in cases:
        got = ssd.past_mark(r, T)
        if want is None:   # a trial-in-progress poster: the hubs' study-design wording, never "Results presented"
            want = (TIP_LABEL + ", Dec 14, 2026") if is_tip(r["_d"]["resolution"]) else "Results presented Dec 14, 2026"
            if got.startswith("Results presented") and is_tip(r["_d"]["resolution"]):
                bad.append(f"fixture {name}: a trial-in-progress poster is marked {got!r}")
        if got != want:
            bad.append(f"fixture {name}: mark {got!r}, want {want!r}")
    pdufa = dict(base, type="PDUFA", st="Decided", oc="Approved", _d={"resolution": {"state": "no_topline"}})
    if ssd.screener_row(pdufa).get("oc") != "Approved":
        bad.append("a decided PDUFA's outcome was replaced by a readout mark")

    import apply_1225zd_screener_marks as ap
    mk = ap.marks()
    doc = io.open(PAGE, encoding="utf-8").read()
    m = re.search(r"const DATA=(\[.*?\]);\s*\nconst q=", doc, re.S)
    if not m:
        print("FAIL -- /screener's DATA array was not found; nothing could be checked")
        sys.exit(1)
    data = json.loads(m.group(1))
    if os.environ.get("PLANT"):
        for e in data:
            if e.get("type") == "Readout" and e.get("oc"):
                del e["oc"]
                break
    seen = 0
    for e in data:
        if e.get("type") != "Readout":
            continue
        k = json.dumps({x: y for x, y in e.items() if x != "oc"}, sort_keys=True)
        if k in mk:
            seen += 1
            if e.get("oc") != mk[k]:
                bad.append(f"/screener {e.get('t')} {e.get('d')} {e.get('name')!r}: mark {e.get('oc')!r}, want {mk[k]!r}")
        elif e.get("oc"):
            bad.append(f"/screener {e.get('t')} {e.get('d')} {e.get('name')!r}: marked {e.get('oc')!r} with no result on record")
    if bad:
        print(f"FAIL -- {len(bad)} problem(s):")
        for b in bad[:20]:
            print("  " + b)
        sys.exit(1)
    print(f"OK -- {seen} resolved readout(s) on /screener each say what happened; fixtures pass.")


if __name__ == "__main__":
    main()

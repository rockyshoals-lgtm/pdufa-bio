# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, OMW, upkeep red team): a readout whose result is recorded in _d.resolution is marked on
/screener with what happened, in the ticker hubs' words ("Results presented", "Results released", "Window passed, no
topline announced", "Stopped by company", "Results posted to registry"). Before this, /screener listed such a readout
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
    base = {"t": "X", "d": "2026-12-14", "dp": "day", "name": "x", "type": "Readout", "st": "Guided"}
    cases = [({"state": "sponsor_release", "kind": "presentation"}, "Results presented"),
             ({"state": "sponsor_release"}, "Results released"),
             ({"state": "no_topline"}, "Window passed, no topline announced"),
             ({"state": "company_stopped"}, "Stopped by company"),
             (None, None)]
    for res, want in cases:
        r = dict(base, _d={"resolution": res} if res else {})
        got = ssd.screener_row(r).get("oc")
        if got != want:
            bad.append(f"fixture {res}: mark {got!r}, want {want!r}")
    pdufa = dict(base, type="PDUFA", st="Decided", oc="Approved", _d={"resolution": {"state": "no_topline"}})
    if ssd.screener_row(pdufa).get("oc") != "Approved":
        bad.append("a decided PDUFA's outcome was replaced by a readout mark")

    import apply_1225zd_screener_marks as ap
    mk = ap.marks()
    doc = io.open(PAGE, encoding="utf-8").read()
    m = re.search(r"const DATA=(\[.*?\]);\s*\nconst q=", doc, re.S)
    data = json.loads(m.group(1)) if m else []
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

# -*- coding: utf-8 -*-
"""apply_1220_gazyva_fda_day.py -- /fda-decision/RHHBY-2025-10-20 states the FDA's own action day (OMW 2026-12-20).

The page's key facts said "FDA decision date: not found in a public FDA record" and its chart caption "no public FDA
record of the action day", while its own Verified line cites the FDA approval letter for BLA 125486 S-037/S-038
(Gazyva, lupus nephritis), electronically signed 10/17/2025 11:54 AM, and its Drugs@FDA block says "Approved October 17,
2025". The title read "Gazyva, lupus nephritis Approved Oct 20, 2025", a day no record gives (Genentech announced on
Sunday, October 19; October 20 is the first trading day after). _fda_action_archive.json now holds the letter's day,
so rewrite_decision_snippets.py and build_decision_faq.py state October 17; this puts the same day in the key facts and
the chart caption, the canonical form GSK-2025-02-18 uses. Idempotent. Facts only, not investment advice.

    python apply_1220_gazyva_fda_day.py
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "fda-decision", "RHHBY-2025-10-20", "index.html")
SWAPS = [
    ('<span>FDA decision date</span><b>not found in a public FDA record</b>',
     '<span>FDA decision date</span><b>2025-10-17</b>'),
    ("(announced 10/19/25, a Sunday; no public FDA record of the action day)",
     "(announced 10/19/25, a Sunday; FDA action 10/17/25)"),
]


def main():
    doc = io.open(P, encoding="utf-8").read()
    new = doc
    for a, b in SWAPS:
        new = new.replace(a, b)
    if new != doc:
        io.open(P, "w", encoding="utf-8").write(new)
    print(f"gazyva FDA day: {'updated' if new != doc else 'already current'}")


if __name__ == "__main__":
    main()

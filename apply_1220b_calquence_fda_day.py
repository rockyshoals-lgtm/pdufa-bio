# -*- coding: utf-8 -*-
"""apply_1220b_calquence_fda_day.py -- /fda-decision/AZN-2026-02-20 cites Calquence's own FDA record (OMW 2026-12-20).

The page (AstraZeneca, CALQUENCE with venetoclax) said "FDA decision date: not found in a public FDA record", yet its
Verified line and label block cited AbbVie's Venclexta letter (NDA 208573 S-031), the partner drug's application,
which /fda-decision/ABBV-2026-02-20 already carries. Drugs@FDA lists the Calquence approval itself: NDA 216387
SUPPL-6, Efficacy-New Indication, action date 02/19/2026 (and NDA 210259 SUPPL-12 the same day).
_fda_action_archive.json now holds that record, so inject_fda_action_record.py, inject_verified_against.py,
rewrite_decision_snippets.py and build_decision_faq.py state February 19 from Calquence's own application; this puts
the same day in the key facts, the form apply_1220_gazyva_fda_day.py uses. Idempotent. Facts only.

    python apply_1220b_calquence_fda_day.py
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "fda-decision", "AZN-2026-02-20", "index.html")
SWAPS = [
    ('<span>FDA decision date</span><b>not found in a public FDA record</b>',
     '<span>FDA decision date</span><b>2026-02-19</b>'),
]


def main():
    doc = io.open(P, encoding="utf-8").read()
    new = doc
    for a, b in SWAPS:
        new = new.replace(a, b)
    if new != doc:
        io.open(P, "w", encoding="utf-8").write(new)
    print(f"calquence FDA day: {'updated' if new != doc else 'already current'}")


if __name__ == "__main__":
    main()

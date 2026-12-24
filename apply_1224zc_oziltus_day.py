# -*- coding: utf-8 -*-
"""apply_1224zc_oziltus_day.py -- Amneal's Oziltus approval moves to the day the news traded, with its real indication.

OMW 2026-12-24 (Eastern). /fda-decision/AMRX-2025-12-22 gave December 22, 2025 as the FDA's decision date, measured
the share move on the December 22 close, and called the indication "Osteoporosis-related conditions". Each fact below
was read at its source on 2026-12-24 (ET):

  FDA approval letter, BLA 761457: Oziltus (denosumab-mobz) 120 mg/1.7 mL, biosimilar to US-Xgeva, addressed to Amneal
  Pharmaceuticals, LLC; signed 12/19/2025 at 05:06 PM. Indications in the letter: prevention of skeletal-related events
  in patients with multiple myeloma and in patients with bone metastases from solid tumors; adults and skeletally
  mature adolescents with giant cell tumor of bone that is unresectable or where surgical resection is likely to result
  in severe morbidity; hypercalcemia of malignancy refractory to bisphosphonate therapy. The label (Highlights and
  section 1) lists the same three uses, with no limitation of use. (Osteoporosis is Boncresa, the Prolia biosimilar.)
  Amneal release (GlobeNewswire): stamped December 22, 2025 16:01 ET, a Monday, after the 4:00 PM close.

The page moves to AMRX-2025-12-23, the first session after the news. It gives December 19 as the FDA's day, December 22
as the announcement day and December 23 as the first trading day, and measures the decision-day move on the December 23
close against the December 22 close (_chart_pxcache.json; no new price calls).

    python build_decision_page.py --events decision_pages_2026_12_24_amrx_oziltus.json   (first)
    python apply_1224zc_oziltus_day.py
    sh finalize_decision_page.sh

Same machinery as apply_1224zb_rybelsus_day.py. Idempotent. Facts only, not investment advice. RULE 1: times as printed (ET).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224zb_rybelsus_day as R  # noqa: E402

R.OLD, R.NEW, R.DAY, R.EVE = "AMRX-2025-12-22", "AMRX-2025-12-23", "2025-12-23", "2025-12-22"
R.FDA, R.ANN_DAY = "2025-12-19", "2025-12-22"
R.LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761457Orig1s000ltr.pdf"
R.ARCH = {"basis": "OMW 2026-12-24: FDA approval letter read directly (signed 12/19/2025 5:06 PM)",
          "name": "Oziltus (denosumab-mobz)", "record": "BLA 761457", "terms": ["Oziltus", "denosumab-mobz"]}
R.STUDY_FIX = {"indication": "Bone complications of multiple myeloma and of bone metastases from solid tumors, "
                             "giant cell tumor of bone, hypercalcemia of malignancy (Xgeva biosimilar)"}
SRC = "https://www.globenewswire.com/news-release/2025/12/22/3209543/0/en/Amneal-Announces-FDA-Approval-of-Denosumab-Biosimilars-Referencing-Prolia-and-XGEVA.html"
R.B.MOVES = [dict(
    old=R.OLD, new=R.NEW,
    ann="2025-12-22, 4:01 PM ET, after the US close",
    src=SRC,
    why="The FDA approved Oziltus (denosumab-mobz), Amneal's biosimilar to Xgeva, on December 19, 2025 (its letter for "
        "BLA 761457 is signed at 5:06 PM). Amneal announced it at 4:01 PM ET on December 22, 2025, after the US close. "
        "The decision now has its page on December 23, the first day Amneal's shares traded on the news, it gives each "
        "of the three days, its decision-day move is measured on December 23, and its indication is the one in the "
        "FDA's letter.",
    was="A decision page for the Oziltus approval dated December 22, 2025, which gave December 22 as the FDA's decision "
        "date, measured the share move on December 22, before the news came out after the close, and gave its "
        "indication as osteoporosis-related conditions, which is the Prolia biosimilar's.")]

if __name__ == "__main__":
    R.archive("--dry-run" in sys.argv)
    R.B.main()

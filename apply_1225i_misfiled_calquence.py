# -*- coding: utf-8 -*-
"""apply_1225i_misfiled_calquence.py -- a decision page filed under Roche for AstraZeneca's Calquence approval is retired.

OMW 2026-12-25 (read at the source 2026-12-24/25, ET). /fda-decision/RHHBY-2026-02-20 said "CALQUENCE plus venetoclax
Approved Feb 20, 2026" under Roche and cited no source. The FDA's letter for NDA 210259 S-012 and NDA 216387 S-006
("the use of Calquence in combination with venetoclax as a new combination regimen" for adult CLL or SLL) is addressed
to AstraZeneca UK Limited and signed 02/19/2026 4:27:57 PM; the companion letter for Venclexta (NDA 208573 S-031) is
addressed to AbbVie Inc. Neither applicant is Roche. The same FDA action already has its pages under the applicants:
/fda-decision/AZN-2026-02-20 (Calquence, "Approved Feb 19, 2026") and /fda-decision/ABBV-2026-02-20 (Venclexta). The
Roche page is retired with a permanent redirect to the AstraZeneca page, using apply_1222d_retire_duplicates.py's
mechanics (delete, redirect, unlink, mark the verification entry retracted, prune ledgers, /corrections entry). It had
no run-up study row. Idempotent. Facts only, not investment advice.

    python apply_1225i_misfiled_calquence.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1222d_retire_duplicates as M  # noqa: E402

RETIRE = {
    "RHHBY-2026-02-20": (
        "/fda-decision/AZN-2026-02-20",
        "Filed under the wrong company. The FDA approved Calquence (acalabrutinib) with venetoclax for adults with CLL "
        "or SLL on February 19, 2026; its letter for NDA 210259 S-012 and NDA 216387 S-006 is addressed to AstraZeneca, "
        "and the companion Venclexta letter (NDA 208573 S-031) to AbbVie. Roche was not an applicant. The approval's "
        "pages are /fda-decision/AZN-2026-02-20 and /fda-decision/ABBV-2026-02-20.",
        "FDA approval letter, NDA 210259 S-012 and NDA 216387 S-006, February 19, 2026",
        "A Roche decision page dated 2026-02-20 listing CALQUENCE plus venetoclax as approved February 20, 2026, with no "
        "source cited."),
}

if __name__ == "__main__":
    M.RETIRE = RETIRE
    M.TODAY = "2026-12-24"   # RULE 1: the Eastern date this was read
    sys.exit(M.main())

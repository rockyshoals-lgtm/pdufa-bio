# -*- coding: utf-8 -*-
"""apply_1220e_supplement_labels.py -- two FDA action records named the wrong supplement of a shared letter (2026-12-20).

One FDA letter can approve several supplements of the same application. sync_fda_action_dates.py sorted the
candidates as text, so the highest supplement number won and the record named a labeling supplement instead of the
one that is the decision. Read from the FDA letters themselves:

  pdufa_lly_2026-12-11_foundayo_t2d  NDA 220934, letter of 12/11/2026 (220934Orig1s002, s008ltr.pdf):
      "Prior Approval sNDA S-002 provides for ... an indication as an adjunct to diet and exercise to improve glycemic
      control in adults with type 2 diabetes"; S-008 is a labeling revision.   S-008 -> S-002
  pdufa_mrk_2026-09-21               BLA 761363, letter of 09/21/2026 (761363Orig1s012,s016,s017ltr.pdf):
      S-012 "provides for changes in Sections 6, 12, and 14 ... based on the HYPERION study"; S-016 and S-017 are
      safety labeling changes.                                                    S-017 -> S-012

Drugs@FDA lists the same efficacy supplements (SUPPL-2 and SUPPL-12, in _fda_approvals_months.json). The dataset and
the sync state are edited as text (no re-serialising), and the record is replaced in place on the pages that print
it. The research timing CSVs and their page are left to the daily rebuild, which versions them. The sync now names the
efficacy (else lowest-numbered) supplement. Idempotent. Facts only, not investment advice.

    python apply_1220e_supplement_labels.py [--dry-run]
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "pdufa_site_src")
DRY = "--dry-run" in sys.argv
SWAP = [("NDA 220934 S-008", "NDA 220934 S-002"), ("BLA 761363 S-017", "BLA 761363 S-012")]
FILES = {
    os.path.join(S, "api", "v1", "dataset.mjs"): 4,  # record + decision_date_note, two rows
    os.path.join(HERE, "_fda_action_state.json"): 1,
    os.path.join(S, "fda-decision", "LLY-2026-12-11", "index.html"): None,
    os.path.join(S, "fda-decision", "MRK-2026-09-22", "index.html"): None,
    os.path.join(S, "fda-approval-letters", "index.html"): None,
    os.path.join(S, "fda-this-month", "index.html"): None,
    os.path.join(S, "feed", "decisions.xml"): None,
}
total = 0
for path, want in FILES.items():
    s = io.open(path, encoding="utf-8").read()
    n = sum(s.count(old) for old, _ in SWAP)
    if not n:
        print(f"  = {os.path.relpath(path, HERE)}: nothing to change")
        continue
    if want is not None:
        assert n == want, (path, n)
    for old, new in SWAP:
        s = s.replace(old, new)
    if not DRY:
        io.open(path, "w", encoding="utf-8").write(s)
    total += n
    print(f"  + {os.path.relpath(path, HERE)}: {n}")
print(f"{total} record label(s) {'would be ' if DRY else ''}corrected")

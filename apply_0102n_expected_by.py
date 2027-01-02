# -*- coding: utf-8 -*-
"""apply_0102n_expected_by.py -- OMW 2027-01-02: Gazyva pMN and SLE decision notes.

Genentech's releases said only that the FDA "is expected to make a decision on approval by November 2026"
(pMN) and "by December 2026" (SLE). Neither names a goal date or goal month. The two rows' decision notes
called that "the goal"; they now state Genentech's expectation. Idempotent; a plain text swap, so the file
stays ASCII and nothing else in it moves. Adds one /corrections entry.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
s = open(DS, encoding="utf-8").read()
for mon in ("November", "December"):
    old = f"The goal was guided only to {mon} 2026, so no early or late margin is stated."
    new = f"Genentech said only that the FDA was expected to decide by {mon} 2026, with no goal date, so no early or late margin is stated."
    if old in s:
        assert s.count(old) == 1, mon
        s = s.replace(old, new)
open(DS, "w", encoding="utf-8").write(s)

CP = os.path.join(HERE, "_corrections.json")
c = json.load(open(CP, encoding="utf-8"))
page = "/fda-decision/RHHBY-2026-12-04"
if not any(e.get("page") == page and e.get("date") == "2027-01-02" for e in c["entries"]):
    c["entries"].append({
        "date": "2027-01-02",
        "page": page,
        "was": "The Verified line on the Gazyva lupus (SLE) decision page, and on the Gazyva primary membranous nephropathy decision page (/fda-decision/RHHBY-2026-11-13), said \"Goal month December 2026\" and \"Goal month November 2026\".",
        "now": "Both lines say \"Decision expected by December 2026\" and \"Decision expected by November 2026\", with no goal date stated. Genentech's releases said only that the FDA was expected to decide by those months; neither named a goal date or goal month. The approval dates (December 4 and November 13, 2026) are unchanged.",
        "source": "Genentech press releases, April 20, 2026 (SLE): https://www.gene.com/media/press-releases/15107/2026-04-20/fda-accepts-application-for-genentechs-g and July 14, 2026 (pMN): https://www.gene.com/media/press-releases/15121/2026-07-14/fda-grants-priority-review-to-genentechs"
    })
    json.dump(c, open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(CP, "a", encoding="utf-8").write("\n")
print("ok")

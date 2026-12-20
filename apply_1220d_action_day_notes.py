# -*- coding: utf-8 -*-
"""apply_1220d_action_day_notes.py -- three decision pages said the FDA's action day was unknown while showing it.

2026-12-20 (outside audit pasted by David, checked by OMW): readers compare a decision page with news headlines, so
each page should show the FDA's action date and the company's announcement date, both sourced. The PRAX relutrigine
and NVS Khondaya pages already do (key facts, Verified line, "FDA record of the action"). But three pages written
before their FDA record was linked still carry a sentence saying no source names the FDA's action day and that the
page is "dated by the announcement", next to a Verified line that names it:

  BMRN-2026-12-11  FDA action day Dec 11, 2026 (NDA 215211 S-006 letter); announced the same day
  LLY-2026-12-11   FDA action day Dec 11, 2026 (NDA 220934 S-008 letter); announced the same day
  NVS-2026-12-15   FDA action day Dec 14, 2026 (FDA, Novel Drug Approvals for 2026, no. 59); announced Dec 15

The sentence is rewritten to what the page's own sources say: the release gives no goal date (so no early or late
margin) and no action day, and the FDA's record gives the action day. The same text is corrected in the page's
decision_pages_*.json entry so a rebuild keeps it. Idempotent. Facts only, not investment advice.

    python apply_1220d_action_day_notes.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRY = "--dry-run" in sys.argv
FIX = {
    "BMRN-2026-12-11": ("decision_pages_2026_12_15_bmrn.json",
        "BioMarin's release states no PDUFA goal date and does not give the FDA's action day, so this page is dated "
        "by the announcement and no early or late margin is given.",
        "BioMarin's release states no PDUFA goal date, so no early or late margin is given. The release does not give "
        "the FDA's action day; the FDA's own record dates the approval December 11, 2026, the same day as the "
        "announcement (linked below)."),
    "LLY-2026-12-11": ("decision_pages_2026_12_11_lly.json",
        "Lilly's release states no PDUFA goal date for this application and does not give the FDA's action day, so "
        "this page is dated by the announcement and no early or late margin is given.",
        "Lilly's release states no PDUFA goal date for this application, so no early or late margin is given. The "
        "release does not give the FDA's action day; the FDA's own record dates the approval December 11, 2026, the "
        "same day as the announcement (linked below)."),
    "NVS-2026-12-15": ("decision_pages_2026_12_15_nvs.json",
        "Novartis stated no PDUFA goal date, and neither source names the FDA's action day, so this page is dated by "
        "the announcement and no early or late margin is given.",
        "Novartis stated no PDUFA goal date, so no early or late margin is given. Neither release names the FDA's "
        "action day; the FDA's own record dates the approval December 14, 2026, one day before the December 15 "
        "announcement (linked below)."),
}
done = 0
for slug, (jf, old, new) in FIX.items():
    hp = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
    for path in (hp, os.path.join(HERE, jf)):
        s = io.open(path, encoding="utf-8").read()
        if new in s and old not in s:
            print(f"  = {slug}: {os.path.basename(path)} already fixed")
            continue
        assert s.count(old) == 1, (slug, path, s.count(old))
        if path.endswith(".json"):
            json.loads(s.replace(old, new))
        if not DRY:
            io.open(path, "w", encoding="utf-8").write(s.replace(old, new))
        done += 1
        print(f"  + {slug}: {os.path.basename(path)}")
print(f"{done} file(s) {'would be ' if DRY else ''}changed")

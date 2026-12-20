# -*- coding: utf-8 -*-
"""apply_1220f_atos_karisma.py -- Atossa's Karisma 24-month poster (SABCS, Dec 10) now has its results release.

OMW 2026-12-20 (Eastern): a second hand pass over all 119 December conference rows that were past their date
(apply_1215d_congress_readouts.py checked them Dec 15) found one company results release published after that check:
Atossa, "Atossa Therapeutics Presents Final 24-Month KARISMA Durability Results at SABCS 2026" (PR Newswire,
SEATTLE, Dec. 17, 2026), which names poster P3-4-08 (abstract 1676), presented December 10. Read by hand and
re-read. The row's resolution moves from no_topline (Dec 15) to sponsor_release, and its watch ack says so.
The other 118 rows were re-checked and stand as recorded on Dec 15. Idempotent. Facts only.

    python apply_1220f_atos_karisma.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_readout_watch_ack.json")
RID = "readout_atos_2026-12-31-x"
DAY = "2026-12-20"
RES = {"state": "sponsor_release", "date": "2026-12-17",
       "headline": "Atossa Therapeutics Presents Final 24-Month KARISMA Durability Results at SABCS 2026",
       "url": "https://www.prnewswire.com/news-releases/atossa-therapeutics-presents-final-24-month-karisma-durability-results-at-sabcs-2026-302970619.html",
       "checked": DAY, "reviewed": DAY,
       "basis": "company's own results release for this presentation, read by hand and re-read",
       "quote": "At Month 24, the difference remained statistically significant for the 2 mg arm",
       "session": "poster P3-4-08 (abstract 1676), December 10, 2026, SABCS (per the Dec 17 release; no time given)"}
REASON = (f"{DAY}: results given in the company release of 2026-12-17 (poster P3-4-08, abstract 1676); served as "
          f"'Sponsor release 2026-12-17' (read by hand and re-read {DAY}). Was no_topline at the 2026-12-15 check.")
DRY = "--dry-run" in sys.argv
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
r = next(x for x in rows if x["id"] == RID)
d = r.setdefault("_d", {})
changed = d.get("resolution") != RES
d["resolution"] = RES
ack = json.load(io.open(ACK, encoding="utf-8"))
for e in ack["acks"]:
    if e["id"] == RID and e["reason"] != REASON:
        e["reason"] = REASON; changed = True
if changed and not DRY:
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
print(f"{RID}: {'resolved to the Dec 17 release' if changed else 'already resolved'}{' [dry run]' if DRY else ''}")

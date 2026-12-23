# -*- coding: utf-8 -*-
"""apply_1223b_gild_announcement.py -- the anito-cel page's "Verified against" line dated Gilead's release Dec 21.

Live check 2026-12-23 (~06:20 UTC): /fda-decision/GILD-2026-12-21 read "Announcement December 21, 2026 (Gilead
release)". Gilead's release is dated December 22, 2026; December 21 is the FDA's action day (FDA notice). With
_d.announcement set, inject_verified_against.py dates the announcement by dcd (the FDA day). The Lohypto row
(apply_1222b_lohypto_announcement.py) carries the sponsor's release as announcement_2 with its own date and no
announcement field, which the line names under its own date; this row now does the same. Facts only.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
GILEAD = ("https://investors.gilead.com/news/news-details/2026/FDA-Approves-ZENDDMYA-anitocabtagene-autoleucel-or-anito-cel-"
          "a-Single-Infusion-CAR-T-Cell-Therapy-for-Relapsed-or-Refractory-Multiple-Myeloma/default.aspx")
A2 = {"date": "2026-12-22", "who": "Gilead release", "url": GILEAD}
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
r = next(x for x in rows if x["id"] == "pdufa_gild_2026-12-23")
d = r["_d"]
assert r["dcd"] == "2026-12-21" and d.get("fda_action_date") == "2026-12-21", "row changed; re-read first"
assert str(d.get("decision_source", "")).startswith("FDA"), d.get("decision_source")
d.pop("announcement", None)
d.pop("announcement_url", None)
d["announcement_2"] = A2
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print("  pdufa_gild_2026-12-23: Gilead's release moved to announcement_2, dated 2026-12-22")

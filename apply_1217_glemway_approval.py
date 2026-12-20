# -*- coding: utf-8 -*-
"""apply_1217_glemway_approval.py -- posts the FDA approval of Novo Nordisk's Glemway (CagriSema), Dec 17, 2026.

FDA's Novel Drug Approvals for 2026 list, no. 60: Glemway | semaglutide and cagrilintide | 12/17/2026 (FDA action day).
Novo Nordisk release "FDA approves Novo's Glemway(R) (CagriSema) ..." dated 17 December 2026, 22:15:30 UTC
= 5:15 PM ET Dec 17 (RULE 1: UTC-5 in December). Row pdufa_nvo_2026-12-31 tracked the decision as a quarter
(Q4 2026), so no early or late margin is published. auto_fda_outcomes.py routes quarter goals to a person; this is that
person's post, reusing its post_row so the page text is the FDA's table. Facts only; not investment advice.
"""
import html
import io
import json
import os
import sys
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import auto_fda_outcomes as M  # noqa: E402
import build_decision_page as bdp  # noqa: E402

RID = "pdufa_nvo_2026-12-31"
NOVO = "https://www.novonordisk.com/content/nncorp/global/en/news-and-media/news-and-ir-materials/news-details.html?id=922643"
NOVO_LABEL = "Novo Nordisk release, December 17, 2026 (5:15 PM ET)"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
novel = json.load(io.open(M.NOVEL, encoding="utf-8"))
e = next(x for x in novel["rows"] if x["brand"] == "Glemway")
assert e["date"] == "2026-12-17" and e["n"] == 60, e

src = io.open(M.DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
r = next(x for x in rows if x["id"] == RID)
assert r.get("st") == "Under review" and r.get("dp") == "quarter" and r.get("d") == "2026-12-31", r
timing = ("within the fourth quarter of 2026, the period pdufa.bio tracked for this decision from Novo Nordisk's Q3 2026 "
          "report; no exact PDUFA goal date was disclosed, so no early or late margin is published")
M.margin = lambda row, ad: timing          # a quarter goal has no margin; post_row prints this sentence instead
slug, spec = M.post_row(r, e, NOW)
d = r["_d"]
d["decision_note"] = (f"The FDA's Novel Drug Approvals for 2026 list records Glemway (semaglutide and cagrilintide) as "
                      f"approved on December 17, 2026, {timing}. Novo Nordisk announced the approval the same day "
                      f"(5:15 PM ET).")
d["announcement"], d["announcement_url"] = NOVO_LABEL, NOVO
d["auto_posted"] = {"by": "apply_1217_glemway_approval.py (read by hand)", "at": NOW, "from": "FDA Novel Drug Approvals list"}
d["brand"] = "Glemway"
A = M.A
spec["pdufa_note"] = spec["pdufa_note"].replace(
    "This page was posted from the FDA's list; the sponsor's own announcement had not been read when it was published.",
    f'Novo Nordisk announced the approval the same day (<a href="{NOVO}" {A}>{html.escape(NOVO_LABEL)}</a>), under a '
    f'headline calling Glemway (CagriSema) the first dual GLP-1 and amylin peptide combination treatment for weight loss.')
assert "None" not in spec["pdufa_note"] and "had not been read" not in spec["pdufa_note"], spec["pdufa_note"]
io.open(M.DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
bdp.build(spec, {})
io.open(os.path.join(HERE, "decision_pages_2026_12_17_nvo.json"), "w", encoding="utf-8").write(json.dumps([spec], indent=1) + "\n")
conf = json.load(io.open(M.CONFIRMED, encoding="utf-8"))
ds = "cagrisema"   # the combination's own drug page; drug_slug would pick the cagrilintide (monotherapy) page
if ds and not any(x.get("slug") == ds and x.get("date") == e["date"] for x in conf["approvals"]):
    conf["approvals"].append({"slug": ds, "date": e["date"], "brand": "Glemway", "source": d["decision_source_url"],
                              "by": "apply_1217_glemway_approval.py"})
io.open(M.CONFIRMED, "w", encoding="utf-8").write(json.dumps(conf, indent=1, ensure_ascii=False) + "\n")
print(f"  {RID}: Decided / Approved 2026-12-17 -> /fda-decision/{slug} (drug slug {ds})")

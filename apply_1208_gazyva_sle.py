# -*- coding: utf-8 -*-
"""apply_1208_gazyva_sle.py -- Gazyva (obinutuzumab) approved for systemic lupus erythematosus (accuracy sweep, Dec 8 2026).

Row pdufa_rhhby_2026-12-31_sle still read "Upcoming, decision expected by December 2026" four days after the approval.
Read 2026-12-08 from the sponsors' own releases:
  Roche media release, "Basel, 4 December 2026": Roche "announced today that the US Food and Drug Administration (FDA)
    has approved" Gazyva/Gazyvaro "for the treatment of moderate-to-severe systemic lupus erythematosus (SLE) in adult
    patients who are receiving standard therapy". ALLEGORY: SRI-4 at week 52 76.7% vs 53.5% placebo (p<0.001).
  Genentech release (Business Wire, Dec 4, 2026), same indication wording.
Neither release states the FDA's action day, so the row carries the announcement day and decision_date_unsourced until
Drugs@FDA posts the supplement. The goal was guided only to December 2026 (month precision): no early/late margin.
Facts only, not investment advice. Idempotent.
"""
import datetime as dt, io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ROCHE = "https://www.roche.com/media/releases/med-cor-2026-12-04"
GNE = ("https://www.businesswire.com/news/home/20261204794822/en/FDA-Approves-Genentech%E2%80%99s-Gazyva-for-Systemic-"
       "Lupus-Erythematosus-the-Most-Common-Form-of-Lupus/")
DAY = "2026-12-04"
QUOTE = ("Roche (SIX: RO, ROP; OTCQX: RHHBY) announced today that the US Food and Drug Administration (FDA) has approved "
         "Gazyva/Gazyvaro (obinutuzumab) for the treatment of moderate-to-severe systemic lupus erythematosus (SLE) in "
         "adult patients who are receiving standard therapy")
P = os.path.join(SITE, "api", "v1", "dataset.mjs")
s = io.open(P, encoding="utf-8").read(); i, j = s.index("["), s.rindex("]") + 1
rows = json.loads(s[i:j])
for r in rows:
    if r["id"] == "pdufa_rhhby_2026-12-31_sle" and r.get("st") != "Decided":
        r.update({"st": "Decided", "oc": "Approved", "dcd": DAY, "url": "/fda-decision/RHHBY-" + DAY, "ua": NOW})
        r["_d"].update({
            "decision_date_unsourced": True, "trial": "ALLEGORY",
            "indication_short": "systemic lupus erythematosus", "title_indication": "Systemic Lupus Erythematosus",
            "decision_source": "Roche media release, December 4, 2026", "decision_source_url": ROCHE,
            "announcement": "Roche and Genentech releases, December 4, 2026", "announcement_url": ROCHE,
            "decision_quote": QUOTE,
            "decision_note": ("Roche's and Genentech's releases are dated December 4, 2026 and do not state the FDA's "
                              "action day; the day will be taken from Drugs@FDA when the supplement posts. The goal was "
                              "guided only to December 2026, so no early or late margin is stated."),
            "seo_desc": ("Gazyva (obinutuzumab) was approved by the FDA for moderate-to-severe systemic lupus "
                         "erythematosus in adults receiving standard therapy, per Roche's release of December 4, 2026.")})
io.open(P, "w", encoding="utf-8").write(s[:i] + json.dumps(rows, indent=1, ensure_ascii=False) + s[j:])

import build_decision_page as bdp  # noqa: E402
PX = os.path.join(HERE, "_chart_pxcache.json"); px = json.load(open(PX))
# RHHBY closes, FMP historical-price-eod-light, read 2026-12-08 (Eastern trading days); cached days are kept.
for d, c in {"2026-11-25": 60.8, "2026-11-27": 60.64, "2026-11-30": 60.43, "2026-12-01": 59.08, "2026-12-02": 60.47,
             "2026-12-03": 60.1, "2026-12-04": 59.75}.items():
    px.setdefault("RHHBY", {}).setdefault(d, c)
json.dump(px, open(PX, "w"))
bdp.build({"ticker": "RHHBY", "date": DAY, "outcome": "Approved", "drug": "Gazyva (obinutuzumab)",
           "indication": "Moderate-to-severe systemic lupus erythematosus (SLE) in adults receiving standard therapy",
           "company": "Roche Holding AG (Genentech)", "cap": "Large",
           "headline": ("The FDA approved Gazyva (obinutuzumab) for moderate-to-severe systemic lupus erythematosus in "
                        "adults receiving standard therapy, per Roche's and Genentech's releases of December 4, 2026."),
           "pdufa_note": ("Genentech guided the decision to December 2026 (sBLA acceptance announced April 20, 2026), so no early or "
                          "late margin is stated. Per Roche: in the Phase III ALLEGORY study, 76.7% on Gazyva plus "
                          "standard therapy reached an SRI-4 response at week 52 versus 53.5% on placebo (p<0.001)."),
           "source": ROCHE, "source_label": "Roche media release, December 4, 2026"}, px)

c = json.load(io.open("_corrections.json", encoding="utf-8"))
E = {"date": "2026-12-08", "page": "/pdufa/RHHBY-gazyva",
     "was": "The Gazyva systemic lupus erythematosus row still showed the FDA decision as upcoming (expected by December 2026) after the approval, from December 4 to December 8, 2026.",
     "now": "The row is marked Approved, dated to the December 4, 2026 announcement, with its own decision page.",
     "source": "Roche media release, December 4, 2026 (" + ROCHE + "); Genentech release, Business Wire, December 4, 2026"}
if not any(e.get("page") == E["page"] and e.get("date") == E["date"] for e in c["entries"]):
    c["entries"].append(E)
io.open("_corrections.json", "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
print("Gazyva SLE published")

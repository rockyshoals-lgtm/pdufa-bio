# -*- coding: utf-8 -*-
"""apply_1211_new_pdufas.py -- 17 announced PDUFA goal dates that were on no surface of the site (2026-12-11).

OMW accuracy sweep, 2026-12-11: a sweep of sponsor releases and SEC exhibits Nov 3 - Dec 11, 2026 for newly
announced PDUFA goal dates, then a census of every pending 2027 goal date (aggregator calendars used only as lead
lists), diffed against api/v1/dataset.mjs. Left out: ETON KHINDIVI (May 28, 2027) because Eton calls the filing a
"Prior Approval Supplement" and the publish gate needs the sponsor's own words naming the application type; argenx
pediatric gMG because only a slide ties the day (Feb 18, 2027) to that filing. Every row quotes the sponsor's own release (newswire,
IR page or SEC exhibit), which states a DAY, and every row was re-opened by an independent red-team pass
(quote, date, application type, indication, ticker). No market data is read here: a row takes the cap tier the site
already holds for its ticker, or none. The dataset is edited in place (new rows inserted as text before the closing
bracket), never re-serialised, so the diff holds only the new rows. Idempotent. Facts only, not investment advice.

    python apply_1211_new_pdufas.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
DATAJS = os.path.join(SITE, "api", "data.js")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DRY = "--dry-run" in sys.argv
NOTE = ("Found 2026-12-11 by an OMW sweep of sponsor releases (Nov 3 - Dec 11, 2026) and re-opened by an "
        "independent red-team pass; the date is the sponsor's own statement.")
FILES = [os.path.join(HERE, "odin_cowork_dropbox", n) for n in ("2026-12-11_new_pdufas.json", "2026-12-11_pdufa_census.json")]
SKIP = {"ETON", "ARGX"}

# (id suffix, ticker, company if new, name, ta, slug, review) keyed by ticker in the red-teamed file
META = {
    "GOSS": ("goss_2027-09-17", "Gossamer Bio, Inc.", "Seralutinib - pulmonary arterial hypertension (NDA)",
             "Cardiovascular", "GOSS-seralutinib"),
    "XENE": ("xene_2027-09-17", "Xenon Pharmaceuticals Inc.", "Azetukalner - focal seizures (NDA)",
             "Neurology", "XENE-azetukalner"),
    "IDYA": ("idya_2027-05-30", "IDEAYA Biosciences, Inc.",
             "Darovasertib + crizotinib - metastatic uveal melanoma (NDA, priority review)", "Oncology",
             "IDYA-darovasertib"),
    "DBVT": ("dbvt_2027-09-29", "DBV Technologies S.A.", "VIASKIN Peanut Patch - peanut allergy, ages 4 to 7 (BLA)",
             "Immunology", "DBVT-viaskin-peanut"),
    "CELC": ("celc_2027-06-25", None, "REVTORPYK (gedatolisib) - HR+/HER2- PIK3CA-mutant advanced breast cancer (sNDA)",
             "Oncology", "CELC-revtorpyk-pik3ca"),
    "GILD": ("gild_2027-03-25", None,
             "Biktarvy - HIV-1 in infants and children from 4 weeks (sNDA + tablet-for-oral-suspension NDA, priority review)",
             "Infectious Disease", "GILD-biktarvy-pediatric"),
    "ETON": ("eton_2027-05-28", None, "KHINDIVI (hydrocortisone) oral solution - children under five (supplement)",
             "Endocrinology / Metabolic", "ETON-khindivi"),
    "AQST": ("aqst_2027-03-23", None, "LIBERVANT (diazepam) buccal film - final approval, ages 12 and older",
             "Neurology", "AQST-libervant"),
    "TGTX": ("tgtx_2027-07-10", "TG Therapeutics, Inc.",
             "BRIUMVI (ublituximab-xiiy) - single-dose initiation, relapsing MS (sBLA)", "Neurology",
             "TGTX-briumvi-single-dose"),
    "MRK": ("mrk_2027-07-18", None,
            "KEYTRUDA and KEYTRUDA QLEX monotherapy - dMMR advanced or recurrent endometrial cancer (two sBLAs)",
            "Oncology", "MRK-keytruda-dmmr-endometrial"),
    "GSK": ("gsk_2027-07-23", None, "Jideytro (zidesamtinib) - ROS1-positive NSCLC, all adults (sNDA)", "Oncology",
            "GSK-jideytro"),
    "OTSKY": ("otsky_2027-04-06", None,
              "VOYXACT (sibeprenlimab-szsi) - IgA nephropathy, traditional approval (sBLA, priority review)",
              "Nephrology", "OTSKY-voyxact"),
    "ATRA": ("atra_2027-03-31", None, "Tabelecleucel (tab-cel) - EBV+ post-transplant lymphoproliferative disease (BLA resubmission)",
             "Hematology", "ATRA-tabelecleucel"),
    "SRPT": ("srpt_2027-02-28", "Sarepta Therapeutics, Inc.",
             "AMONDYS 45 and VYONDYS 53 - Duchenne muscular dystrophy, traditional approval (sNDAs)", "Rare Disease",
             "SRPT-amondys-vyondys-traditional"),
    "UTHR": ("uthr_2027-06-24", "United Therapeutics Corporation", "Ralinepag - pulmonary arterial hypertension (NDA)",
             "Cardiovascular", "UTHR-ralinepag"),
    "ORGO": ("orgo_2027-04-24", "Organogenesis Holdings Inc.", "ReNu - knee osteoarthritis pain (BLA)", "Other",
             "ORGO-renu"),
    "SGIOY": ("sgioy_2027-02-23", "Shionogi & Co., Ltd.",
              "Fetroja (cefiderocol) - pediatric HABP/VABP and complicated UTI (sNDA)", "Infectious Disease",
              "SGIOY-fetroja-pediatric"),
    "NICXF": ("nicxf_2027-04-30", "Nicox S.A.", "NCX 470 (bimatoprost grenod) - open-angle glaucoma or ocular hypertension (NDA)",
              "Ophthalmology", "NICXF-ncx-470"),
}

FILED = {
    "GOSS": "Pulmonary arterial hypertension (PAH)",
    "XENE": "Focal seizures",
    "IDYA": "Metastatic uveal melanoma, with crizotinib",
    "DBVT": "Peanut allergy in children aged 4 through 7 years",
    "CELC": "HR+/HER2- advanced breast cancer with a PIK3CA mutation, after endocrine therapy",
    "GILD": "HIV-1 in infants and children as young as 4 weeks of age who weigh at least 3 kg",
    "ETON": "Children under five",
    "AQST": "Final approval for patients twelve years of age and older",
    "TGTX": "Relapsing forms of multiple sclerosis (RMS), single-dose initiation",
    "MRK": "Mismatch repair deficient (dMMR) advanced or recurrent endometrial cancer, monotherapy",
    "GSK": "Locally advanced or metastatic ROS1-positive non-small cell lung cancer (NSCLC), all adults",
    "OTSKY": "Primary immunoglobulin A nephropathy (IgAN) at risk for disease progression, traditional approval",
    "ATRA": "Epstein-Barr virus positive post-transplant lymphoproliferative disease (EBV+ PTLD), ages 2 and older",
    "SRPT": "Duchenne muscular dystrophy: conversion of accelerated approvals to traditional approvals",
    "UTHR": "Pulmonary arterial hypertension (PAH)",
    "ORGO": "Pain in symptomatic knee osteoarthritis (OA)",
    "SGIOY": "Pediatric hospital-acquired and ventilator-associated bacterial pneumonia (HABP/VABP) and cUTI",
    "NICXF": "Lowering intraocular pressure in open-angle glaucoma or ocular hypertension",
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


recs = [x for fn in FILES for x in json.load(io.open(fn, encoding="utf-8"))]
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
today = dt.date.today()
new = []
for rec in recs:
    if rec.get("rt_verdict") not in ("CONFIRMED", "FIX") or rec["ticker"] in SKIP:
        continue
    tk = rec["ticker"]
    sfx, co, name, ta, slug = META[tk]
    filed = FILED[tk]
    assert len(filed) <= 120, tk
    rid = "pdufa_" + sfx
    assert rec["goal_date"] == sfx.split("_")[1], (tk, rec["goal_date"])
    if rid in ids:
        print(f"  = {rid}: already present")
        continue
    assert slug not in slugs and f"/pdufa/{slug}" not in slugs, slug
    known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
    company = (known or {}).get("company") or co or rec["company"]
    row = {"id": rid, "t": tk, "company": company, "d": rec["goal_date"], "dp": "day", "name": name, "type": "PDUFA",
           "ta": ta, "cap": (known or {}).get("cap") or "", "st": "Upcoming", "ua": NOW, "url": f"/pdufa/{slug}",
           "_d": {"indication": rec["indication"], "event_slug": slug, "source": rec["source_label"],
                  "source_url": rec["source_url"], "source_quote": rec["goal_quote"], "source_note": NOTE,
                  "app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
                  "filed_indication": filed, "indication_quote": rec["indication_quote"],
                  "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat()}}
    new.append(row)
    ref = next((c for c in slate["catalysts"] if c.get("ticker") == tk), {})
    slate["catalysts"].append({"ticker": tk, "name": ref.get("name") or company, "date": row["d"],
                               "t_minus": (dt.date.fromisoformat(row["d"]) - today).days, "drug": name,
                               "indication": rec["indication"], "price": ref.get("price"), "mcap": ref.get("mcap"),
                               "cap": row["cap"], "adv": ref.get("adv"), "cash_months": ref.get("cash_months")})
    print(f"  + {rid}: {tk} {row['d']} {row['cap'] or '-'}  {name}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
    slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
    io.open(DATAJS, "w", encoding="utf-8").write(s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":"))
                                                  + s_[k + end:])
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added (dataset + slate)")

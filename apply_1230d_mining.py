# -*- coding: utf-8 -*-
"""apply_1230d_mining.py -- OMW Dec 30, 2026 (round d): what sponsors posted Dec 14-30, 2026 that no page had
(idempotent).

OMW mining, 2026-12-30 (UTC about 19:10-20:00; the machine clock is Pacific, the dates below are as each source prints
them). SEC full-text search ("PDUFA", "target action date", "topline", "approved" + "FDA", 8-K and 6-K, Dec 28-31),
sponsor releases and newswires were read and diffed against api/v1/dataset.mjs and the r1230 notes. Every quote below
was copied from the source named. Facts only; not investment advice.

1. NEW PDUFA ROW (day): BFRI, Biofrontera Inc., Ameluz (aminolevulinic acid hydrochloride) photodynamic therapy,
   mild-to-moderate actinic keratoses on the extremities, neck and trunk (sNDA).
   pdufa_bfri_2027-08-05, goal August 5, 2027. Biofrontera 8-K EX-99.1, dateline "WOBURN, Mass., December 30, 2026"
   (accession 0001493152-26-058715, filed 2026-12-30; the release is about a private placement):
     "The Company\u2019s supplemental New Drug Application (sNDA) for mild-to-moderate actinic keratoses (AK) on the
      extremities, neck and trunk has a PDUFA target action date of August 5, 2027."
   Same release, Hermann Luebbert, Chief Executive Officer and Chairman: "we have an August FDA target date for
   expanding the use of Ameluz\u00ae in actinic keratoses beyond the face and scalp." Opening: "Biofrontera Inc.
   (NASDAQ: BFRI)". Day row, so it also goes on the homepage slate (api/data.js), as apply_1228d_mining.py. The only
   earlier BFRI row is the decided sBCC goal (pdufa_bfri_2026-09-28).

2. NEW READOUT ROWS (company guidance):
   RLAY  readout_rlay_2027-12-31-reinspire  zovegalisib, ReInspire, PIK3CA-driven vascular anomalies (PROS and
         lymphatic malformations), topline data. Relay 8-K EX-99.1, dateline "Cambridge, Mass." December 14,
         2026 (accession 0001193125-26-495912), under "Anticipated Path to Accelerated Approval for PROS and LMs":
           "Relay Therapeutics anticipates topline data by the end of 2027 to support a potential accelerated approval
            filing."
         The release calls it the "ongoing Phase 2 ReInspire trial". by the end of 2027 -> year precision. The Dec 14
         ASH presentation is readout_rlay_2026-12-14 (Reported); readout_rlay_2027-12-31 is ReDiscover (breast cancer).
   AVXL  readout_avxl_2027-03-31  blarcamesine, drug-drug interaction (DDI) and ADME studies, topline results.
         Anavex 8-K EX-99.1, dateline "NEW YORK, December 29, 2026" (FY2026 results; accession 0001731122-26-001574),
         first bullet under "Early Alzheimer's Disease Program": "Full safety, pharmacokinetic and metabolite data
         analyses are ongoing. Topline results are expected in the first calendar quarter of 2027." The release says
         the studies "were conducted based on feedback from the U.S. Food and Drug Administration (FDA)" and that the
         results "will be a key factor in determining next steps for its blarcamesine programs." Clinical pharmacology
         studies, not efficacy; added because the site already tracks guided Phase 1 pharmacokinetic and healthy
         volunteer readouts (e.g. readout_rapp_2027-09-30, readout_dnth_2027-03-31). Q1 -> quarter precision keyed to
         March 31, as readout_dnth_2027-03-31. No AVXL row before this one.

Builder fix in the same commit: build_pdufa_ticker_index.py carried the bare /pdufa/BFRI page's ClinicalTrials.gov
record (NCT02144077, the decided sBCC application's trial) onto the new event page because both name Ameluz. A decided
twin's record is no longer carried; nothing published changed.

Checked, no row: Evolus (EOLS) Evolysse Sculpt: no FDA record (openFDA PMA data ends Dec 11, 2026) and no Evolus
release found; lead only. Sol-Gel (SLGL) 6-K Dec 30: SGT-610 NDA submission planned Q2 2027 (not a decision or
readout). Rafael (RFL) 8-K Dec 30: repeats the June 28, 2027 goal (already pdufa_rfl_2027-06-28). Cogent (COGT) Dec 30
8-K: already applied (apply_1230c_cogt_extension.py).

    python apply_1230d_mining.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DATAJS = os.path.join(HERE, "pdufa_site_src", "api", "data.js")
DRY = "--dry-run" in sys.argv
TODAY = eastern_today()
DAY = TODAY.isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ---------------------------------------------------------------- 1. BFRI PDUFA row
BFRI_URL = "https://www.sec.gov/Archives/edgar/data/1858685/000149315226058715/ex99-1.htm"
BFRI_Q = ("The Company\u2019s supplemental New Drug Application (sNDA) for mild-to-moderate actinic keratoses (AK) on the "
          "extremities, neck and trunk has a PDUFA target action date of August 5, 2027.")
BFRI = {
    "id": "pdufa_bfri_2027-08-05", "t": "BFRI", "company": "Biofrontera Inc.", "d": "2027-08-05", "dp": "day",
    "name": ("Ameluz (aminolevulinic acid hydrochloride) PDT - actinic keratoses on the extremities, neck and trunk "
             "(sNDA)"),
    "type": "PDUFA", "ta": "Dermatology", "cap": "", "st": "Upcoming", "ua": NOW,
    "url": "/pdufa/BFRI-ameluz-ak-extremities",
    "_d": {"indication": "Mild-to-moderate actinic keratoses (AK) on the extremities, neck and trunk",
           "event_slug": "BFRI-ameluz-ak-extremities",
           "source": "Biofrontera 8-K exhibit 99.1, December 30, 2026 (WOBURN, Mass.)",
           "source_url": BFRI_URL,
           "source_quote": BFRI_Q,
           "source_note": ("Found 2026-12-30 by an OMW sweep of SEC filings; the date is the sponsor's own statement, "
                           "in a release about a private placement. The same release quotes Hermann Luebbert, Chief "
                           "Executive Officer and Chairman: \u201cwe have an August FDA target date for expanding the use "
                           "of Ameluz\u00ae in actinic keratoses beyond the face and scalp.\u201d"),
           "app_type": "sNDA",
           "app_type_quote": "supplemental New Drug Application (sNDA) for mild-to-moderate actinic keratoses (AK)",
           "filed_indication": "Mild-to-moderate actinic keratoses on the extremities, neck and trunk",
           "indication_quote": "mild-to-moderate actinic keratoses (AK) on the extremities, neck and trunk",
           "listing": "Nasdaq: BFRI (Biofrontera 8-K exhibit 99.1, December 30, 2026: \u201cBiofrontera Inc. (NASDAQ: BFRI)\u201d)",
           "verified_at": DAY,
           "date_history": [{"date": "2027-08-05",
                             "note": f"created {DAY} from the sponsor's own statement (8-K exhibit 99.1 2026-12-30)"}]}}

# ---------------------------------------------------------------- 2. readout rows
RLAY_URL = "https://www.sec.gov/Archives/edgar/data/1812364/000119312526495912/rlay-ex99_1.htm"
AVXL_URL = "https://www.sec.gov/Archives/edgar/data/1314052/000173112226001574/e8146_ex99-1.htm"
RLAY_Q = ("Relay Therapeutics anticipates topline data by the end of 2027 to support a potential accelerated approval "
          "filing.")
AVXL_Q = "Topline results are expected in the first calendar quarter of 2027."
SEC = "company guidance (SEC filing)"

# (rid, ticker, company, name, ta, program, trial, indication, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
#  extra _d)
G = [
 ("readout_rlay_2027-12-31-reinspire", "RLAY", None,
  "zovegalisib Phase 2 ReInspire (PIK3CA-driven vascular anomalies): topline data",
  "Rare Disease", "zovegalisib (mutant-selective PI3K\u03b1 inhibitor)", "ReInspire (Phase 2)",
  "PIK3CA-driven vascular anomalies, PIK3CA-related overgrowth spectrum (PROS) and lymphatic malformations (LMs)",
  "2027-12-31", "year", "year", "2027", "by the end of 2027", "8-K exhibit 99.1", "2026-12-14", RLAY_Q, RLAY_URL,
  "topline data (to support a potential accelerated approval filing)",
  "The release calls ReInspire the \u201congoing Phase 2 ReInspire trial\u201d and its highlights read \u201cCompany "
  "anticipates topline registrational data by end 2027\u201d. The December 14, 2026 ASH presentation is "
  "readout_rlay_2026-12-14; readout_rlay_2027-12-31 is the ReDiscover breast cancer update.",
  {}),
 ("readout_avxl_2027-03-31", "AVXL", "Anavex Life Sciences Corp.",
  "blarcamesine drug-drug interaction (DDI) and ADME studies: topline results",
  "CNS", "blarcamesine", "Drug-drug interaction (DDI) and ADME clinical pharmacology studies",
  "Early Alzheimer's disease program (studies run on FDA feedback; results to inform dosing across blarcamesine programs)",
  "2027-03-31", "quarter", "quarter", "2027-Q1", "first calendar quarter of 2027", "8-K exhibit 99.1", "2026-12-29",
  AVXL_Q, AVXL_URL,
  "topline results (safety, pharmacokinetic and metabolite data)",
  "The sentence before it reads \u201cFull safety, pharmacokinetic and metabolite data analyses are ongoing.\u201d The "
  "release says the studies \u201cwere conducted based on feedback from the U.S. Food and Drug Administration (FDA)\u201d "
  "and the results \u201cwill be a key factor in determining next steps for its blarcamesine programs.\u201d These are "
  "clinical pharmacology studies, not efficacy studies.",
  {"listing": ("Nasdaq: AVXL (Anavex 8-K exhibit 99.1, December 29, 2026: \u201cAnavex Life Sciences Corp. (Nasdaq: "
               "AVXL)\u201d)")}),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
    n = 0
    if BFRI["id"] not in ids:
        assert BFRI["_d"]["event_slug"] not in slugs and BFRI["url"] not in slugs
        assert "August 5, 2027" in BFRI["_d"]["source_quote"] and len(BFRI["_d"]["filed_indication"]) <= 120
        assert not any(r.get("t") == "BFRI" and r.get("d") == BFRI["d"] for r in rows)
        known = next((r for r in rows if r.get("t") == "BFRI" and r.get("cap")), None)
        BFRI["cap"] = (known or {}).get("cap") or ""
        rows.append(BFRI)
        ids.add(BFRI["id"])
        n += 1
        print(f"  + {BFRI['id']}: BFRI 2027-08-05 (day)")
    for (rid, tk, company, name, ta, program, trial, ind, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
         extra) in G:
        if rid in ids:
            continue
        assert rid.split("_", 2)[2].startswith(d) and label in quote, rid
        known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
        company = company or (known or {}).get("company")
        assert company, tk
        row = {"id": rid, "t": tk, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
               "cap": (known or {}).get("cap") or "", "st": "Guided", "url": url, "ua": NOW,
               "_d": {"nct_id": None, "indication": ind, "market_cap_usd": None, "program": program, "trial": trial,
                      "guided_precision": gp, "guided_window": gw, "guided_label": label, "guided_form": form,
                      "guided_filed": filed, "guidance_text": quote, "source_url": url, "source": SEC,
                      "readout_described": desc, "date_quote": quote,
                      "red_team": (f"{DAY}: found by an OMW sweep of SEC filings (8-K and 6-K, Dec 14-30, 2026); quote, "
                                   f"program, timing and date copied from the company's own filing. {rt}"),
                      "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement "
                                                           f"({form} {filed})"}],
                      "ta_basis": f"indication named in company source: {ind}"}}
        row["_d"].update(extra)
        rows.append(row)
        ids.add(rid)
        n += 1
        print(f"  + {rid}: {tk} {d} ({dp}, {gp} {gw}) {label}")
    if n and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)

    # homepage slate, day rows only (apply_1228d_mining.py)
    s_ = io.open(DATAJS, encoding="utf-8").read()
    k = s_.find("const SLATE=") + len("const SLATE=")
    slate, end = json.JSONDecoder().raw_decode(s_[k:])
    if not any(c.get("ticker") == "BFRI" and c.get("date") == BFRI["d"] for c in slate["catalysts"]):
        slate["catalysts"].append({"ticker": "BFRI", "name": BFRI["company"], "date": BFRI["d"],
                                   "t_minus": (dt.date.fromisoformat(BFRI["d"]) - TODAY).days, "drug": BFRI["name"],
                                   "indication": BFRI["_d"]["indication"], "price": None, "mcap": None, "cap": "",
                                   "adv": None, "cash_months": None})
        print("  + slate: BFRI 2027-08-05")
        if not DRY:
            slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
            io.open(DATAJS, "w", encoding="utf-8", newline="\n").write(
                s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":")) + s_[k + end:])
    print(f"{n} row(s) {'would be ' if DRY else ''}added")
    return 0


if __name__ == "__main__":
    sys.exit(main())

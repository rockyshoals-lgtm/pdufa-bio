# -*- coding: utf-8 -*-
"""apply_1230a_mining.py -- OMW Dec 30, 2026: company-guided 2027 readouts posted Dec 20-29, 2026 that no page had
(idempotent).

OMW mining, 2026-12-30 (UTC about 08:00-10:00; the machine clock is Pacific, the dates below are as each source prints
them). SEC full-text search (8-K, 6-K, 10-K, S-1, S-3, 424B, Dec 18-30), the Federal Register (FDA advisory committee
notices since Nov 20), FDA and sponsor news pages and newswires were read and diffed against api/v1/dataset.mjs and the
r1228 mining notes. Every quote below was copied from the source named. Facts only; not investment advice.

New readout rows (company guidance):

RMTX  readout_rmtx_2027-12-31-aria  REM-422, Phase 2 portion of the ARIA study, recurrent, metastatic or locally advanced
      unresectable adenoid cystic carcinoma (ACC): ORR and DoR data. Remix Therapeutics, Inc. (formerly Passage Bio,
      Inc.) prospectus under Rule 424(b)(3), Registration No. 333-300645, dated December 28, 2026 (filed 2026-12-28,
      accession 0001193125-26-510906):
        "ORR and DoR data are expected approximately in mid-2027."
      (The filing prints the hyphen in "mid-2027" as a non-breaking hyphen; it is written here as a plain hyphen.)
      Same prospectus: "Our Common Stock is traded on The Nasdaq Capital Market under the symbol \u201cRMTX.\u201d";
      REM-422 is "an investigational, orally available mRNA degrader of the MYB oncogenic transcription factor";
      "The Phase 2 study will enroll 40-50 patients with recurrent, metastatic, or locally advanced unresectable ACC";
      the company is "seeking to use the Phase 2 portion of the ARIA study of REM-422 in ACC as a single arm study for
      registrational purposes." mid-2027 -> year precision keyed to Dec 31, as the site's other "mid-2027" rows
      (apply_1228d_mining.py). No dataset row for RMTX before this one.

BIOA  readout_bioa_2027-12-31-quell-cv-additional  BGE-102, Phase 2 QUELL-CV, additional results (inflammatory,
      cardiometabolic and imaging biomarkers). BioAge Labs 8-K EX-99.1, dateline "EMERYVILLE, Calif." December 22,
      2026 (accession 0001193125-26-506168), the QUELL-CV topline release:
        "BioAge plans to report additional QUELL-CV results in 2027, including additional inflammatory, cardiometabolic,
        and imaging biomarkers."
      in 2027 -> year precision. The QUELL-CV topline itself is already resolved on readout_bioa_2026-12-31 (resolution
      2026-12-22); QUELL-DME (2H 2027) is readout_bioa_2027-12-31. This row is the further QUELL-CV results only.

Checked, no new row (see r1230/mining_1230a.md in the notes folder): every PDUFA, AdComm, approval and CRL found for
Dec 20-29 is already on a page (RFL, CLNN, VERA, CMPS, MRK/MRNA, KYTX goal dates; BHVN Feb 8, 2027 AdComm; anito-cel,
KLADGLO, Camurus and Hansa decisions; Dr. Reddy's DRL_AB CRL). Cogent (COGT) Dec 30: no new SEC filing or release.

    python apply_1230a_mining.py [--dry-run]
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
DRY = "--dry-run" in sys.argv
TODAY = eastern_today()
DAY = TODAY.isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

RMTX_URL = "https://www.sec.gov/Archives/edgar/data/1787297/000119312526510906/remix_424b3.htm"
BIOA_URL = "https://www.sec.gov/Archives/edgar/data/1709941/000119312526506168/bioa-ex99_1.htm"
RMTX_Q = "ORR and DoR data are expected approximately in mid-2027."
BIOA_Q = ("BioAge plans to report additional QUELL-CV results in 2027, including additional inflammatory, "
          "cardiometabolic, and imaging biomarkers.")
SEC = "company guidance (SEC filing)"

# (rid, ticker, company, name, ta, program, trial, indication, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
#  extra _d)
G = [
 ("readout_rmtx_2027-12-31-aria", "RMTX", "Remix Therapeutics, Inc.",
  "REM-422 Phase 2 ARIA (adenoid cystic carcinoma): ORR and DoR data",
  "Oncology", "REM-422 (oral MYB mRNA degrader)", "ARIA, Phase 2 portion (single arm, 40-50 patients)",
  "Recurrent, metastatic, or locally advanced unresectable adenoid cystic carcinoma (ACC)",
  "2027-12-31", "year", "year", "2027", "mid-2027", "424B3 prospectus", "2026-12-28", RMTX_Q, RMTX_URL,
  "ORR and DoR data",
  "The prospectus calls REM-422 \u201can investigational, orally available mRNA degrader of the MYB oncogenic "
  "transcription factor\u201d and says the company is seeking to use the Phase 2 portion of ARIA \u201cas a single arm "
  "study for registrational purposes.\u201d The filing prints \u201cmid-2027\u201d with a non-breaking hyphen. Remix "
  "Therapeutics, Inc. is the former Passage Bio, Inc.",
  {"listing": ("Nasdaq Capital Market: RMTX (Remix Therapeutics 424B3 prospectus, December 28, 2026: \u201cOur Common "
               "Stock is traded on The Nasdaq Capital Market under the symbol RMTX\u201d); formerly Passage Bio, Inc.")}),
 ("readout_bioa_2027-12-31-quell-cv-additional", "BIOA", None,
  "BGE-102 (oral NLRP3 inhibitor) Phase 2 QUELL-CV additional results (inflammatory, cardiometabolic, imaging biomarkers)",
  "Metabolic", "BGE-102 (oral NLRP3 inhibitor)", "Phase 2 QUELL-CV",
  "Obesity with elevated inflammation (cardiovascular risk)",
  "2027-12-31", "year", "year", "2027", "in 2027", "8-K exhibit 99.1", "2026-12-22", BIOA_Q, BIOA_URL,
  "additional results (inflammatory, cardiometabolic and imaging biomarkers)",
  "The same release reports the QUELL-CV topline (resolved on readout_bioa_2026-12-31) and guides QUELL-DME topline "
  "to the second half of 2027 (readout_bioa_2027-12-31).",
  {}),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    n = 0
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
                      "red_team": (f"{DAY}: found by an OMW sweep of SEC filings (8-K, 6-K, 10-K and prospectuses, "
                                   f"Dec 18-30, 2026); quote, program, timing and date copied from the company's own "
                                   f"filing. {rt}"),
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
    print(f"{n} row(s) {'would be ' if DRY else ''}added")
    return 0


if __name__ == "__main__":
    sys.exit(main())

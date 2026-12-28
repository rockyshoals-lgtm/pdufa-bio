# -*- coding: utf-8 -*-
"""apply_1228d_mining.py -- OMW Dec 28, 2026: what sponsors posted Dec 20-28, 2026 that no page had (idempotent).

OMW mining, 2026-12-28 (UTC about 16:00; the machine clock is Pacific, the dates below are as each source prints them).
SEC full-text search (8-K, 6-K, Dec 20-28), FDA's Novel Drug Approvals 2026 page and CBER What's New, sponsor releases
and newswires were read and diffed against api/v1/dataset.mjs and the r1227b mining notes. Every quote below was copied
from the source named. Facts only; not investment advice.

1. NEW PDUFA ROW (day): RFL, Rafael Holdings, remibetadex (formerly Trappsol Cyclo), Niemann-Pick disease type C.
   pdufa_rfl_2027-06-28, goal June 28, 2027, Priority Review. Rafael Holdings release, GlobeNewswire, printed
   "December 28, 2026 07:00 ET", dateline "NEWARK, N.J., Dec. 28, 2026 (GLOBE NEWSWIRE)"; also 8-K EX-99.1 filed
   2026-12-28 (accession 0001213900-26-132785).
     Date: "FDA assigned a Prescription Drug User Fee Act (PDUFA) goal date of June 28, 2027."
     App type: "accepted for filing the New Drug Application (NDA) for remibetadex"
     Indication: "seeking approval for the treatment of the neurovisceral manifestations of Niemann-Pick Disease Type C
       (NPC)" ... "in adult and pediatric patients from birth."
     Review: "has granted the NDA a Priority Review."
   The applicant is Rafael's subsidiary Cyclo Therapeutics, LLC. Day row, so it also goes on the homepage slate
   (api/data.js), as in apply_1226b_new_pdufas.py. The r1227b notes had RFL on the watch list (NDA submitted, no date).

2. NEW READOUT ROWS (company guidance):
   SLS   readout_sls_2027-12-31-regal-analyses  galinpepimut-S, Phase 3 REGAL, additional analyses of secondary and
         prespecified endpoints, to be presented at a medical meeting. SELLAS 8-K (Item 7.01) EX-99.1, year-end letter to
         shareholders dated December 28, 2026: "We are conducting additional analyses of the secondary and prespecified
         endpoints from the REGAL trial." / "We intend to present these findings at a major medical meeting in mid-year
         2027 and submit the results for publication in a peer-reviewed medical journal". mid-year 2027 -> year
         precision, keyed to Dec 31, as the site's other "mid-2027" rows.
   AATD  readout_aatd_2027-12-31-serp01  SERP-01 (in vivo base editing), Phase 1, alpha-1 antitrypsin deficiency,
         additional clinical data. Serapha Bio (formerly Boundless Bio, BOLD) 8-K EX-99.1, dateline "ROCKVILLE, Md.,
         December 18, 2026", filed 2026-12-22: "Serapha expects to dose the first patients in early 2027 and to disclose
         additional clinical data from SERP-01 by mid-2027." The release says the shares were expected to begin trading
         on the Nasdaq Capital Market under "AATD" on December 22, 2026. by mid-2027 -> year precision.
   DRTS  readout_drts_2027-06-30-impact  Alpha DaRT with first-line chemotherapy, IMPACT pilot study (pancreatic cancer
         section), initial data. Alpha Tau 6-K EX-99.1, dateline "JERUSALEM, December 28, 2026": "Initial data from
         IMPACT, the Company's 48-patient multicenter pilot study of Alpha DaRT with first-line chemotherapy in the United
         States, Canada and Israel, are expected in the first half of 2027." H1 -> year precision with guided half
         2027-H1, keyed to June 30, as the AZN H1 rows (apply_1227f_readouts.py).

Checked, no change (see the PR body): Werewolf (HOWL) and Ambros, no closing release yet (Dec 18 release: reverse split
effective "December 28, 2026 as of 4:01 p.m. Eastern Time", merger "expected to close on or about December 28, 2026");
Cogent (COGT) Dec 30 goal, no release after Dec 7 on it; FDA decisions Dec 22-28 for open rows: none.

    python apply_1228d_mining.py [--dry-run]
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

# ---------------------------------------------------------------- 1. RFL PDUFA row
RFL_URL = ("https://www.globenewswire.com/news-release/2026/12/28/3427660/0/en/rafael-holdings-announces-fda-acceptance-"
           "for-filing-and-granted-priority-review-of-new-drug-application-for-remibetadex-for-the-treatment-of-niemann-"
           "pick-disease-type-c.html")
RFL_8K = "https://www.sec.gov/Archives/edgar/data/1713863/000121390026132785/ea031662901ex99-1.htm"
RFL = {
    "id": "pdufa_rfl_2027-06-28", "t": "RFL", "company": "Rafael Holdings, Inc.", "d": "2027-06-28", "dp": "day",
    "name": "Remibetadex (formerly Trappsol Cyclo) - Niemann-Pick disease type C (NDA, priority review)",
    "type": "PDUFA", "ta": "Rare Disease", "cap": "", "st": "Upcoming", "ua": NOW, "url": "/pdufa/RFL-remibetadex-npc",
    "_d": {"indication": "Neurovisceral manifestations of Niemann-Pick disease type C (NPC), adults and children from birth",
           "event_slug": "RFL-remibetadex-npc",
           "source": "Rafael Holdings release, December 28, 2026, 07:00 ET (GlobeNewswire; NDA accepted, Priority Review)",
           "source_url": RFL_URL,
           "source_quote": "FDA assigned a Prescription Drug User Fee Act (PDUFA) goal date of June 28, 2027.",
           "source_note": ("Found 2026-12-28 by an OMW sweep of SEC filings and sponsor releases; the date is the "
                           "sponsor's own statement. The same release is the 8-K exhibit 99.1 filed December 28, 2026."),
           "sec_copy_url": RFL_8K,
           "sponsor_of_record": "Cyclo Therapeutics, LLC (a subsidiary of Rafael Holdings, Inc.)",
           "product_note": ("Remibetadex, previously identified as intravenous hydroxypropyl-\u03b2-cyclodextrin "
                            "(Trappsol\u00ae Cyclo\u2122), per the release."),
           "app_type": "NDA",
           "app_type_quote": "accepted for filing the New Drug Application (NDA) for remibetadex",
           "filed_indication": "Neurovisceral manifestations of Niemann-Pick disease type C (NPC), from birth",
           "indication_quote": ("seeking approval for the treatment of the neurovisceral manifestations of Niemann-Pick "
                                "Disease Type C (NPC)"),
           "review_type": "priority", "review_quote": "has granted the NDA a Priority Review.",
           "verified_at": DAY,
           "date_history": [{"date": "2027-06-28",
                             "note": f"created {DAY} from the sponsor's own statement (2026-12-28)"}]}}

# ---------------------------------------------------------------- 2. readout rows
SLS_URL = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm"
AATD_URL = "https://www.sec.gov/Archives/edgar/data/1782303/000119312526507016/d103009dex991.htm"
DRTS_URL = "https://www.sec.gov/Archives/edgar/data/1871321/000121390026132831/ea031664701ex99-1.htm"
SLS_Q = ("We intend to present these findings at a major medical meeting in mid-year 2027 and submit the results for "
         "publication in a peer-reviewed medical journal")
AATD_Q = ("Serapha expects to dose the first patients in early 2027 and to disclose additional clinical data from SERP-01 "
          "by mid-2027.")
DRTS_Q = ("Initial data from IMPACT, the Company\u2019s 48-patient multicenter pilot study of Alpha DaRT with first-line "
          "chemotherapy in the United States, Canada and Israel, are expected in the first half of 2027.")
SEC = "company guidance (SEC filing)"

# (rid, ticker, company, name, ta, program, trial, indication, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
#  extra _d)
G = [
 ("readout_sls_2027-12-31-regal-analyses", "SLS", None,
  "galinpepimut-S Phase 3 REGAL additional analyses (secondary and prespecified endpoints), medical meeting presentation",
  "Oncology", "galinpepimut-S (GPS)", "REGAL (Phase 3)",
  "Acute myeloid leukemia (AML) in second or later remission, patients who could not proceed to a stem cell transplant",
  "2027-12-31", "year", "year", "2027", "mid-year 2027", "8-K exhibit 99.1 (year-end letter to shareholders)",
  "2026-12-28", SLS_Q, SLS_URL,
  "additional analyses of secondary and prespecified endpoints (medical meeting presentation)",
  "The sentence before it reads \u201cWe are conducting additional analyses of the secondary and prespecified endpoints "
  "from the REGAL trial.\u201d The REGAL topline was reported November 17, 2026 (readout_sls_regal_2026q4). The same "
  "letter targets a BLA submission within the first half of 2027 (not a readout).",
  {}),
 ("readout_aatd_2027-12-31-serp01", "AATD", "Serapha Bio, Inc.",
  "SERP-01 Phase 1 additional clinical data (alpha-1 antitrypsin deficiency, in vivo base editing)",
  "Rare Disease", "SERP-01 (in vivo base editing)", "Phase 1 clinical trial (PiZZ genotype)",
  "Alpha-1 antitrypsin deficiency (AATD) with the PiZZ genotype",
  "2027-12-31", "year", "year", "2027", "by mid-2027", "8-K exhibit 99.1", "2026-12-18", AATD_Q, AATD_URL,
  "additional clinical data",
  "The release calls SERP-01 \u201ca proprietary, investigational in vivo base editing therapy\u201d \u201ccurrently in a "
  "Phase 1 clinical trial for the treatment of AATD with the PiZZ genotype\u201d. It announces the completed merger with "
  "Boundless Bio, Inc. (Nasdaq: BOLD) and says the shares were expected to begin trading on the Nasdaq Capital Market "
  "under AATD on December 22, 2026; the 8-K was filed December 22, 2026.",
  {"listing": ("Nasdaq Capital Market: AATD (Serapha Bio 8-K exhibit 99.1, December 18, 2026: expected to begin trading "
               "December 22, 2026); formerly Boundless Bio, Inc., Nasdaq: BOLD")}),
 ("readout_drts_2027-06-30-impact", "DRTS", "Alpha Tau Medical Ltd.",
  "Alpha DaRT with first-line chemotherapy, IMPACT pilot study (pancreatic cancer): initial data",
  "Oncology", "Alpha DaRT (device) with first-line chemotherapy", "IMPACT, 48-patient multicenter pilot study",
  "Pancreatic cancer (the sentence sits in the release's pancreatic cancer section)",
  "2027-06-30", "year", "half", "2027-H1", "first half of 2027", "6-K exhibit 99.1", "2026-12-28", DRTS_Q, DRTS_URL,
  "initial data",
  "The sentence itself does not name the cancer; it sits in the release's pancreatic cancer section, under the headline "
  "\u201cAlpha Tau Receives Marketing Approval for Alpha DaRT\u00ae in Locally Advanced or Metastatic Pancreatic Cancer in "
  "Israel\u201d. The study runs in the United States, Canada and Israel.",
  {"listing": "Nasdaq and TASE: DRTS (Alpha Tau 6-K exhibit 99.1, December 28, 2026)"}),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
    n = 0
    if RFL["id"] not in ids:
        assert RFL["_d"]["event_slug"] not in slugs and RFL["url"] not in slugs
        assert "June 28, 2027" in RFL["_d"]["source_quote"] and len(RFL["_d"]["filed_indication"]) <= 120
        rows.append(RFL)
        ids.add(RFL["id"])
        n += 1
        print(f"  + {RFL['id']}: RFL 2027-06-28 (day)")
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
                      "red_team": (f"{DAY}: found by an OMW sweep of SEC filings (8-K and 6-K, Dec 20-28, 2026); quote, "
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

    # homepage slate, day rows only (apply_1226b_new_pdufas.py)
    s_ = io.open(DATAJS, encoding="utf-8").read()
    k = s_.find("const SLATE=") + len("const SLATE=")
    slate, end = json.JSONDecoder().raw_decode(s_[k:])
    if not any(c.get("ticker") == "RFL" and c.get("date") == RFL["d"] for c in slate["catalysts"]):
        slate["catalysts"].append({"ticker": "RFL", "name": RFL["company"], "date": RFL["d"],
                                   "t_minus": (dt.date.fromisoformat(RFL["d"]) - TODAY).days, "drug": RFL["name"],
                                   "indication": RFL["_d"]["indication"], "price": None, "mcap": None, "cap": "",
                                   "adv": None, "cash_months": None})
        print("  + slate: RFL 2027-06-28")
        if not DRY:
            slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
            io.open(DATAJS, "w", encoding="utf-8", newline="\n").write(
                s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":")) + s_[k + end:])
    print(f"{n} row(s) {'would be ' if DRY else ''}added")
    return 0


if __name__ == "__main__":
    sys.exit(main())

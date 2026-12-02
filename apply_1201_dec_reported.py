# -*- coding: utf-8 -*-
"""apply_1201_dec_reported.py -- eight company-guided readouts (seven at first; BBO-11818 added after the live check) the companies reported on Nov 30, 2026 (ET), red-teamed
2026-11-30 ET evening (Dec 1 UTC).

A sweep of the 79 company-guided readout rows whose window ends in Nov/Dec 2026 against each company's newest statement
(David 2026-11-30, "OMW") found seven already reported; an independent pass re-read each release at its primary source
(company site, GlobeNewswire, or the SEC exhibit) and confirmed each is the readout the guidance promised:

  readout_phar_2026-11-30            Pharming leniolisib Phase II, CVID with immune dysregulation (guided "November 2026")
  readout_zbio_2026-12-31            Zenas obexelimab Phase 2 SunStone, SLE (guided Q4 2026) -- primary endpoint not met
  readout_zbio_2026-12-31-zb021      Zenas ZB021 initial Phase 1 data (guided Q4 2026)
  readout_phat_2026-12-31            Phathom VOQUEZNA Phase 2 pHalcon-EoE-201 topline (guided Q4 2026) -- met primary
  readout_bbot_2026-12-31-bbo10203   BridgeBio Oncology BBO-10203 / BBO-11818 monotherapy update (guided Q4 2026)
  readout_nvs_2026-12-31-remibrutin  Novartis remibrutinib Phase III RECHARGE-1/-2 in HS (guided Q4 2026) -- split result
  readout_glue_2026-12-31            Monte Rosa MRT-2359 + enzalutamide, AR-mutant mCRPC subset update (guided year-end)

Outcome labels are the companies' own words only: "positive" where the company's headline or text says positive topline
or met the primary endpoint (PHAT, PHAR); "primary endpoint not met" where it says so (SunStone); "reported" for early or
split results (ZB021, BBOT, GLUE, NVS), with the company's wording in the summary. Pharming names no primary endpoint,
so its summary says so and claims none was met. Quotes that are part of a longer sentence carry an ellipsis.

Checked and NOT changed: Precision BioSciences PBGENE-DMD (a Nov 5 DSMB safety release is not called the year-end
"initial safety data"), Oncolytics GOBLET Cohort 4 (an Oct 27 "updated data" release is not called the promised final
results). Also fixes the CRISPR Q3 release link (GlobeNewswire path "2026/11/2" -> "2026/11/02", the address it serves).

Idempotent. Facts only, not investment advice. RULE 1: release dates are the Eastern calendar day printed on the wire
(Novartis prints Basel, Nov 30; all seven are Nov 30 ET).

    python apply_1201_dec_reported.py [--dry-run]
"""
import argparse
import datetime as dt
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2026-11-30"  # ET day of the red team
REPORTED = "2026-11-30"
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
GNW = "https://www.globenewswire.com/news-release/2026/11/30/"

FIX = [
    dict(id="readout_phar_2026-11-30", t="PHAR", drug="leniolisib (Joenja)", outcome="positive", oc=None,
         url=GNW + "3412435/0/en/pharming-reports-positive-phase-ii-topline-data-for-leniolisib-in-common-variable-"
                   "immunodeficiency-cvid-with-immune-dysregulation.html",
         head="Pharming reports positive Phase II topline data for leniolisib in common variable immunodeficiency "
              "(CVID) with immune dysregulation",
         summary="Pharming announced positive Phase II topline results for leniolisib in CVID with immune dysregulation "
                 "on November 30, 2026: “The study demonstrated broad improvements across multiple manifestations "
                 "of immune dysregulation associated with CVID, including lymphoproliferation, cytopenias, and lung and "
                 "liver disease…” The release names no primary endpoint (company press release, 16:00 ET).",
         trial="Phase II (single-arm, open-label)", indication="CVID with immune dysregulation"),
    dict(id="readout_zbio_2026-12-31", t="ZBIO", drug="obexelimab", outcome="primary endpoint not met",
         oc="Did not meet primary endpoint",
         url=GNW + "3411799/0/en/zenas-biopharma-announces-topline-results-from-phase-2-sunstone-trial-of-obexelimab-"
                   "in-systemic-lupus-erythematosus.html",
         head="Zenas BioPharma Announces Topline Results from Phase 2 SunStone Trial of Obexelimab in Systemic Lupus "
              "Erythematosus",
         summary="Zenas BioPharma reported Phase 2 SunStone topline results on November 30, 2026: “The primary "
                 "endpoint of BILAG-Based Composite Lupus Assessment (BICLA) was not met in the primary analysis "
                 "population (modified intent-to-treat; mITT) at week 24.” The company says results numerically "
                 "favored obexelimab (company press release, 07:00 ET).",
         trial="Phase 2 SunStone", indication="Systemic lupus erythematosus"),
    dict(id="readout_zbio_2026-12-31-zb021", t="ZBIO", drug="ZB021 (oral IL-17AA/AF inhibitor)", outcome="reported",
         oc=None,
         url=GNW + "3412461/0/en/zenas-biopharma-announces-initial-phase-1-data-of-zb021-a-novel-oral-il-17aa-af-"
                   "inhibitor.html",
         head="Zenas BioPharma Announces Initial Phase 1 Data of ZB021, a Novel Oral IL-17AA/AF Inhibitor",
         summary="Zenas BioPharma announced initial Phase 1 data for ZB021 on November 30, 2026: “The data "
                 "demonstrated that once-daily oral dosing achieved average drug concentrations above the IC90…” "
                 "The company plans a Phase 2a trial in psoriatic arthritis in mid-2027 (company press release, "
                 "16:06 ET).",
         trial="Phase 1", indication="IL-17-mediated inflammatory disease"),
    dict(id="readout_phat_2026-12-31", t="PHAT", drug="VOQUEZNA (vonoprazan)", outcome="positive",
         oc="Met primary endpoint",
         url="https://www.sec.gov/Archives/edgar/data/1783183/000119312526480842/d195830d8k.htm",
         head="Phathom Pharmaceuticals Announces Positive Phase 2 Topline Results Showing VOQUEZNA® (vonoprazan) "
              "Met Both Primary and Key Secondary Endpoints in Adults with Eosinophilic Esophagitis (EoE)",
         summary="Phathom Pharmaceuticals said on November 30, 2026 that VOQUEZNA (vonoprazan) tablets met the primary "
                 "and key secondary endpoints in the Phase 2 pHalcon-EoE-201 trial in eosinophilic esophagitis: "
                 "“… 37.5% of patients treated with VOQUEZNA 20 mg once daily achieved histologic response "
                 "… at Week 12, compared with 6.8% of patients receiving placebo (p=0.0005), meeting the primary "
                 "endpoint.” (Form 8-K, Item 8.01).",
         trial="Phase 2 pHalcon-EoE-201", indication="Eosinophilic esophagitis (EoE)"),
    dict(id="readout_bbot_2026-12-31-bbo10203", t="BBOT", drug="BBO-10203", outcome="reported", oc=None,
         url=GNW + "3412466/0/en/bridgebio-oncology-therapeutics-reports-early-clinical-activity-for-bbo-11818-and-"
                   "bbo-10203-advancing-ras-pathway-combination-development-strategy.html",
         head="BridgeBio Oncology Therapeutics Reports Early Clinical Activity for BBO-11818 and BBO-10203, Advancing "
              "RAS-Pathway Combination Development Strategy",
         summary="BridgeBio Oncology Therapeutics announced updated preliminary Phase 1 data on November 30, 2026: "
                 "“BBO-10203 monotherapy showed a 56% disease control rate (DCR) in heavily pretreated colorectal "
                 "cancer (CRC) patients…” (company press release, 16:15 ET).",
         trial="Phase 1 BREAKER-101", indication="KRAS-mutant solid tumors"),
    # Added 2026-12-01 UTC (Nov 30 ET live check): the same Nov 30 release also delivers the BBO-11818 half of the
    # guided "BBO-11818 and BBO-10203 monotherapy data update expected in the fourth quarter of 2026".
    dict(id="readout_bbot_2026-12-31", t="BBOT", drug="BBO-11818", outcome="reported", oc=None,
         url=GNW + "3412466/0/en/bridgebio-oncology-therapeutics-reports-early-clinical-activity-for-bbo-11818-and-"
                   "bbo-10203-advancing-ras-pathway-combination-development-strategy.html",
         head="BridgeBio Oncology Therapeutics Reports Early Clinical Activity for BBO-11818 and BBO-10203, Advancing "
              "RAS-Pathway Combination Development Strategy",
         summary="BridgeBio Oncology Therapeutics announced updated preliminary Phase 1 KONQUER-101 data on November "
                 "30, 2026: \u201cBBO-11818 achieved a 24% objective response rate (4/17) in efficacy-evaluable "
                 "patients with KRAS G12D-mutant PDAC\u2026\u201d and \u201cAcross 63 patients treated with "
                 "BBO-11818 monotherapy, no dose-limiting toxicities were observed.\u201d (company press release, "
                 "16:15 ET).",
         trial="Phase 1 KONQUER-101", indication="KRAS-mutant solid tumors (KRAS G12D-mutant PDAC efficacy group)"),
    dict(id="readout_nvs_2026-12-31-remibrutin", t="NVS", drug="remibrutinib (Rhapsido)", outcome="reported",
         oc="RECHARGE-2 met primary endpoint; RECHARGE-1 did not",
         url="https://www.novartis.com/news/media-releases/novartis-reports-topline-results-from-phase-iii-clinical-"
             "trials-rhapsido-remibrutinib-hidradenitis-suppurativa-hs",
         head="Novartis reports topline results from Phase III clinical trials of Rhapsido® (remibrutinib) in "
              "hidradenitis suppurativa (HS)",
         summary="Novartis reported Phase III topline results in hidradenitis suppurativa on November 30, 2026: "
                 "“RECHARGE-2 met its primary endpoint”, while “RECHARGE-1 showed numerically higher "
                 "HiSCR50 response rates in patients on Rhapsido versus placebo at Week 16 but did not meet its primary "
                 "endpoint” (company press release, Basel; also filed on Form 6-K).",
         trial="Phase III RECHARGE-1 and RECHARGE-2", indication="Hidradenitis suppurativa (HS)"),
    dict(id="readout_glue_2026-12-31", t="GLUE", drug="MRT-2359 + enzalutamide", outcome="reported", oc=None,
         url="https://ir.monterosatx.com/news-releases/news-release-details/monte-rosa-therapeutics-announces-updated-"
             "phase-12-data-showing",
         head="Monte Rosa Therapeutics Announces Updated Phase 1/2 Data Showing Durable Clinical Benefit with MRT-2359 "
              "in Combination with Enzalutamide in Heavily Pretreated AR-Mutant Metastatic Castration-Resistant "
              "Prostate Cancer Patients",
         summary="Monte Rosa Therapeutics announced updated Phase 1/2 data in AR-mutant mCRPC on November 30, 2026: "
                 "“Median rPFS was 8.5 months in patients with AR mutations.” (company press release).",
         trial="Phase 1/2", indication="AR-mutant metastatic castration-resistant prostate cancer"),
]

CRSP_ID = "readout_crsp_2026-12-31"
CRSP_BAD, CRSP_GOOD = "/news-release/2026/11/2/", "/news-release/2026/11/02/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0
    for f in FIX:
        row = by.get(f["id"])
        assert row is not None, f"{f['id']} missing"
        assert row["t"] == f["t"], f"{f['id']}: ticker {row['t']}"
        dd = row.setdefault("_d", {})
        if row.get("st") == "Reported" and row.get("d") == REPORTED and row.get("url") == f["url"]:
            print(f"  {f['id']}: already Reported")
        else:
            assert row.get("st") == "Guided", f"{f['id']} is {row.get('st')}"
            if not dd.get("date_history"):
                dd["date_history"] = [{"date": row["d"], "note": "date the row held before it was reported"}]
            dd["date_history"].append({
                "date": REPORTED, "changed": DAY,
                "why": f"The company's release of {REPORTED} reports this readout: “{f['head']}”. A reported "
                       f"row carries the day it was reported. Was {row['d']} ({row.get('dp')}, "
                       f"{dd.get('guided_label') or 'company guidance'})."})
            row.update({"st": "Reported", "d": REPORTED, "dp": "day", "url": f["url"], "ua": NOW})
            if f["oc"]:
                row["oc"] = f["oc"]
            row.pop("dm", None)
            n += 1
            print(f"  {f['id']}: Guided -> Reported {REPORTED} ({f['outcome']})")
        dd.update({"review": f["summary"], "reported_source_url": f["url"]})
        rt = f"{DAY}: results release re-read at its primary source by an independent pass; quotes checked word for word. "
        if not str(dd.get("red_team") or "").startswith(rt):
            dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]
        entry = {"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": REPORTED, "outcome": f["outcome"],
                 "summary": f["summary"], "source_url": f["url"],
                 "guided_window": str(dd.get("guided_label") or ""), "trial": f["trial"],
                 "indication": f["indication"],
                 "note": f"December-window sweep {DAY}: reported inside the company's guided window; red-teamed "
                         "against the primary release"}
        man["reported"] = [m for m in man["reported"] if m.get("id") != f["id"]] + [entry]

    c = by.get(CRSP_ID)
    if c is not None:
        for holder, key in ((c, "url"), (c.get("_d") or {}, "source_url")):
            if CRSP_BAD in str(holder.get(key) or ""):
                holder[key] = holder[key].replace(CRSP_BAD, CRSP_GOOD)
                print(f"  {CRSP_ID}: {key} link path fixed")

    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row(s) moved to Reported")
    return 0


if __name__ == "__main__":
    sys.exit(main())

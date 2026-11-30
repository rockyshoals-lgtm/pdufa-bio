# -*- coding: utf-8 -*-
"""apply_1129_early_readout_actu.py -- a registry-estimate readout the sponsor had already reported, red-teamed 2026-11-29.

Same problem and same rule as apply_1127h_early_readouts.py: an Estimated row's window is the trial's ClinicalTrials.gov
primary-completion date, so a sponsor that reports before it stayed listed as "upcoming". A sweep of the 20 Estimated
rows due Dec 2026 to Mar 2027 against each sponsor's release history (David 2026-11-29, "OMW") found five candidates;
an independent red team re-opened each release and registry record and kept one:

  readout_actu_2026-12-15  Actuate elraglusib + FOLFIRINOX +/- losartan, NCT05077800 (window Dec 2026)
      Release Jun 1, 2026 (GlobeNewswire): "Actuate Therapeutics Announces ASCO Poster Presentations Demonstrating
      Compelling Clinical and Biomarker Data for Elraglusib in First-Line Metastatic Pancreatic Cancer". Same trial: the
      ASCO poster's title is the registry record's official title (Phase 2, four arms of FOLFIRINOX +/- elraglusib +/-
      losartan, untreated metastatic pancreatic cancer); the release reports median PFS, the registry primary measure.

Checked and NOT changed: Jazz zanidatamab (the June 2026 estimate row can't be tied to HERIZON-GEA-01, whose registry
primary completion was July 31, 2026 while the row was live), Cardiff CRDF-004 (Phase 1b part only), Candel CAN-3110
(primary measure is maximum tolerated dose; the release reports immature survival), Gilead EVOKE-02 (cohorts A-B
preliminary only).

Idempotent. Facts only, not investment advice. RULE 1: dates are calendar dates as printed by the sponsor (ET).

    python apply_1129_early_readout_actu.py [--dry-run]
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
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-11-29"
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

FIX = [
    {"id": "readout_actu_2026-12-15", "nct": "NCT05077800", "program": "elraglusib (9-ING-41) + FOLFIRINOX + losartan",
     "trial": "Phase 2 four-arm, multi-institutional study (sponsor-investigator Colin D. Weekes, MD, PhD; Mass General)",
     "indication": "untreated metastatic pancreatic ductal adenocarcinoma",
     "date": "2026-06-01",
     "head": "Actuate Therapeutics Announces ASCO Poster Presentations Demonstrating Compelling Clinical and "
             "Biomarker Data for Elraglusib in First-Line Metastatic Pancreatic Cancer",
     "url": "https://www.globenewswire.com/news-release/2026/06/01/3304175/0/en/actuate-therapeutics-announces-asco-"
            "poster-presentations-demonstrating-compelling-clinical-and-biomarker-data-for-elraglusib-in-first-line-"
            "metastatic-pancreatic-cancer.html",
     "why": "the ASCO poster's title is the registry record's official title (Phase 2, four arms of FOLFIRINOX with or "
            "without elraglusib and losartan, untreated metastatic pancreatic cancer), and the release reports median "
            "progression-free survival, the registry's primary measure",
     "page": "/ticker/ACTU", "src": "Actuate Therapeutics press release, Jun 1, 2026 (GlobeNewswire)",
     "was": "Actuate's Phase 2 trial of elraglusib with FOLFIRINOX and losartan in metastatic pancreatic cancer "
            "(NCT05077800) was listed as an upcoming readout, estimated December 2026 from the registry.",
     "now": "Listed as reported on Jun 1, 2026, when Actuate released the trial's progression-free survival data "
            "at ASCO."},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have = {m["id"] for m in man["reported"]}
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have_c = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    n = 0
    for f in FIX:
        row = by.get(f["id"])
        if not row:
            print(f"  {f['id']}: not in dataset, skipped")
            continue
        dd = row.setdefault("_d", {})
        blk = dd.get("nct_id") if isinstance(dd.get("nct_id"), dict) else {}
        assert str(blk.get("nct") or "").upper() == f["nct"], f"{f['id']}: NCT is {blk.get('nct')}, expected {f['nct']}"
        review = f"{row.get('company')} reported this readout on {f['date']}: “{f['head']}” (company press release)."
        if row.get("st") != "Reported" or row.get("d") != f["date"]:
            hist = dd.get("date_history") or [{"date": str(row["id"])[-10:], "note": "date the row was keyed on when created"}]
            hist.append({"date": f["date"], "changed": DAY,
                         "why": (f"The sponsor's release of {f['date']} reports this trial's results ({f['why']}). "
                                 f"A reported row carries the day it was reported. Was {row.get('d')} "
                                 f"({row.get('dp')}), the registry primary-completion estimate.")})
            dd["date_history"] = hist
            row.update({"st": "Reported", "d": f["date"], "dp": "day", "url": f["url"], "ua": NOW})
            row.pop("dm", None)
            n += 1
        dd.update({"review": review, "reported_source_url": f["url"], "program": dd.get("program") or f["program"],
                   "trial": dd.get("trial") or f["trial"], "indication": dd.get("indication") or f["indication"],
                   "source": "company release (sponsor reported results before the registry window)",
                   "early_readout_check": {"checked": DAY, "basis": f["why"]}})
        dd.pop("resolution", None)
        if f["id"] not in have:
            man["reported"].append({"id": f["id"], "t": row["t"], "drug": dd["program"], "reported_date": f["date"],
                                    "outcome": "reported", "summary": review, "source_url": f["url"],
                                    "guided_window": "",
                                    "note": f"early-readout sweep {DAY}: the sponsor reported before the registry "
                                            "primary-completion window; red-teamed against the release and the registry"})
        key = (DAY, f["page"], f["was"])
        if key not in have_c:
            corr["entries"].append({"date": DAY, "page": f["page"], "was": f["was"],
                                    "now": f["now"],
                                    "source": f["src"]})
        print(f"  {f['id']} -> Reported {f['date']}")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"{n} row(s) moved to Reported")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""apply_1208b_sweep_readouts.py -- Dec 8, 2026 accuracy sweep (David: "make OMW trigger accuracy checks we have to be
perfect here"): six open readout rows that no longer matched the sponsor's newest statement.

MOVED by the sponsor (the row still showed the old window):
  readout_ocs_2026-12-31   Oculis licaminlimab PREDICT-1 topline: was "around year-end 2026"; Oculis's Dec 8, 2026 R&D
                           Day release: "topline results are expected by the beginning of January 2027".
  readout_jspr_2026-12-31  Jasper vensobafusp alfa (KP104) interim IgAN data: was Q4 2026; Jasper's Dec 8, 2026 release
                           (SEC 8-K Ex. 99.1): "Interim 13-week Phase 2 proof-of-concept data of vensobafusp alfa (KP104)
                           in IgAN patients expected in early January 2027".

REPORTED by the sponsor (the row still showed them as upcoming or passed):
  readout_agen_2026-12-05  Agenus BOT+BAL expanded outcomes, ESMO Asia: Business Wire release Dec 5, 2026, 9:50 PM ET
                           (Dec 6, 03:50 CET on the wire copy).
  readout_olma_2026-12-09/-10/-11  Olema OP-3136, palazestrant + everolimus, palazestrant + atirmociclib: data released
                           Dec 8, 2026, 12:00 ET (GlobeNewswire), ahead of the SABCS posters on Dec 9, 10 and 11.
  readout_clrb_2026-12-31  Cellectar CLR 125 initial first-in-human dosimetry data: Dec 2, 2026 release (GlobeNewswire);
                           the posters are at SABCS Dec 8-11; "Additional patient safety and antitumor activity results
                           anticipated in 1H 2027".

Outcome labels are "reported" only (none of these is a primary-endpoint readout). Every fix is logged on /corrections.
Idempotent. Facts only, not investment advice. RULE 1: release days are the Eastern calendar day.

    python apply_1208b_sweep_readouts.py [--dry-run]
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
DAY = "2026-12-08"
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

OCS_URL = ("https://www.globenewswire.com/news-release/2026/12/08/3417199/0/en/"
           "r-d-day-highlights-advances-in-precision-dry-eye-treatment-and-eye-to-brain-neuroprotection.html")
JSPR_URL = "https://www.sec.gov/Archives/edgar/data/1788028/000121390026127455/ea031473601ex99-1.htm"
AGEN_URL = "https://www.businesswire.com/news/home/20261205960571/en/"
OLMA_URL = ("https://www.globenewswire.com/news-release/2026/12/08/3417640/0/en/olema-oncology-announces-data-"
            "highlighting-advancement-of-palazestrant-and-op-3136-programs-at-the-2026-san-antonio-breast-cancer-"
            "symposium.html")
CLRB_URL = ("https://www.globenewswire.com/news-release/2026/12/02/3413860/29076/en/cellectar-biosciences-to-present-"
            "two-posters-highlighting-initial-clinical-data-from-phase-1b-trial-of-clr-125-in-triple-negative-breast-"
            "cancer-tnbc-patients-at-the-san-antonio-bre.html")

MOVES = [
    dict(id="readout_ocs_2026-12-31", t="OCS", d="2027-01-31", dm="2027-01", label="early January 2027",
         quote="topline results are expected by the beginning of January 2027", url=OCS_URL, filed=DAY,
         form="press release", src="company guidance (company release)",
         page="/ticker/OCS",
         was="The Oculis licaminlimab PREDICT-1 topline row still said “around year-end 2026” after Oculis's "
             "December 8, 2026 R&D Day release moved it to early January 2027.",
         now="Dated early January 2027 (month precision), quoting the December 8 release."),
    dict(id="readout_jspr_2026-12-31", t="JSPR", d="2027-01-31", dm="2027-01", label="early January 2027",
         quote="Interim 13-week Phase 2 proof-of-concept data of vensobafusp alfa (KP104) in IgAN patients expected "
               "in early January 2027",
         url=JSPR_URL, filed=DAY, form="8-K", src="company guidance (SEC filing)",
         page="/ticker/JSPR",
         was="The Jasper vensobafusp alfa (KP104) interim IgAN row still said the fourth quarter of 2026 after "
             "Jasper's December 8, 2026 release moved it to early January 2027.",
         now="Dated early January 2027 (month precision), quoting the December 8 release (SEC Form 8-K, Exhibit 99.1)."),
]

GNW_OLMA_POSTERS = "The findings will be presented in three posters at the 2026 San Antonio Breast Cancer Symposium (SABCS)"
REPORTS = [
    dict(id="readout_agen_2026-12-05", t="AGEN", reported="2026-12-05", url=AGEN_URL,
         drug="botensilimab + balstilimab (BOT/BAL)", trial="Phase 1b (>400 patients)",
         indication="Historically immunotherapy-resistant advanced solid tumors",
         head="Agenus Reports Long-Term Survival and Broad Clinical Activity with BOT+BAL Across Five Historically "
              "Immunotherapy-Resistant Cancers at ESMO Asia 2026",
         summary="Agenus released its ESMO Asia 2026 expanded outcomes analysis of botensilimab plus balstilimab on "
                 "December 5, 2026 at 9:50 PM ET: “Agenus Reports Long-Term Survival and Broad Clinical Activity "
                 "with BOT+BAL Across Five Historically Immunotherapy-Resistant Cancers at ESMO Asia 2026” "
                 "(company release, Business Wire).",
         page="/ticker/AGEN",
         was="The Agenus BOT+BAL ESMO Asia row still showed the December 5, 2026 presentation as passed with no "
             "results release, although Agenus released the results that evening (9:50 PM ET).",
         now="Marked Reported December 5, 2026, linking Agenus's release."),
] + [
    dict(id=i, t="OLMA", reported="2026-12-08", url=OLMA_URL, drug=drug, trial=trial,
         indication="ER+/HER2- advanced breast cancer",
         head="Olema Oncology Announces Data Highlighting Advancement of Palazestrant and OP-3136 Programs at the 2026 "
              "San Antonio Breast Cancer Symposium",
         summary=f"Olema released these data on December 8, 2026 at 12:00 PM ET, ahead of the SABCS poster ({poster}): "
                 f"“{q}” (company release, GlobeNewswire).",
         page="/ticker/OLMA",
         was=f"The Olema {short} row still showed the {poster} as upcoming after Olema released the data on "
             "December 8, 2026.",
         now="Marked Reported December 8, 2026, linking Olema's release; the poster day stays in the row's history.")
    for i, drug, trial, poster, short, q in [
        ("readout_olma_2026-12-09", "OP-3136", "Phase 1",
         "poster P1-4-16, Wednesday, December 9, 2026, 11:30 AM to 1:00 PM ET", "OP-3136 Phase 1",
         "OP-3136 showed promising anti-tumor activity, both as a monotherapy and in combination with fulvestrant"),
        ("readout_olma_2026-12-10", "palazestrant (OP-1250) + everolimus", "Phase 1b/2",
         "poster P4-13-28, Thursday, December 10, 2026, 6:00 to 7:30 PM ET", "palazestrant plus everolimus",
         "Efficacy data are mature; median progression-free survival (PFS) was 13.3 months overall"),
        ("readout_olma_2026-12-11", "palazestrant (OP-1250) + atirmociclib", "Phase 1b",
         "presentation PS10-11, Friday, December 11, 2026, 8:00 to 9:30 AM ET", "palazestrant plus atirmociclib",
         "Preliminary antitumor activity was encouraging and data continue to mature."),
    ]
] + [
    dict(id="readout_clrb_2026-12-31", t="CLRB", reported="2026-12-02", url=CLRB_URL,
         drug="CLR 125 (CLR 121125)", trial="Phase 1b dose-finding", indication="Triple-negative breast cancer",
         head="Cellectar Biosciences to Present Two Posters Highlighting Initial Clinical Data from Phase 1b Trial of "
              "CLR 125 in Triple Negative Breast Cancer (TNBC) Patients at the San Antonio Breast Cancer Symposium",
         summary="Cellectar announced initial first-in-human dosimetry data from the Phase 1b CLR 125 trial on December "
                 "2, 2026, with two posters at SABCS (December 8 to 11): “Selective tumor uptake demonstrated by "
                 "first-in-human dosimetry data from Phase 1b clinical trial of CLR 125 in TNBC”. Cellectar says "
                 "“Additional patient safety and antitumor activity results anticipated in 1H 2027” "
                 "(company release, GlobeNewswire).",
         page="/ticker/CLRB",
         was="The Cellectar CLR 125 Phase 1b row still showed initial data as due in the fourth quarter of 2026 after "
             "Cellectar announced initial dosimetry data on December 2, 2026.",
         now="Marked Reported December 2, 2026, linking Cellectar's release, which puts further safety and activity "
             "results in the first half of 2027."),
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
    corr = json.load(io.open(CORR, encoding="utf-8"))
    rt = f"{DAY}: accuracy sweep re-read the sponsor's newest release at its primary source. "
    fixes = []

    for f in MOVES:
        row = by[f["id"]]
        assert row["t"] == f["t"] and row["type"] == "Readout"
        dd = row.setdefault("_d", {})
        if row.get("d") == f["d"] and dd.get("guided_label") == f["label"]:
            print(f"  {f['id']}: already moved")
        else:
            assert row.get("st") == "Guided", f"{f['id']} is {row.get('st')}"
            hist = dd.setdefault("date_history", [])
            hist.append({"date": f["d"], "changed": DAY,
                         "why": f"Re-sourced to the company's newest statement ({f['form']} {f['filed']}): "
                                f"“{f['quote']}”. Was {row['d']} ({row.get('dp')}, "
                                f"{dd.get('guided_label') or 'company guidance'})."})
            row.update({"d": f["d"], "dp": "month", "dm": f["dm"], "url": f["url"], "ua": NOW})
            dd.update({"guided_precision": "month", "guided_window": f["dm"], "guided_label": f["label"],
                       "guided_form": f["form"], "guided_filed": f["filed"], "guidance_text": f["quote"],
                       "date_quote": f["quote"], "source_url": f["url"], "source": f["src"]})
            print(f"  {f['id']}: moved to {f['label']}")
        if not str(dd.get("red_team") or "").startswith(rt):
            dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]
        fixes.append(f)

    for f in REPORTS:
        row = by[f["id"]]
        assert row["t"] == f["t"] and row["type"] == "Readout"
        dd = row.setdefault("_d", {})
        if row.get("st") == "Reported" and row.get("url") == f["url"]:
            print(f"  {f['id']}: already Reported")
        else:
            assert row.get("st") == "Guided", f"{f['id']} is {row.get('st')}"
            hist = dd.setdefault("date_history", [])
            if not hist:
                hist.append({"date": row["d"], "note": "date the row held before it was reported"})
            hist.append({"date": f["reported"], "changed": DAY,
                         "why": f"The company's release of {f['reported']} reports this readout: “{f['head']}”. "
                                f"A reported row carries the day it was reported. Was {row['d']} ({row.get('dp')}, "
                                f"{dd.get('guided_label') or 'company guidance'})."})
            row.update({"st": "Reported", "d": f["reported"], "dp": "day", "url": f["url"], "ua": NOW})
            row.pop("dm", None)
            print(f"  {f['id']}: Guided -> Reported {f['reported']}")
        dd.update({"review": f["summary"], "reported_source_url": f["url"]})
        if not str(dd.get("red_team") or "").startswith(rt):
            dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]
        entry = {"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": f["reported"], "outcome": "reported",
                 "summary": f["summary"], "source_url": f["url"], "guided_window": str(dd.get("guided_window") or ""),
                 "trial": f["trial"], "indication": f["indication"],
                 "note": f"accuracy sweep {DAY}: reported by the company; red-teamed against the primary release"}
        man["reported"] = [m for m in man["reported"] if m.get("id") != f["id"]] + [entry]
        fixes.append(f)

    have = {(e.get("date"), e.get("was")) for e in corr["entries"]}
    for f in fixes:
        if (DAY, f["was"]) not in have:
            corr["entries"].append({"date": DAY, "page": f["page"], "was": f["was"], "now": f["now"], "source": f["url"]})

    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {len(fixes)} row(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""apply_1130c_slgl_reported.py -- Sol-Gel's SGT-610 Phase 3 top-line readout, reported on its guided day (2026-11-30 ET).

  readout_slgl_2026-12-31  SGT-610 (patidegib gel, 2%) pivotal Phase 3 (SGT-610-01) in Gorlin syndrome. Guided to the
      company's Nov 30, 2026 8:00 am ET conference call (release of Nov 27). Sol-Gel's own release, GlobeNewswire,
      Nov 30, 2026 07:00 ET: "Sol-Gel Technologies Announces Positive Top-Line Results from Pivotal Phase 3 Clinical
      Trial of SGT-610 (Patidegib Gel, 2%) in Gorlin Syndrome". It states the trial "met its primary endpoint" (53%
      reduction in the rate of new facial BCCs vs vehicle at Month 12, ITT, p=0.0135). The release also states that
      the secondary endpoint (new surgically eligible BCCs) did not reach statistical significance in the ITT or
      per-protocol population; the summary says so, with the safety counts. SEC copy: 6-K Exhibit 99.1 (CIK 1684693).

Same convention as KOD/ABCL/TECX: the row moves to Reported on the day the company reported, carries the release as its
url, and readout_reported_manual.json gets the entry build_guided_readouts.py / build_readout_results.py /
build_drug_pages.py read. "positive" is the company's own headline word; no outcome beyond its words is inferred.
No day move is recorded (prices are added only from adjusted closes after the session).

Idempotent. Facts only, not investment advice. RULE 1: the release time is printed in Eastern (07:00 ET = 04:00 PT).

    python apply_1130c_slgl_reported.py [--dry-run]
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
DAY = "2026-11-30"  # ET day of the release and the red team

ID = "readout_slgl_2026-12-31"
REPORTED = "2026-11-30"
HEAD = ("Sol-Gel Technologies Announces Positive Top-Line Results from Pivotal Phase 3 Clinical Trial of SGT-610 "
        "(Patidegib Gel, 2%) in Gorlin Syndrome")
URL = ("https://www.globenewswire.com/news-release/2026/11/30/3411801/0/en/sol-gel-technologies-announces-positive-"
       "top-line-results-from-pivotal-phase-3-clinical-trial-of-sgt-610-patidegib-gel-2-in-gorlin-syndrome.html")
SEC = "https://www.sec.gov/Archives/edgar/data/0001684693/000117891326005420/exhibit_99-1.htm"
PRIMARY = ("The Phase 3 trial met its primary endpoint, demonstrating a clinically meaningful, statistically significant "
           "reduction of 53% in the rate of new facial BCCs versus vehicle at Month 12 in the intent-to-treat (ITT) "
           "population (p=0.0135)")
NDA = ("Sol-Gel plans to submit a New Drug Application (NDA) to the U.S. Food and Drug Administration (FDA) for SGT-610 "
       "(patidegib gel, 2%) for the prevention of new basal cell carcinoma (BCC) lesions in adults with Gorlin syndrome "
       "in the second quarter of 2027")
REVIEW = (f"Sol-Gel Technologies announced on November 30, 2026 that its pivotal Phase 3 trial of SGT-610 (patidegib "
          f"gel, 2%) in Gorlin syndrome met its primary endpoint: \u201c{PRIMARY}\u2026\u201d. Per the release, the "
          f"secondary endpoint (new surgically eligible BCCs at Month 12; 30% reduction in the ITT population, "
          f"p=0.1542) did not reach statistical significance in either the ITT or the per-protocol population. The "
          f"release reports no drug-related serious adverse events or deaths, and treatment-related adverse events in "
          f"11 patients on patidegib versus 6 on vehicle. The company says it plans an NDA submission in the second "
          f"quarter of 2027 (company press release; same text filed as Exhibit 99.1 to a Form 6-K).")
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    row = {r["id"]: r for r in rows}.get(ID)
    assert row is not None, f"{ID} missing"
    dd = row.setdefault("_d", {})
    assert row["t"] == "SLGL" and "SGT-610" in (dd.get("program") or ""), f"{ID}: not the SGT-610 row"
    if row.get("st") == "Reported" and row.get("d") == REPORTED and row.get("url") == URL:
        print(f"  {ID}: already Reported")
    else:
        assert row.get("st") == "Guided" and row.get("d") == REPORTED, f"{ID}: {row.get('st')} {row.get('d')}"
        dd.setdefault("date_history", []).append({
            "date": REPORTED, "changed": DAY,
            "why": f"Sol-Gel's release of {REPORTED} (07:00 ET) reports the top-line results: “{HEAD}”. "
                   f"A reported row carries the day it was reported. Was {row['d']} ({row.get('dp')}, guided to the "
                   f"company's 8:00 am ET call)."})
        row.update({"st": "Reported", "d": REPORTED, "dp": "day", "url": URL, "ua": NOW, "oc": "Met primary endpoint"})
        row.pop("dm", None)
        print(f"  {ID}: Guided -> Reported {REPORTED}")
    dd.update({"review": REVIEW, "reported_source_url": URL, "next_step_stated": "\u2026" + NDA + "\u2026", "sec_copy_url": SEC})
    rt = (f"{DAY}: results release read on GlobeNewswire and as 6-K Exhibit 99.1 by two independent passes; "
          f"primary-endpoint and NDA sentences match word for word in both copies. ")
    if not str(dd.get("red_team") or "").startswith(rt):
        dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]

    man = json.load(io.open(MANUAL, encoding="utf-8"))
    entry = {"id": ID, "t": "SLGL", "drug": "SGT-610 (patidegib gel, 2%)", "reported_date": REPORTED,
             "outcome": "positive", "summary": REVIEW, "source_url": URL,
             "guided_window": "Nov 30, 2026 (company conference call)", "trial": "SGT-610-01 (pivotal Phase 3)",
             "indication": "Prevention of new basal cell carcinomas in Gorlin syndrome",
             "note": f"reported on its guided day; red team {DAY}, release read word for word"}
    man["reported"] = [m for m in man["reported"] if m.get("id") != ID] + [entry]

    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())

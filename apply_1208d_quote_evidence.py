# -*- coding: utf-8 -*-
"""apply_1208d_quote_evidence.py -- Dec 8, 2026 accuracy sweep: two open PDUFA rows whose stored "quotes" were not
on the page they cite.

  pdufa_vrtx_2026-11-30  Vertex povetacicept. app_type_quote/indication_quote read "The biologics license application
      for accelerated approval of povetacicept for adults with IgAN is under priority", a sentence on neither the
      cited 10-Q excerpt nor Vertex's releases. Re-sourced word for word to Vertex's June 1, 2026 acceptance release
      (Business Wire): "has accepted its Biologics License Application (BLA) submission for povetacicept" and "in
      adults with immunoglobulin A nephropathy (IgAN)".
  pdufa_gild_2026-12-23  Gilead/Kite anito-cel. The quote "The BLA for anito-cel as a fourth-line treatment ..." is not
      in the cited Nov 4, 2026 release, and "fourth-line" overstated it: the release says the iMMagine-1 study was "in
      people who received three or more prior lines of therapy" and its abstracts say "4L+". The indication now reads
      "after three or more prior lines of therapy (4L+)" on the row and on the pages that print it. Logged on
      /corrections.

Idempotent. Facts only, not investment advice.

    python apply_1208d_quote_evidence.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-08"
VRTX_URL = "https://www.businesswire.com/news/home/20260601424914/en"
GILD_URL = ("https://www.businesswire.com/news/home/20261104303376/en/Gilead-and-Kite-Advance-Leadership-With-New-Data-"
            "Across-Pipeline-and-Portfolio-at-ASH-2026/")
OLD_IND = "Relapsed or refractory multiple myeloma (fourth-line), BCMA CAR-T"
NEW_IND = "Relapsed or refractory multiple myeloma after three or more prior lines of therapy (4L+), BCMA CAR-T"
PAGES = ["pdufa/GILD-anito-cel", "drug/anito-cel", "fda-this-month", "condition/cancer", "calendar/2026/december"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}

    v = by["pdufa_vrtx_2026-11-30"]["_d"]
    v.update({"evidence_source_url": VRTX_URL,
              "app_type_quote": "has accepted its Biologics License Application (BLA) submission for povetacicept",
              "indication_quote": "in adults with immunoglobulin A nephropathy (IgAN)", "verified_at": DAY})
    g_row = by["pdufa_gild_2026-12-23"]
    g = g_row["_d"]
    g.update({"evidence_source_url": GILD_URL,
              "app_type_quote": "Biologics License Application (BLA) submission, which is under review with a "
                                "Prescription Drug User Fee Act (PDUFA) target date of December 23, 2026",
              "indication_quote": "study of anito-cel in people who received three or more prior lines of therapy",
              "filed_indication": "Relapsed or refractory multiple myeloma, after three or more prior lines of therapy",
              "verified_at": DAY})
    if g.get("indication") == OLD_IND:
        g["indication"] = NEW_IND
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    n = 0
    for rel in PAGES:
        p = os.path.join(HERE, "pdufa_site_src", rel, "index.html")
        if not os.path.exists(p):
            continue
        doc = io.open(p, encoding="utf-8").read()
        low_old, low_new = OLD_IND[0].lower() + OLD_IND[1:], NEW_IND[0].lower() + NEW_IND[1:]
        if OLD_IND in doc or low_old in doc:
            doc = doc.replace(OLD_IND, NEW_IND).replace(low_old, low_new)
            io.open(p, "w", encoding="utf-8", newline="").write(doc)
            n += 1
            print(f"  {rel}: indication restated")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    was = ("The anito-cel (anitocabtagene autoleucel) PDUFA row gave the indication as “Relapsed or refractory "
           "multiple myeloma (fourth-line)”, while Gilead's release says the study enrolled people who received "
           "three or more prior lines of therapy (4L+).")
    if not any(e.get("date") == DAY and e.get("was") == was for e in corr["entries"]):
        corr["entries"].append({"date": DAY, "page": "/pdufa/GILD-anito-cel", "was": was,
                                "now": "The indication reads “after three or more prior lines of therapy (4L+)”, "
                                       "in the release's own words.",
                                "source": "Gilead and Kite release, Business Wire, November 4, 2026 (" + GILD_URL + ")"})
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: 2 rows, {n} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

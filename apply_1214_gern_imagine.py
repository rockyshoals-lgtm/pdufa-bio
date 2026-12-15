# -*- coding: utf-8 -*-
"""apply_1214_gern_imagine.py -- OMW 2026-12-14 (ET): Geron's IMAGINE row promised data that the poster did not have.

  readout_gern_2026-12-13  Geron, imetelstat + azacitidine with or without venetoclax, Phase 1/1b IMAGINE in
      relapsed/refractory AML, ASH 2026 poster #3402, Sun Dec 13, 2026. The row read "Phase 1/1b IMAGINE data".
      Geron's Dec 13, 2026 release ("Geron Corporation Announces Six Presentations at ASH 2026 that Highlight
      Telomerase Inhibition Across Hematologic Malignancies") calls it a trial-in-progress poster: it describes the
      study's design and gives no efficacy or safety results. Geron's Nov 4 release had given only the poster's title.

The row is renamed so it no longer promises data, and resolved as a company-posted presentation (the convention of
apply_1212_posters.py and apply_1213_blte_deck.py), with a note that the poster held no results. One /corrections
entry. RULE 1: the Dec 13 release lists the session as 6:00-8:00 PM CT (7:00-9:00 PM ET); the Nov 4 release had
labeled the same session ET. Idempotent. Facts only, not investment advice.

    python apply_1214_gern_imagine.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-14"  # ET day of the check
RID = "readout_gern_2026-12-13"
URL = ("https://ir.geron.com/news-releases/news-release-details/"
       "geron-corporation-announces-six-presentations-ash-2026-highlight")
HEAD = ("Geron Corporation Announces Six Presentations at ASH 2026 that Highlight Telomerase Inhibition Across "
        "Hematologic Malignancies")
NAME = ("imetelstat (RYTELO) + azacitidine with or without venetoclax Phase 1/1b IMAGINE trial-in-progress poster "
        "(study design, no results)")
DESCRIBED = "Trial-in-progress poster (study design, no results), ASH 2026 poster #3402"
RES = {
    "state": "sponsor_release", "kind": "presentation", "date": "2026-12-13",
    "headline": HEAD, "url": URL, "page": URL,
    "quote": ("This trial-in-progress poster described IMAGINE, a two-part, open-label, single-institution "
              "Phase 1/1b study"),
    "note": ("Trial-in-progress poster #3402, ASH 2026, Sun Dec 13, 2026, 6:00-8:00 PM CT (7:00-9:00 PM ET), New "
             "Orleans; presenting author Douglas Tremblay, M.D. Geron's Dec 13 release describes the study's design "
             "(Part A imetelstat plus azacitidine; Part B imetelstat with azacitidine and venetoclax) and reports no "
             "efficacy or safety results. Geron's Nov 4 release listed the poster by title only."),
    "checked": DAY, "reviewed": DAY,
    "basis": "Geron's own Dec 13, 2026 release, read by hand and by an independent red team",
}
WAS = ("Geron's IMAGINE poster at ASH 2026 (Dec 13) was listed as “Phase 1/1b IMAGINE data” and still "
       "showed as guided.")
NOW = ("Renamed a trial-in-progress poster and shown as a company-posted presentation of Dec 13, 2026: Geron's own "
       "release says the poster described the study's design, and it reports no results.")
SRC = f"Geron Corporation release, Dec 13, 2026, “{HEAD}” ({URL})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next((x for x in rows if x.get("id") == RID), None)
    assert r is not None, f"{RID} missing"
    assert r["t"] == "GERN" and r.get("type") == "Readout" and r.get("d") == "2026-12-13", RID
    d = r.setdefault("_d", {})
    n = 0
    if r.get("name") != NAME:
        r["name"] = NAME; n += 1
    if d.get("readout_described") != DESCRIBED:
        d["readout_described"] = DESCRIBED; n += 1
    if d.get("resolution") != RES:
        d["resolution"] = RES; n += 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    if (DAY, "/ticker/GERN", WAS) not in have:
        corr["entries"].append({"date": DAY, "page": "/ticker/GERN", "was": WAS, "now": NOW, "source": SRC})
        nc = 1
    if a.dry_run:
        print(f"--dry-run: nothing written ({n} field changes, {nc} corrections)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=True) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} field changes, {nc} corrections")
    return 0


if __name__ == "__main__":
    sys.exit(main())

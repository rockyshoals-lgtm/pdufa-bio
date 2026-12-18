# -*- coding: utf-8 -*-
"""apply_1211e_clls_lasmecel_stopped.py -- a passed-window readout the site called "no topline" though the sponsor
had stopped the program, read by hand and red-teamed 2026-12-11.

readout_clls_2026-06-15  Cellectis lasme-cel (UCART22), BALLI-01 Phase 1/2 (NCT04150497, registry primary completion
    2026-09-16). Cellectis presented final Phase 1 BALLI-01 results on June 11, 2026 (EHA), and on September 14, 2026
    said: "Cellectis will therefore exit the development of lasme-cel and eti-cel". The row said "No topline found as
    of 2026-12-10". It now says "Stopped per company 2026-09-14" with the June results named in its note.

Hand-reviewed, so the daily resolver keeps it. Idempotent. Facts only, not investment advice. Dates are the
sponsor's calendar dates as printed (ET; RULE 1).

    python apply_1211e_clls_lasmecel_stopped.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-11"
RID = "readout_clls_2026-06-15"
URL = "https://www.cellectis.com/en/press/cellectis-announces-strategic-transformation-to-in-vivo-gene-editing-company/"
WAS = ("Cellectis's BALLI-01 study of lasme-cel (UCART22) in B-cell acute lymphoblastic leukemia (NCT04150497) was listed "
       "as a passed readout window with no topline found as of December 10, 2026.")
NOW = ("Cellectis presented final Phase 1 BALLI-01 results on June 11, 2026 and said on September 14, 2026 that it will "
       "exit lasme-cel development while seeking a partner. The row now shows that.")
SRC = "Cellectis press releases, Jun 11, 2026 and Sep 14, 2026"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    row = {r["id"]: r for r in rows}.get(RID)
    if not row:
        print(f"{RID}: not in dataset, nothing to do")
        return 0
    d = row.setdefault("_d", {})
    if str((d.get("nct_id") or {}).get("nct") or "").upper() != "NCT04150497":
        print(f"{RID}: row trial is not NCT04150497, skipped")
        return 0
    prev = d.get("resolution") or {}
    if prev.get("reviewed") and prev.get("reviewed") != DAY:
        print(f"{RID}: already hand-reviewed {prev['reviewed']}, left as is")
        return 0
    d["resolution"] = {"state": "company_stopped", "date": "2026-09-14", "url": URL,
                       "quote": "Cellectis will therefore exit the development of lasme-cel and eti-cel",
                       "note": "Final Phase 1 BALLI-01 results were presented June 11, 2026 (company release, EHA 2026). Cellectis said "
                               "it is seeking strategic partners for lasme-cel.",
                       "checked": DAY, "reviewed": DAY}
    corr = json.load(io.open(CORR, encoding="utf-8"))
    if (DAY, "/ticker/CLLS", WAS) not in {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}:
        corr["entries"].append({"date": DAY, "page": "/ticker/CLLS", "was": WAS, "now": NOW, "source": SRC})
    print(f"{RID}: company_stopped 2026-09-14")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

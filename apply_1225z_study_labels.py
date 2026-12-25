# -*- coding: utf-8 -*-
"""OMW 2026-12-25: four 2020-2021 run-up study research rows named the wrong drug for the FDA action they record.

Each row's own source is the Orange Book application, and the Orange Book (products.txt, as of 2026-12-22) names
another product for that application and day:

  ABBV-2020-05-29, NBIX-2020-05-29  "ORILISSA (Elagolix)"   N213388 is ORIAHNN (elagolix, estradiol and
                                    norethindrone acetate), approved May 29, 2020 (Orilissa is N210450, 2018)
  ESPR-2020-02-26  "NEXLETOL (bempedoic acid) / Ezetimibe"   N211617 is NEXLIZET (bempedoic acid and ezetimibe),
                                    approved Feb 26, 2020 (Nexletol is the Feb 21, 2020 row)
  GSK-2021-01-21   "JULUCA (dolutegravir and rilpivirine)"   N212888 is CABENUVA (cabotegravir and rilpivirine),
                                    approved Jan 21, 2021 (Juluca was approved in 2017)

Dates, outcomes and prices are unchanged: each row's date and approval are right, only the drug's name was wrong.
The names are in pdufa_runup_bifrost_v2.csv (asset) and runup_study_research_sources.json (drug); no published page
lists them. Found by matching every in-study research row that cites the Orange Book against products.txt
(191 rows; these four were the only brand mismatches that were not a generic name or code for the same product).
Idempotent. Facts only, not investment advice.
"""
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
SRCF = os.path.join(HERE, "runup_study_research_sources.json")
FIX = {
    ("ABBV", "2020-05-29"): ("ORILISSA (Elagolix)", "ORIAHNN (elagolix, estradiol and norethindrone acetate)"),
    ("NBIX", "2020-05-29"): ("ORILISSA (Elagolix)", "ORIAHNN (elagolix, estradiol and norethindrone acetate)"),
    ("ESPR", "2020-02-26"): ("NEXLETOL (bempedoic acid) / Ezetimibe", "NEXLIZET (bempedoic acid and ezetimibe)"),
    ("GSK", "2021-01-21"): ("JULUCA (dolutegravir and rilpivirine)", "CABENUVA (cabotegravir and rilpivirine)"),
}


def main():
    raw = io.open(CSVF, encoding="utf-8-sig", newline="").read()
    bom = io.open(CSVF, "rb").read(3) == b"\xef\xbb\xbf"
    rows = list(csv.DictReader(io.StringIO(raw)))
    cols = list(rows[0].keys())
    nl = "\r\n" if "\r\n" in raw[:5000] else "\n"
    nc = 0
    for r in rows:
        f = FIX.get((r["ticker"], r["pdufa_date"][:10]))
        if f and r["asset"] == f[0]:
            r["asset"] = f[1]
            nc += 1
    if nc:
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=cols, lineterminator=nl)
        w.writeheader()
        w.writerows(rows)
        io.open(CSVF, "w", encoding="utf-8-sig" if bom else "utf-8", newline="").write(out.getvalue())
    sraw = io.open(SRCF, encoding="utf-8").read()
    src = json.loads(sraw)
    ns = 0
    for (t, d), (old, new) in FIX.items():
        e = src["rows"].get(f"{t}-{d}")
        if e and e.get("drug") == old:
            e["drug"] = new
            ns += 1
    if ns:
        io.open(SRCF, "w", encoding="utf-8", newline="").write(
            json.dumps(src, indent=1, ensure_ascii=sraw.isascii()) + ("\n" if sraw.endswith("\n") else ""))
    print(f"done: {nc} study row(s), {ns} source record(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

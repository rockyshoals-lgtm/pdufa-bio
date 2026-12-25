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

Two more research rows leave the study (in_study false), each read at its source on Dec 25:

  MRK-2024-06-26   Ohtuvayre (ensifentrine) is Verona Pharma's drug; Merck completed its acquisition of Verona only on
                   October 7, 2025 (Merck release), so it was not a party to the product at the June 26, 2024 approval
  JAGX-2021-12-21  Canalevia-CA1 is a veterinary drug for dogs (application 141-552), conditionally approved under the
                   animal drug rules, which carry no PDUFA goal date

curate_runup_study.py moves both rows to runup_study_excluded.csv on the next rebuild and runup_study_stats.py
recomputes: 1,173 -> 1,171 events; on /runup-by-year 2021's median 120-day run-up +2.4% -> +2.6% and 2024's
+11.4% -> +10.9%; the all-years medians are unchanged. One /corrections entry records it.

Two in-study rows cited secondary reports; they now cite primary records: IBRX-2023-05-11 the FDA's own complete
response letter (BLA 761336, e-signed 05/09/2023) in place of a law firm's notice, and BYSI-2021-12-01 BeyondSpring's
own December 1, 2021 release in place of a news story.

For the four relabelled rows, dates, outcomes and prices are unchanged: each row's date and approval are right, only the drug's name was wrong.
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


EXCLUDE = {
    "MRK-2024-06-26": {"reason": "not a party to the product then: Ohtuvayre is Verona Pharma's drug, and Merck completed "
                                 "its acquisition of Verona only on October 7, 2025",
                       "evidence": "https://www.merck.com/news/merck-completes-acquisition-of-verona-pharma/"},
    "JAGX-2021-12-21": {"reason": "not a PDUFA decision: Canalevia-CA1 is a veterinary drug for dogs (application "
                                  "141-552), conditionally approved under the animal drug rules, which have no PDUFA goal date",
                        "evidence": "https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/"
                                    "jaguar-health-announces-fda-conditional-approval-of-canalevia-ca1-crof-678953"},
}
RESOURCE = {
    "IBRX-2023-05-11": "https://www.accessdata.fda.gov/drugsatfda_docs/nda/2024/761336Orig1s000OtherActionLtrs.pdf",
    "BYSI-2021-12-01": ("https://www.biospace.com/beyondspring-pharmaceuticals-receives-complete-response-letter-from-the-"
                        "fda-for-plinabulin-new-drug-application-for-prevention-of-chemotherapy-induced-neutropenia-cin"),
}
CORR = {"page": "/runup-by-year",
        "was": ("The run-up study counted two rows that are not PDUFA decisions for the listed company: Merck on June 26, "
                "2024 (Ohtuvayre, Verona Pharma's drug, which Merck acquired only in October 2025) and Jaguar Health on "
                "December 21, 2021 (Canalevia-CA1, a veterinary drug for dogs)."),
        "now": "Both rows leave the study: 1,173 to 1,171 events. On /runup-by-year, 2021 goes from 158 to 157 events, its median 120-day run-up from +2.4% to +2.6%, its median peak from +12.9% to +13.1% and its approval rate from 86.1% to 86.0%. 2024 goes from 183 to 182 events, its median 120-day run-up from +11.4% to +10.9%, its median peak from +20.5% to +20.6%, its median T+5 move from +0.1% to +0.2% and its approval rate from 90.2% to 90.1% (also on /fda-approval-rate). The study's approvals go from 1,014 to 1,012 and T-120 coverage from 1,136 to 1,134. In the figures by company size, held from view while sizes are re-measured, nano-caps go from n=32 to 31 (median run-up -7.3% to -7.0%, median decision-day move 9.3% to 9.1%) and large-caps from n=666 to 665 (+4.4% to +4.3%). The method note's re-checked 2020 to 2024 events go from 778 to 776, /ticker/MRK's study count from 65 to 64, and /ticker/JAGX loses its run-up block. The all-years medians are unchanged.",
        "source": ("Merck release, October 7, 2025 (completion of the Verona Pharma acquisition); Jaguar Health release, "
                   "December 21, 2021 (conditional approval of Canalevia-CA1 for dogs, application 141-552)")}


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
    sraw = io.open(SRCF, encoding="utf-8").read()
    src = json.loads(sraw)
    nx = 0
    for k, e in EXCLUDE.items():
        row = src["rows"][k]
        if row.get("in_study"):
            row.update({"in_study": False, "reason": e["reason"], "evidence": e["evidence"], "checked": "2026-12-25"})
            nx += 1
    for k, u in RESOURCE.items():
        row = src["rows"][k]
        if row.get("source") != u:
            row["source"] = u
            row["checked"] = "2026-12-25"
            nx += 1
    if nx:
        io.open(SRCF, "w", encoding="utf-8", newline="").write(
            json.dumps(src, indent=1, ensure_ascii=sraw.isascii()) + ("\n" if sraw.endswith("\n") else ""))
    cp = os.path.join(HERE, "_corrections.json")
    craw = io.open(cp, encoding="utf-8").read()
    cor = json.loads(craw)
    nk = 0
    if not any(x.get("page") == CORR["page"] and x.get("was") == CORR["was"] for x in cor["entries"]):
        cor["entries"].append(dict(date="2026-12-25", **CORR))
        io.open(cp, "w", encoding="utf-8", newline="").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        nk = 1
    print(f"done: {nc} study row(s), {ns} source record(s), {nx} exclusion/source change(s), {nk} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

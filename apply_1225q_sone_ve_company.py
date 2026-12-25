# -*- coding: utf-8 -*-
"""apply_1225q_sone_ve_company.py -- sonesitatug vedotin is named as AstraZeneca's, as its release names it.

OMW 2026-12-25. The two sonesitatug vedotin (Sone-Ve) rows carried the ticker-wide label "AstraZeneca/Alexion".
AstraZeneca's release of November 19, 2026 (BLA accepted, Priority Review) names AstraZeneca as the company; Alexion,
AstraZeneca's rare-disease unit, is not named. Both rows (pdufa_azn_2027-06-30_sone-ve and the CLARITY-PanTumour01
readout row) now say "AstraZeneca", and the write-once event page /pdufa/AZN-sonesitatug-vedotin-clarity-gastric01
says so in its summary line, key facts and FAQ. Pages built from the dataset follow on the next rebuild. Idempotent.
Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
PAGE = os.path.join(SITE, "pdufa", "AZN-sonesitatug-vedotin-clarity-gastric01", "index.html")
ROWS = ("pdufa_azn_2027-06-30_sone-ve", "readout_azn_2027-06-30-sonesitatu")


def span(src, rid):
    i = src.index(f'"id": "{rid}"')
    j = src.find('"id": "', i + 8)
    return i, (j if j != -1 else len(src))


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    for rid in ROWS:
        i, j = span(src, rid)
        row = src[i:j]
        if '"company": "AstraZeneca/Alexion"' in row:
            row = row.replace('"company": "AstraZeneca/Alexion"', '"company": "AstraZeneca"', 1)
            src = src[:i] + row + src[j:]
            print(f"  + {rid}: company AstraZeneca")
    json.loads(src[src.index("["):src.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(src)
    doc = io.open(PAGE, encoding="utf-8").read()
    new = doc.replace("AstraZeneca/Alexion&#x27;s", "AstraZeneca&#x27;s").replace("AstraZeneca/Alexion's", "AstraZeneca's")
    new = new.replace("AstraZeneca/Alexion", "AstraZeneca")
    if new != doc:
        io.open(PAGE, "w", encoding="utf-8", newline="").write(new)
        print(f"  + event page: {doc.count('AstraZeneca/Alexion')} mention(s) now AstraZeneca")
    return 0


if __name__ == "__main__":
    sys.exit(main())

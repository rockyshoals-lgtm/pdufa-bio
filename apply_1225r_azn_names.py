# -*- coding: utf-8 -*-
"""apply_1225r_azn_names.py -- each AstraZeneca row named as its own release or FDA letter names the company.

OMW 2026-12-25. Every AZN row carried the ticker-wide label "AstraZeneca/Alexion". Alexion is AstraZeneca's
rare-disease unit; only one AZN row is an Alexion product:
- pdufa_azn_2026-12-31, Ultomiris (ravulizumab) IgA nephropathy: AstraZeneca's 6-K of 22 October 2026 says "Alexion,
  AstraZeneca Rare Disease's Ultomiris (ravulizumab) has been approved in the US"; Drugs@FDA lists the BLA 761108
  holder as Alexion. The row now says "Alexion, AstraZeneca Rare Disease".
- The other 33 rows (Truqap NDA 218197, whose holder is AstraZeneca; the Orpathys + Tagrisso NDA, AstraZeneca release
  of 30 November 2026; 30 readout rows from AstraZeneca's own 9M/Q3 2026 results appendix and presentation, its
  ASH 2026 release of December 2026 and its LAVENDER release of 22 December 2026) name AstraZeneca and not Alexion:
  "AstraZeneca". (Sonesitatug vedotin's two rows: apply_1225q_sone_ve_company.py.)
The ticker-level AZN name in _earnings_dates.json and _sponsor_feeds.json, the LAVENDER readout summary in
readout_reported_manual.json, the write-once Orpathys event page and the Calquence decision page (whose description
rewrite_decision_snippets.py re-reads as the company) follow. Pages built from the dataset follow on the next rebuild.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
OLD = "AstraZeneca/Alexion"
ALEXION = {"pdufa_azn_2026-12-31": "Alexion, AstraZeneca Rare Disease"}
PAGES = [os.path.join(SITE, "pdufa", "AZN-orpathys-tagrisso-saffron", "index.html"),
         os.path.join(SITE, "fda-decision", "AZN-2026-02-20", "index.html")]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    n = 0
    for m in list(re.finditer(r'"id": "([^"]+)"', src))[::-1]:
        rid = m.group(1)
        j = src.find('"id": "', m.end())
        j = j if j != -1 else len(src)
        row = src[m.start():j]
        key = f'"company": "{OLD}"'
        if key in row:
            row = row.replace(key, '"company": ' + json.dumps(ALEXION.get(rid, "AstraZeneca")), 1)
            src = src[:m.start()] + row + src[j:]
            n += 1
    src = src.replace(f'"review": "{OLD} reported this readout', '"review": "AstraZeneca reported this readout')
    json.loads(src[src.index("["):src.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(src)
    print(f"  + dataset: {n} AZN row(s) renamed")
    for name in ("_earnings_dates.json", "_sponsor_feeds.json", "readout_reported_manual.json"):
        p = os.path.join(HERE, name)
        raw = io.open(p, encoding="utf-8").read()
        new = raw.replace(f'"name": "{OLD}"', '"name": "AstraZeneca"').replace(
            f'"company": "{OLD}"', '"company": "AstraZeneca"').replace(f"{OLD} reported this readout",
                                                                      "AstraZeneca reported this readout")
        if new != raw:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            print(f"  + {name}")
    for p in PAGES:
        doc = io.open(p, encoding="utf-8").read()
        new = doc.replace(OLD, "AstraZeneca")
        if new != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            print(f"  + {os.path.relpath(p, SITE)}: {doc.count(OLD)} mention(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

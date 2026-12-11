# -*- coding: utf-8 -*-
"""apply_1211g_ack_openfda_leads.py -- the last two openFDA drug-page leads held since 2026-11-27, read at openFDA.

Read 2026-12-11 ~13:25 UTC (05:25 Pacific; RULE 1) from openFDA drugsfda (meta.last_updated 2026-12-08):
  * cabotegravir, openfda:20261116: efficacy supplements approved 2026-11-16 on ViiV's marketed products:
    VOCABRIA NDA212887 SUPPL-12, CABENUVA NDA212888 SUPPL-18, APRETUDE NDA215499 SUPPL-10 (all AP, class Efficacy).
    The /drug/cabotegravir page tracks GSK's CUATRO Phase 3 readout (end of 2027), not these supplements.
  * phenylephrine-hydrochloride, openfda:20261116: NDA215783 ORIG-1 AP 2026-11-16, Type 5 (new formulation or new
    manufacturer), sponsor INFORLIFE, phenylephrine hydrochloride in 0.9% sodium chloride, intravenous. The page's
    record is Amneal's NDA 218345 (CRL April 2, 2025); openFDA returns no record for NDA218345, so it is not approved.
Facts only; not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "_drug_watch_ack.json")
DAY = "2026-12-11"
NEW = [
    {"slug": "cabotegravir", "source": "openfda:20261116", "acked": DAY,
     "reason": ("Efficacy supplements approved 2026-11-16 on ViiV's marketed cabotegravir products: VOCABRIA NDA212887 "
                "SUPPL-12, CABENUVA NDA212888 SUPPL-18 and APRETUDE NDA215499 SUPPL-10 (openFDA read 2026-12-11). Our "
                "page tracks GSK's CUATRO Phase 3 readout (end of 2027), not these supplements. Verified non-event for "
                "our tracked catalysts.")},
    {"slug": "phenylephrine-hydrochloride", "source": "openfda:20261116", "acked": DAY,
     "reason": ("Not this page's application: openFDA's AP 2026-11-16 ORIG-1 (Type 5, new formulation or new "
                "manufacturer) is NDA215783, INFORLIFE's phenylephrine hydrochloride in 0.9% sodium chloride for "
                "intravenous use (openFDA read 2026-12-11). Our page records Amneal's NDA 218345 (Complete Response "
                "Letter April 2, 2025); openFDA returns no record for NDA218345.")},
]
src = io.open(P, encoding="utf-8").read()
a = json.loads(src)
have = {(x["slug"], x["source"]) for x in a["acks"]}
for n in NEW:
    if (n["slug"], n["source"]) not in have:
        a["acks"].append(n)
        print("  acked", n["slug"], n["source"])
asc = src.isascii()
io.open(P, "w", encoding="utf-8").write(json.dumps(a, indent=1, ensure_ascii=asc) + "\n")

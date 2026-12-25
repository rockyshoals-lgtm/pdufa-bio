# -*- coding: utf-8 -*-
"""apply_1225d_prior_crl.py -- five dated resubmission rows name the complete response letter they answer.

Each pairing is the same application on the site's own decision page (the letter's date as that page states it):
  pdufa_uncy_2027-03-25          Unicycive OLC            -> /fda-decision/UNCY-2026-06-30 (letter June 29, 2026)
  pdufa_cort_2027-03-17_grace    Corcept relacorilant     -> /fda-decision/CORT-2025-12-31 (letter December 30, 2025)
  Aquestive Anaphylm (2027-03-16) -> /fda-decision/AQST-2026-02-02 (letter January 30, 2026, per the FDA letter itself)
  Atara tab-cel (2027-03-31)      -> /fda-decision/ATRA-2026-01-12 (letter January 9, 2026; the newer of its two)
  Biohaven VYGLXIA (2027-03-31)   -> /fda-decision/BHVN-2025-11-04 (letter November 4, 2025)
Regeneron's Ordspono row is left out: its release does not say which earlier letter the resubmission answers.
The dataset is edited in place (a "prior_crl" key added first in the row's own _d), never re-serialised. Idempotent.
"""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ADD = {  # (ticker, name prefix) -> (letter date, page)
    ("UNCY", "Oxylanthanum"): ("2026-06-29", "/fda-decision/UNCY-2026-06-30"),
    ("CORT", "Relacorilant - (GRACE"): ("2025-12-30", "/fda-decision/CORT-2025-12-31"),
    ("AQST", "Anaphylm"): ("2026-01-30", "/fda-decision/AQST-2026-02-02"),
    ("ATRA", "Tabelecleucel"): ("2026-01-09", "/fda-decision/ATRA-2026-01-12"),
    ("BHVN", "VYGLXIA"): ("2025-11-04", "/fda-decision/BHVN-2025-11-04"),
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    for (t, pre), (day, page) in ADD.items():
        hit = [r for r in rows if r.get("t") == t and r.get("type") == "PDUFA" and r.get("st") in ("Upcoming", "Under review")
               and str(r.get("name") or "").startswith(pre)]
        assert len(hit) == 1, (t, pre, len(hit))
        r = hit[0]
        if (r.get("_d") or {}).get("prior_crl"):
            print(f"  = {r['id']}: already linked")
            continue
        i = src.index(f'"id": "{r["id"]}"')
        end = src.find('"id": "', i + 8)
        j = src.index('"_d": {', i)
        assert end == -1 or j < end, r["id"]  # the row's own _d, never the next row's
        k = src.index("\n", j)
        indent = re.match(r"\s*", src[k + 1:]).group(0)
        src = src[:k + 1] + f'{indent}"prior_crl": {json.dumps({"date": day, "page": page})},\n' + src[k + 1:]
        print(f"  + {r['id']}: prior_crl {day} {page}")
    json.loads(src[src.index("["):src.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(src)


if __name__ == "__main__":
    main()

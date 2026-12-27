# -*- coding: utf-8 -*-
"""apply_1226j_prax_dec15.py -- Praxis ulixacaltamide: the January 29, 2027 action date from Praxis's newest SEC
filing, and Praxis's own words on postmarketing requirements.

The row cited only the August 6, 2026 8-K (EX-99.1). Praxis's 8-K dated December 21, 2026 (Item 7.01) says: "The FDA
target action date remains January 29, 2027." and "The Company has completed negotiations with FDA regarding
postmarketing requirements and commitments for ulixacaltamide HCl in relation to the NDA for Essential Tremor."
Its release of December 15, 2026 (GlobeNewswire, BOSTON, 18:00 ET) also said: "Ulixacaltamide HCl NDA continues to
progress as expected with a January 29, 2027 action date."

The date is unchanged. The December 21 8-K becomes the row's source; the December 15 release and the August 6 8-K are
kept as prior sources, and the August 8-K stays as evidence_source_url (the application type and indication quotes
come from it, so verified_at, the day those were last read, is left as it was). The postmarketing sentence goes on
/pdufa/PRAX-ulixacaltamide as a sponsor note (sponsor_caveat), in Praxis's words, linked to the 8-K.

Red team (upkeep, PR 994): the first version of this script missed the December 21 8-K and said no Praxis source for
the postmarketing statement existed. That was wrong and never went live.

Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "pdufa_prax_2027-01-29"
K8 = "https://www.sec.gov/Archives/edgar/data/1689548/000168954826000101/prax-20261221.htm"
K8_DATE_Q = "The FDA target action date remains January 29, 2027."
K8_PMR_Q = ("The Company has completed negotiations with FDA regarding postmarketing requirements and commitments "
            "for ulixacaltamide HCl in relation to the NDA for Essential Tremor.")
GNW = ("https://www.globenewswire.com/news-release/2026/12/15/3422233/0/en/"
       "praxis-precision-medicines-provides-regulatory-and-clinical-update.html")
GNW_Q = "Ulixacaltamide HCl NDA continues to progress as expected with a January 29, 2027 action date."


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next(x for x in rows if x["id"] == RID)
    d = r["_d"]
    if d.get("source_url") == K8:
        print("already re-sourced")
        return 0
    assert r["d"] == "2027-01-29" and r.get("dp") == "day"
    d["prior_sources"] = [
        {"source": "Praxis release, December 15, 2026 (GlobeNewswire)", "source_url": GNW, "source_quote": GNW_Q},
        {"source": d.get("source"), "source_url": d.get("source_url"), "source_quote": d.get("source_quote")},
    ]
    d["evidence_source_url"] = d.get("source_url")   # app_type_quote and indication_quote come from the Aug 6 8-K
    d["source"] = "Praxis 8-K (Item 7.01), December 21, 2026"
    d["source_url"] = K8
    d["source_quote"] = K8_DATE_Q
    d["sponsor_caveat"] = K8_PMR_Q
    d["sponsor_caveat_url"] = K8
    d["sponsor_caveat_source"] = "Praxis 8-K (Item 7.01), December 21, 2026"
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"  ~ {RID}: source -> Praxis 8-K Dec 21, 2026; postmarketing sentence as sponsor note; date unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())

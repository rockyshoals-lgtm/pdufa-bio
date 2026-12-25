# -*- coding: utf-8 -*-
"""apply_1225v_bhvn_adcom.py -- the FDA's Feb 8, 2027 advisory committee meeting on Biohaven's troriluzole NDA, on its pages.

Federal Register notice 2026-25515 (FDA, published Dec 15, 2026; read 2026-12-25 UTC): Peripheral and Central Nervous
System Drugs Advisory Committee, "The meeting will be held on February 8, 2027, from 8:30 a.m. to 4:00 p.m. Eastern
Time." Agenda: "The Committee will discuss new drug application (NDA) 210862 for troriluzole oral capsules, submitted
by Biohaven, Ltd., for the treatment of spinocerebellar ataxia." (Docket No. FDA-2026-N-15118). The notice says
"discuss"; it does not say the committee will vote. The row already carried the date and the time sentence
(adcom_date, adcom_source_quote) but no page showed them; the agenda sentence is added here and
inject_sponsor_caveat.py renders both, boxed as the FDA's notice, on /pdufa/BHVN, /pdufa/BHVN-vyglxia-troriluzole-sca
and the troriluzole drug page while the meeting is ahead. Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "pdufa_bhvn_2027-03-31"
FR = ("https://www.federalregister.gov/documents/2026/12/15/2026-25515/peripheral-and-central-nervous-system-drugs-"
      "advisory-committee-notice-of-meeting-establishment-of-a")
AGENDA = ("The Committee will discuss new drug application (NDA) 210862 for troriluzole oral capsules, submitted by "
          "Biohaven, Ltd., for the treatment of spinocerebellar ataxia.")


def main():
    src = io.open(P, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    d = next(x for x in rows if x["id"] == RID)["_d"]
    assert d.get("adcom_date") == "2027-02-08" and d.get("adcom_source_url") == FR, "adcom fields changed; re-verify"
    new = {"adcom_agenda_quote": AGENDA, "adcom_committee": "Peripheral and Central Nervous System Drugs Advisory Committee",
           "adcom_fr_doc": "2026-25515", "adcom_docket": "FDA-2026-N-15118", "adcom_checked": "2026-12-25"}
    if any(d.get(k) != v for k, v in new.items()):
        d.update(new)
        io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
        print(f"{RID}: advisory committee agenda added")
    else:
        print("already present")


if __name__ == "__main__":
    main()

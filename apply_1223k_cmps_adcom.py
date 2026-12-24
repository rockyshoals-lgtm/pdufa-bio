# -*- coding: utf-8 -*-
"""apply_1223k_cmps_adcom.py -- Compass's own statement that the FDA plans no advisory committee for COMP360.

Compass Pathways release, Business Wire, December 23, 2026 (the row's source, read again 2026-12-23 evening Eastern):
"In addition, as noted in the acceptance letter, the FDA has not identified any potential review issues and does not
currently plan to hold an advisory committee meeting to discuss this NDA." The page quotes only the advisory-committee
clause, verbatim, as the company's report of the FDA's letter (field sponsor_caveat_2, rendered by
inject_sponsor_caveat.py after the row's existing early-action quote). The `adcom` field follows the Clene CNM-Au8 row.
An outside audit David pasted named this; the quote was read at the release itself. Idempotent. Facts only.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "pdufa_cmps_2027-07-04"
Q = "does not currently plan to hold an advisory committee meeting to discuss this NDA"
SRC = ("https://www.businesswire.com/news/home/20261223456848/en/Compass-Pathways-Announces-FDA-Acceptance-of-COMP360-"
       "New-Drug-Application-for-Treatment-Resistant-Depression")


def main():
    src = io.open(P, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    r = next(x for x in rows if x["id"] == RID)
    d = r["_d"]
    assert d.get("sponsor_caveat_url") == SRC, "caveat source changed; re-verify"
    new = {"sponsor_caveat_2": Q,
           "adcom": ("Per Compass's December 23, 2026 release, the FDA's acceptance letter said the FDA does not "
                     "currently plan to hold an advisory committee meeting to discuss this NDA."),
           "adcom_source_url": SRC, "adcom_source_quote": Q}
    if any(d.get(k) != v for k, v in new.items()):
        d.update(new)
        io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
        print(f"{RID}: advisory-committee statement added")
    else:
        print("already present")


if __name__ == "__main__":
    main()

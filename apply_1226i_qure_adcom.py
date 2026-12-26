# -*- coding: utf-8 -*-
"""apply_1226i_qure_adcom.py -- uniQure's own words on a planned FDA advisory committee for AMT-130, on its PDUFA page.

OMW 2026-12-26 (UTC), 2027 advisory committee pass. The Federal Register holds no 2027 notice for AMT-130, but
uniQure's release of November 2, 2026 (8-K EX-99.1), the same document that gives the May 1, 2027 PDUFA date, says:
"In its acceptance letter, the FDA stated that they are tentatively planning to discuss this application at an
Advisory Committee meeting." No date or committee has been announced. inject_sponsor_caveat.py renders the sentence
verbatim on /pdufa/QURE and the event page; the calendar tag says the meeting is tentative and undated.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "pdufa_qure_2027-05-01"
URL = "https://www.sec.gov/Archives/edgar/data/1590560/000110465926120915/tm2628699d1_ex99-1.htm"
NEW = {"sponsor_caveat": ("In its acceptance letter, the FDA stated that they are tentatively planning to discuss this "
                          "application at an Advisory Committee meeting."),
       "sponsor_caveat_source": "uniQure release (8-K EX-99.1), November 2, 2026",
       "sponsor_caveat_url": URL, "sponsor_caveat_date": "2026-11-02", "sponsor_caveat_checked": "2026-12-26",
       "sponsor_caveat_cal": "uniQure says the FDA is tentatively planning an advisory committee meeting; no date announced"}


def main():
    src = io.open(P, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    d = next(x for x in rows if x["id"] == RID)["_d"]
    assert d.get("source_url") == URL, "row source changed; re-verify"
    assert not d.get("sponsor_caveat") or d.get("sponsor_caveat") == NEW["sponsor_caveat"], "another caveat is set"
    if any(d.get(k) != v for k, v in NEW.items()):
        d.update(NEW)
        io.open(P, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
        print(f"{RID}: sponsor caveat (planned advisory committee) added")
    else:
        print("already present")


if __name__ == "__main__":
    main()

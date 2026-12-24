# -*- coding: utf-8 -*-
"""apply_1224p_acks.py -- acks two held leads that need no new page (each source re-read 2026-12-24 ~06:30 UTC).

  #850 fmp_press, pdufa_vera_2027-05-03: Vera's release of 2026-12-23 07:30 ET, "FDA Granted Priority Review for the
    TRUTAKNA (atacicept-vymj) Supplemental Biologics License Application for Full Approval". It is not a decision: it
    is the acceptance notice this row was built from ("with a Prescription Drug User Fee Act (PDUFA) target action
    date of May 3, 2027"). The row already carries it as source_url and source_quote.
  #771 edgar, pdufa_mlys_2026-12-22: exhibit 99.1 of Mineralys 8-K accession 0001933414-26-000146 (filed 2026-12-21),
    the release announcing the FDA approval of Lohypto (lorundrostat). apply_1223_acks.py acked the same filing by its
    accession and main document; this is the exhibit's own key. Published as /fda-decision/MLYS-2026-12-18.
Facts only; not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def add(fname, keys, reason=None):
    p = os.path.join(HERE, fname)
    src = io.open(p, encoding="utf-8").read()
    d = json.loads(src)
    for k in keys:
        if k not in d["acked"]:
            d["acked"].append(k)
            print("  acked", k)
        if reason and "reasons" in d:
            d["reasons"][k] = reason
    io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, indent=1, ensure_ascii=src.isascii()) + "\n")


add("_fmp_press_ack.json",
    ["pdufa_vera_2027-05-03|https://www.globenewswire.com/news-release/2026/12/23/3426687/0/en/vera-therapeutics-"
     "announces-u-s-fda-granted-priority-review-for-the-trutakna-atacicept-vymj-supplemental-biologics-license-"
     "application-for-full-approval-in-adults-with-iga-nephropa.html"],
    "Not a decision: Vera's 2026-12-23 release is the sBLA acceptance (priority review, PDUFA target action date "
    "May 3, 2027) that this row is sourced to. Acked 2026-12-24.")
add("_edgar_8k_ack.json",
    ["MLYS|edgar:https://www.sec.gov/Archives/edgar/data/1933414/000193341426000146/mlys202612178kex991.htm"],
    "Published: exhibit 99.1 of the 8-K acked on 2026-12-23 (accession 0001933414-26-000146); the approval of Lohypto "
    "(lorundrostat) is /fda-decision/MLYS-2026-12-18. Acked 2026-12-24.")
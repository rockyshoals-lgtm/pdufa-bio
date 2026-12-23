# -*- coding: utf-8 -*-
"""apply_1223_acks.py -- acks two held leads whose decisions are already published (read 2026-12-23 ~05:45 UTC).

  #798 fda_drugs_feed, pdufa_gild_2026-12-23: the FDA Cancer Approvals notice "FDA grants accelerated approval to
    anitocabtagene autoleucel for relapsed or refractory multiple myeloma". Its body reads "On December 21, 2026"; the
    feed's 2026-12-18 is the page's metadata date. This notice is the source of /fda-decision/GILD-2026-12-21 (PR 799).
  #772 edgar, pdufa_mlys_2026-12-22: Mineralys 8-K, accession 0001933414-26-000146 (filed 2026-12-21), Items 7.01 and
    8.01 announce the FDA approval of Lohypto (lorundrostat). Published from the FDA's Novel Drug Approvals list (no. 61,
    approved 2026-12-18) as /fda-decision/MLYS-2026-12-18 by the Dec 21 rebuild.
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
    io.open(p, "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=src.isascii()) + "\n")


add("_fda_drugs_feed_ack.json",
    ["pdufa_gild_2026-12-23|http://www.fda.gov/drugs/cancer-approvals/fda-grants-accelerated-approval-anitocabtagene-"
     "autoleucel-relapsed-or-refractory-multiple-myeloma"],
    "Published: this FDA notice (body: approved December 21, 2026; the feed's 2026-12-18 is page metadata) is the "
    "source of /fda-decision/GILD-2026-12-21. Acked 2026-12-23.")
add("_edgar_8k_ack.json",
    ["pdufa_mlys_2026-12-22|0001933414-26-000146",
     "MLYS|edgar:https://www.sec.gov/Archives/edgar/data/1933414/000193341426000146/mlys-20261217.htm"])

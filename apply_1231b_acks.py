# -*- coding: utf-8 -*-
"""apply_1231b_acks.py -- acks the ARQT 8-K lead held since 2026-12-25 (filing re-read 2026-12-31 ~03:00 UTC).
  edgar_8k, pdufa_arqt_2027-02-23: Arcutis 8-K accession 0001628280-26-080962 (filed 2026-12-22), Item 8.01, on
    patent litigation with Padagis over generic ZORYVE cream 0.15% and 0.3% (a new complaint asserting 17 patents;
    the 30-month stay on Padagis's ANDA extended while the earlier case is stayed). It does not mention the sNDA for
    ZORYVE cream 0.05% in infants or its February 23, 2027 target action date, and announces no FDA date change.
    Not an event for this row. While held, /ticker/ARQT and /pdufa/ARQT-zoryve kept a stale "next FDA decision" line.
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


add("_edgar_8k_ack.json", ["pdufa_arqt_2027-02-23|0001628280-26-080962"],
    "Not an event for this row: Arcutis's 2026-12-22 8-K (Item 8.01) is Padagis patent litigation over ZORYVE cream "
    "0.15% and 0.3%; it does not mention the 0.05% infant sNDA or its February 23, 2027 target action date. "
    "Acked 2026-12-31.")

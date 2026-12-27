# -*- coding: utf-8 -*-
"""apply_1227b_earnings.py -- eleven Q4 / full-year 2026 results days the companies announced themselves.

OMW 2026-12-27. Each was read on the company's own release, IR calendar or event page (or the GlobeNewswire copy on
via.ritzau.dk for Teva, the host the Novo Nordisk entry already uses); read_by_hand quotes the dating sentence. Where
the page prints no publication date, published_et is the day it was read and source_label says so (the TAK and OTSKY
precedent). Left out: Galapagos/Lakefront (the company now trades as LKFT; the site's GLPG ticker needs checking
first) and Zealand (its events page prints no year; the year came only from a reprint).

Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
SRC = os.path.join(HERE, "catalysts_out", "earnings_q4_1227_src.json")
SKIP = {"GLPG", "ZLDPF"}


def main():
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have = {(r["ticker"], r.get("period_key"), r.get("report_date")) for r in man["releases"]}
    add = [e for e in json.load(io.open(SRC, encoding="utf-8")) if e["ticker"] not in SKIP]
    n = 0
    for e in add:
        if (e["ticker"], e.get("period_key"), e.get("report_date")) in have:
            continue
        man["releases"].append(e)
        n += 1
        print(f"  + {e['ticker']} {e['report_date']} ({e['period_key']})")
    if n:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"{n} schedule entr{'y' if n == 1 else 'ies'} added")


if __name__ == "__main__":
    main()

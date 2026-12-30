#!/usr/bin/env python3
"""apply_1230a_earnings.py -- OMW earnings currency audit, Dec 30, 2026 (Eastern). Idempotent.

Checked: the 22 companies with a report day from Dec 30, 2026 through Feb 15, 2027 (25 rows; JNJ TEVA RHHBY SNY TAK
DSNKY REGN BMY MRK PFE GSK NVO NVS BIIB SGIOY AZN CSLLY GMAB CAMRF HNSBF IPSEY OTSKY). Re-read 2026-12-30 on the
companies' own calendars: TAK Jan 28, MRK Feb 2, SNY Jan 28, GSK Feb 3, DSNKY Jan 29 (5:30-6:30 pm JST), SGIOY Feb 5
(4:30pm JST), CSLLY Feb 10, GMAB Feb 10 (after 5:00 PM CET; call 6:00 pm CET), HNSBF Feb 11, CAMRF Feb 11, OTSKY
Feb 12 (13:30 JST). All dates and times as listed. The others (JNJ, TEVA, RHHBY, REGN, BMY, PFE, BIIB, NVO, AZN, IPSEY,
NVS) rest on dated releases or filings read Dec 23-28; none is acquired, renamed or delisted. No status change.

Changes to _earnings_manual.json "names" (the display name on /earnings/<TICKER>), each with one _corrections.json
entry (date 2026-12-30):

1. names.TAK = "Takeda Pharmaceutical Company Limited" (was the feed's "Takeda Pharmaceutical Co").
   https://www.takeda.com/investors/events , the page that dates TAK's Jan 28, 2027 Q3 FY2026 results, carries
   "Copyright 1995-2026 Takeda Pharmaceutical Company Limited. All rights reserved."
2. names.OTSKY = "Otsuka Holdings Co., Ltd." (was "Otsuka Pharmaceutical"). The page that dates OTSKY's report,
   https://www.otsuka.com/en/ir/calendar/ ("February 12, 2027 13:30 JST | Announcement of FY2026 Financial Results"),
   is the IR calendar of Otsuka Holdings Co., Ltd., named in its header and copyright line. Otsuka Pharmaceutical is
   a subsidiary; the listed company that reports is Otsuka Holdings.
3. names.LLY = "Eli Lilly and Company" (was the feed's "ELI Lilly & Co"; LLY has no report day in the window, fixed
   while here). https://investor.lilly.com/node/53546 footer: "Eli Lilly and Company".
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")

NAMES = {
    "TAK": "Takeda Pharmaceutical Company Limited",
    "OTSKY": "Otsuka Holdings Co., Ltd.",
    "LLY": "Eli Lilly and Company",
}

ENTRIES = [
    {"date": "2026-12-30", "page": "/earnings/TAK",
     "was": "The TAK earnings page named the company \"Takeda Pharmaceutical Co\".",
     "now": "It names the company Takeda Pharmaceutical Company Limited, as Takeda names itself.",
     "source": "https://www.takeda.com/investors/events"},
    {"date": "2026-12-30", "page": "/earnings/OTSKY",
     "was": "The OTSKY earnings page named the company \"Otsuka Pharmaceutical\".",
     "now": "It names the company Otsuka Holdings Co., Ltd., the listed parent whose IR calendar dates the February "
            "12, 2027 results. Otsuka Pharmaceutical is its subsidiary.",
     "source": "https://www.otsuka.com/en/ir/calendar/"},
    {"date": "2026-12-30", "page": "/earnings/LLY",
     "was": "The LLY earnings page named the company \"ELI Lilly & Co\".",
     "now": "It names the company Eli Lilly and Company, as Lilly names itself.",
     "source": "https://investor.lilly.com/node/53546"},
]


def dump(path, obj, raw):
    io.open(path, "w", encoding="utf-8").write(json.dumps(obj, indent=1, ensure_ascii=False) +
                                               ("\n" if raw.endswith("\n") else ""))


def main():
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    ch = [k for k, v in NAMES.items() if m["names"].get(k) != v]
    if ch:
        for k in ch:
            m["names"][k] = NAMES[k]
        dump(MANUAL, m, raw)
        print("_earnings_manual.json names:", ", ".join(ch))
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"]) not in have]
    if add:
        c["entries"].extend(add)
        dump(CORR, c, raw)
        print(f"_corrections.json: {len(add)} entries")
    print("apply_1230a_earnings: done")


if __name__ == "__main__":
    main()

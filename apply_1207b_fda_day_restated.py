# -*- coding: utf-8 -*-
"""apply_1207b_fda_day_restated.py -- /corrections entries for event pages that kept the sponsor's announcement
day after the FDA's own record dated the action (quote audit, 2026-12-06 ET).

mark_event_pages_decided.sourced_wording() and fix_decided_event_meta now restate those pages every run; this
script only records the visible date changes. Idempotent. Facts only; not investment advice.
"""
import io
import json

TODAY = "2026-12-06"   # Eastern
DAF = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="
E = [
    ("/pdufa/TEVA-igalmi",
     "IGALMI's at-home sNDA FAQ and key facts gave November 16, 2026 (Teva's announcement day) and said the FDA's action day was not stated, until December 6, 2026.",
     "The FDA approved NDA 215390 S-003 on November 13, 2026, one day before its November 14 goal date; the page states the FDA's day.",
     f"Drugs@FDA, NDA 215390 ({DAF}215390)"),
    ("/pdufa/CYTK-aficamten",
     "MYQORZO's MAPLE-HCM sNDA FAQ, key facts and description gave November 16, 2026 (Cytokinetics' announcement day) and said the FDA's action day was not on record, until December 6, 2026.",
     "The FDA approved NDA 219083 S-002 on November 13, 2026, one day before its November 14 goal date; the page states the FDA's day.",
     f"Drugs@FDA, NDA 219083 ({DAF}219083)"),
    ("/pdufa/CAPR-deramiocel",
     "The deramiocel FAQ, key facts and description said the Complete Response Letter's own date was not public, until December 6, 2026.",
     "The FDA's Complete Response Letter on BLA 125842 is dated November 20, 2026; the page states it.",
     "FDA Complete Response Letter, BLA 125842, November 20, 2026 (https://download.open.fda.gov/crl/CRL_BLA125842_20261120.pdf)"),
    ("/pdufa/TLX-tlx101-px",
     "The Pixclara page's FAQ and key facts gave September 14, 2026 (Telix's announcement day) as the approval day, until December 6, 2026.",
     "The FDA approved NDA 218592 on September 11, 2026, its goal date; the page states the FDA's day.",
     f"Drugs@FDA, NDA 218592 ({DAF}218592)"),
    ("/pdufa/BTAI",
     "The IGALMI at-home sNDA page (BTAI) gave November 16, 2026 (Teva's announcement day) as the approval day and said the FDA's action day was not stated, until December 6, 2026.",
     "The FDA approved NDA 215390 S-003 on November 13, 2026, one day before its November 14 goal date; the page states the FDA's day.",
     f"Drugs@FDA, NDA 215390 ({DAF}215390)"),
    ("/pdufa/TLX",
     "The TLX page gave September 14, 2026 (Telix's announcement day) as Pixclara's approval day and said the FDA's action day was not stated, until December 6, 2026.",
     "The FDA approved NDA 218592 on September 11, 2026, its goal date; the page states the FDA's day.",
     f"Drugs@FDA, NDA 218592 ({DAF}218592)"),
]
p = "_corrections.json"
cor = json.load(io.open(p, encoding="utf-8"))
for page, was, now, src in E:
    if not any(e.get("page") == page and e.get("date") == TODAY for e in cor["entries"]):
        cor["entries"].append({"date": TODAY, "page": page, "was": was, "now": now, "source": src})
io.open(p, "w", encoding="utf-8").write(json.dumps(cor, indent=1, ensure_ascii=False) + "\n")
print("apply_1207b_fda_day_restated: done")

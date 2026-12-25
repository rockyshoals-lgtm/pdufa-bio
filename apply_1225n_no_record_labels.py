# -*- coding: utf-8 -*-
"""apply_1225n_no_record_labels.py -- decision pages with no FDA record of the day say whose date it is (OMW 2026-12-25).

Read at the source 2026-12-24/25 (ET):
- INCY-2026-03-06 (Zynyz CRL in NSCLC): the only source of "February 27, 2026" is Incyte's own 8-K (Item 8.01, filed
  March 6, 2026): "On February 27, 2026, the U.S. Food and Drug Administration ("FDA") issued a Complete Response
  Letter". The letter is not in the FDA's public CRL file, and Drugs@FDA lists no action for it. The key facts now
  name Incyte's 8-K as the date's source.
- RHHBY-2025-07-18 (Columvi + GemOx CRL): no FDA record; its h1 gave the day as if it were the FDA's ("CRL · 2025-07-18")
  while its key facts already said the FDA's day is not in a public record. The h1 now says "announced".
- PHRRF-2025-08-11 (PharmaTher ketamine, ANDA 217858): the page gave August 11, 2025, PharmaTher's announcement (GlobeNewswire,
  09:26 ET), as the FDA's day. Drugs@FDA lists the approval on 08/07/2025 (no letter posted); PharmaTher's release says
  the FDA approved it "on August 8th, 2025". The FDA's record (Drugs@FDA) now gives the FDA day, and the page says
  PharmaTher stated August 8.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src", "fda-decision")
ARCH = os.path.join(HERE, "_fda_action_archive.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
PATCH = {
    # upkeep red team: the source row goes after "Announced", because fix_decision_h1_action_date.py's KV_PAIR reads
    # "FDA decision date" and "Announced" only as neighbours; a row between them left the rebuild with the 8-K's day.
    "INCY-2026-03-06": [('<div class="kv"><span>Announced</span><b>2026-03-06</b></div>',
                         '<div class="kv"><span>Announced</span><b>2026-03-06</b></div>'
                         '<div class="kv"><span>Source of that date</span><b>Incyte&#x27;s 8-K of March 6, 2026; the letter '
                         'is not in a public FDA record</b></div>')],
    # upkeep red team (test_decision_dates_agree): the title took the letter's day while key facts had only the company's
    # "CRL received" row; the FDA's own released CRL (CRL_NDA219870_20260130.pdf) is dated Jan 30, so that row becomes
    # the FDA decision date and the rebuild's h1 pass gives "2026-01-30 (announced 2026-02-02)".
    "AQST-2026-02-02": [('<div class="kv"><span>CRL received (company)</span><b>2026-01-30</b></div>',
                         '<div class="kv"><span>FDA decision date</span><b>2026-01-30</b></div>'),
                        ('<span class="g">CRL</span> · 2026-02-02</h1>',
                         '<span class="g">CRL</span> · 2026-01-30 (announced 2026-02-02)</h1>')],
    "RHHBY-2025-07-18": [('<span class="g">CRL</span> · 2025-07-18</h1>', '<span class="g">CRL</span> · announced 2025-07-18</h1>')],
    "PHRRF-2025-08-11": [('<div class="kv"><span>FDA decision date</span><b>2025-08-11</b></div>',
                          '<div class="kv"><span>FDA decision date</span><b>2025-08-07</b></div>'
                          '<div class="kv"><span>Announced</span><b>2025-08-11, 09:26 ET (PharmaTher release, which says the '
                          'FDA approved it on August 8, 2025)</b></div>'
                          '<div class="kv"><span>Holder on Drugs@FDA</span><b>Caplin (ANDA 217858)</b></div>'),
                         ('<span class="g">Approved</span> · 2025-08-11</h1>',
                          '<span class="g">Approved</span> · 2025-08-07 (announced 2025-08-11)</h1>')],
}
AQST = {"basis": "OMW 2026-12-25: FDA record read (openFDA released CRL for NDA 219870, dated January 30, 2026; Aquestive's "
                 "February 2, 2026 release says the letter was received on January 30, 2026)", "checked": DAY,
         "date": "2026-01-30", "name": "Anaphylm (dibutepinephrine) sublingual film", "oc": "CRL", "record": "NDA 219870 CRL",
         "source_url": "https://download.open.fda.gov/crl/CRL_NDA219870_20260130.pdf"}
PHRRF = {"basis": "OMW 2026-12-25: Drugs@FDA read (ANDA 217858 ORIG-1, approval 08/07/2025; no letter posted; the "
                  "sponsor's release says August 8, 2025)", "checked": DAY, "date": "2025-08-07",
         "name": "Ketamine hydrochloride injection, EQ 10 mg base/mL (ANDA)", "oc": "Approved", "record": "ANDA 217858",
         "source_url": "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=217858"}


def main():
    np_ = 0
    for slug, swaps in PATCH.items():
        p = os.path.join(SITE, slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        for a, b in swaps:
            if b not in new:
                new = new.replace(a, b, 1)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            np_ += 1
    arch = json.load(io.open(ARCH, encoding="utf-8"))
    na = 0
    for slug, rec in (("PHRRF-2025-08-11", PHRRF), ("AQST-2026-02-02", AQST)):
        if (arch.get(slug) or {}).get("date") != rec["date"]:
            arch[slug] = rec
            na += 1
    if na:
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False) + "\n")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    e = {"date": DAY, "page": "/fda-decision/PHRRF-2025-08-11",
         "was": "It gave August 11, 2025, the day PharmaTher announced the approval, as the FDA's decision date.",
         "now": ("Drugs@FDA lists the approval of ANDA 217858 on August 7, 2025 (no letter is posted); PharmaTher's release "
                 "of August 11 says August 8. The page now gives the FDA's listed day, the announcement, and PharmaTher's own date."),
         "source": "Drugs@FDA, ANDA 217858; PharmaTher release, August 11, 2025 (GlobeNewswire)"}
    nc = 0
    if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in corr["entries"]):
        corr["entries"].append(e)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
        nc = 1
    print(f"done: {np_} page(s), {na} archive record(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

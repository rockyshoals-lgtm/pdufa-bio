# -*- coding: utf-8 -*-
"""apply_1225k_unsourced_pages.py -- five decision pages that cited no source now cite one (OMW 2026-12-25).

Each was read at the source on 2026-12-24/25 (ET):
- MRK-2026-06-12 Keytruda / Keytruda Qlex with Welireg, adjuvant ccRCC: BLA 125514 S-192, signed 06/12/2026 11:18 AM
  (Keytruda Qlex BLA 761467 S-009 signed 11:34 AM, same indication). Merck release June 12, 2026, 4:10 PM EDT.
- PFE-2026-02-24 Braftovi with cetuximab and fluorouracil-based chemotherapy, BRAF V600E mCRC (BREAKWATER): NDA 210496
  S-021 (new indication) signed 02/24/2026 11:56 AM, with S-019 (traditional approval) 11:52 AM. Pfizer release Feb 24.
- PFE-2026-06-24 Ibrance with trastuzumab, with or without pertuzumab, and endocrine therapy, HR+/HER2+ (PATINA): NDA
  212436 S-012 signed 06/24/2026 10:28 AM. Pfizer release June 24, 2026.
- ABBV-2026-06-26 Skyrizi, pediatric psoriatic arthritis ages 6 and older: BLA 761105 S-045 (with 761262 S-016) signed
  06/26/2026 12:52 PM. (The pediatric plaque psoriasis syringe, S-044, was approved June 12; this page is June 26's.)
  AbbVie release June 26, 2026.
  For these four the FDA's day is the page's day; _fda_action_archive.json gets the letter, and the rebuild's injectors
  state it.
- ANIP-2026-04-08 isosorbide mononitrate tablets 10 mg and 20 mg (generic of Monoket): ANI's release (Princeton, April 8,
  2026, GlobeNewswire) says it launched "following final approval from the U.S. Food and Drug Administration (FDA)" for
  its ANDA, with no date or number. No 2026 action appears on Drugs@FDA for ANDA 075147 (the ANDA ANI's DailyMed label
  names; its last listed action is from 2000), and ANI's label was on the market from 03/27/2026. So the page keeps
  ANI's announcement and states that the FDA's day is not in a public FDA record (label_announcement_only_dates.py's
  form); its verification entry cites ANI's release.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

ARCH = os.path.join(HERE, "_fda_action_archive.json")
VER = os.path.join(HERE, "_decision_verification.json")
DAY = eastern_today().isoformat()
A = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
REC = {
    "MRK-2026-06-12": ("2026-06-12", "BLA 125514 S-192", A + "125514Orig1s192ltr.pdf",
                       "KEYTRUDA (pembrolizumab) with WELIREG (belzutifan), adjuvant clear cell renal cell carcinoma",
                       "signed 06/12/2026 11:18 AM (Keytruda Qlex BLA 761467 S-009 at 11:34 AM)"),
    "PFE-2026-02-24": ("2026-02-24", "NDA 210496 S-021", A + "210496Orig1s021ltr.pdf",
                       "BRAFTOVI (encorafenib) with cetuximab and fluorouracil-based chemotherapy, BRAF V600E mCRC",
                       "signed 02/24/2026 11:56 AM (S-019, traditional approval, 11:52 AM)"),
    "PFE-2026-06-24": ("2026-06-24", "NDA 212436 S-012", A + "212436Orig1s012ltr.pdf",
                       "IBRANCE (palbociclib) with trastuzumab, with or without pertuzumab, and endocrine therapy, HR+/HER2+",
                       "signed 06/24/2026 10:28 AM"),
    "ABBV-2026-06-26": ("2026-06-26", "BLA 761105 S-045", A + "761105Orig1s045;761262Orig1s016ltr.pdf",
                        "SKYRIZI (risankizumab-rzaa), pediatric psoriatic arthritis, ages 6 and older",
                        "signed 06/26/2026 12:52 PM"),
}
ANI = "https://investor.anipharmaceuticals.com/node/18796/pdf"


def dump_like(path, data, raw):
    for ind, asc in ((0, True), (1, True), (1, False), (2, False), (None, True)):
        s = json.dumps(json.loads(raw), indent=ind, ensure_ascii=asc)
        for nl in ("", "\n"):
            if s + nl == raw:
                io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(data, indent=ind, ensure_ascii=asc) + nl)
                return
    raise SystemExit(f"{path}: format not recognised")


def main():
    raw = io.open(ARCH, encoding="utf-8").read()
    arch = json.loads(raw)
    na = 0
    for slug, (fda, record, url, name, signed) in REC.items():
        want = {"basis": f"OMW 2026-12-25: FDA letter read ({signed})", "checked": DAY, "date": fda, "name": name,
                "oc": "Approved", "record": record, "source_url": url}
        if (arch.get(slug) or {}).get("source_url") != url:
            arch[slug] = want
            na += 1
    if na:
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    raw = io.open(VER, encoding="utf-8").read()
    ver = json.loads(raw)
    e = ver["results"].get("ANIP-2026-04-08") or {}
    nv = 0
    if (e.get("evidence") or {}).get("source_url") != ANI:
        e.update({"ticker": "ANIP", "date": "2026-04-08", "asset": "Isosorbide Mononitrate Tablet USP, 10 mg and 20 mg",
                  "claimed": "approval", "status": "verified_approved",
                  "evidence": {"kind": "primary", "source_url": ANI,
                               "source_label": "ANI Pharmaceuticals release, April 8, 2026 (GlobeNewswire)",
                               "quote": "following final approval from the U.S. Food and Drug Administration (FDA)",
                               "quote_checked": DAY, "fda_action_date": None, "announced": "2026-04-08"}})
        ver["results"]["ANIP-2026-04-08"] = e
        dump_like(VER, ver, raw)
        nv = 1
    pg = os.path.join(HERE, "pdufa_site_src", "fda-decision", "ANIP-2026-04-08", "index.html")
    doc = io.open(pg, encoding="utf-8").read()
    new = doc.replace('<div class="kv"><span>FDA decision date</span><b>2026-04-08</b></div>',
                      '<div class="kv"><span>FDA decision date</span><b>not found in a public FDA record</b></div>'
                      '<div class="kv"><span>Announced</span><b>2026-04-08</b></div>'
                      f'<div class="kv"><span>Primary source</span><b><a href="{ANI}" rel="noopener">ANI Pharmaceuticals '
                      'release, April 8, 2026 (GlobeNewswire)</a></b></div>')
    new = new.replace('<h1>ANIP <span class="g">FDA decision</span>: Apr 8, 2026</h1>',
                      '<h1>ANIP <span class="g">FDA decision</span>: announced Apr 8, 2026</h1>')
    np_ = 0
    if new != doc:
        io.open(pg, "w", encoding="utf-8").write(new)
        np_ = 1
    print(f"done: {na} archive record(s), {nv} verification entr(ies), {np_} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

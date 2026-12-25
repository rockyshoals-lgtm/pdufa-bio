# -*- coding: utf-8 -*-
"""apply_1225p_karyopharm_ch11.py -- Karyopharm's Chapter 11 case and its KPTIQ listing, stated on its pages.

OMW 2026-12-25 (read at the source 2026-12-25 UTC). Both filings read in full at SEC EDGAR:
- 8-K, date of report November 2, 2026 (filed Nov 2, accession 0001193125-26-442822): Karyopharm "has filed
  voluntary petitions under Chapter 11 of the U.S. Bankruptcy Code in the United States Bankruptcy Court for the
  Southern District of Texas", with a Restructuring Support Agreement with its existing lenders and noteholders that
  "provides for a merger between Ayrmid Ltd." and a reorganized Karyopharm; "holders of the Company's common stock
  and the Convertible Preferred Stock will not receive any payment" under the Prepackaged Plan.
- 8-K, date of report December 2, 2026 (accession 0001193125-26-487276): "On November 11, 2026, trading of the
  registrant's common stock was suspended on the Nasdaq Global Select Market"; the stock "began trading on The Pink
  Limited Market under the symbol "KPTIQ.""; "Nasdaq has not, as of the date of this report, filed a Form 25-NSE".
/ticker/KPTI already says the company is listed as KPTIQ (OTC Pink, per its Nov 17 release) and links the Nov 2
release. It now carries both filings as dated status lines (ticker_status.json). The pending XPOVIO myelofibrosis
page (/pdufa/KPTI-xpovio-myelofibrosis) gains a Listing fact and a Chapter 11 fact with the filing linked; its row
carries the listing (_d.listing). States the filings' facts only, with no comment on the stock. Idempotent.
Facts only, not investment advice.

    python apply_1225p_karyopharm_ch11.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
STATUS = os.path.join(HERE, "ticker_status.json")
PAGE = os.path.join(SITE, "pdufa", "KPTI-xpovio-myelofibrosis", "index.html")
K_NOV2 = "https://www.sec.gov/Archives/edgar/data/1503802/000119312526442822/d87273d8k.htm"
K_DEC2 = "https://www.sec.gov/Archives/edgar/data/1503802/000119312526487276/d33471d8k.htm"
ITEMS = [
    {"date": "2026-12-02",
     "text": "Karyopharm reported that trading of its common stock was suspended on the Nasdaq Global Select Market on "
             "November 11, 2026 and that the stock began trading on The Pink Limited Market under the symbol KPTIQ; "
             "Nasdaq had not yet filed the Form 25 that completes the delisting.",
     "label": "8-K", "url": K_DEC2},
    {"date": "2026-11-02",
     "text": "Karyopharm filed voluntary petitions under Chapter 11 of the U.S. Bankruptcy Code in the U.S. Bankruptcy "
             "Court for the Southern District of Texas, with a restructuring support agreement with its lenders and "
             "noteholders that provides for a merger between Ayrmid Ltd. and a reorganized Karyopharm. The filing states that "
             "holders of the company's common stock and convertible preferred stock will not receive any payment under "
             "the prepackaged plan.",
     "label": "8-K", "url": K_NOV2},
]
LISTING = "The Pink Limited Market: KPTIQ (Karyopharm 8-K, Dec 2, 2026); Nasdaq: KPTI suspended Nov 11, 2026"
KV = ('<div class="kv"><span>Listing</span><b>The Pink Limited Market: KPTIQ; trading on Nasdaq (KPTI) was suspended '
      f'November 11, 2026 (<a href="{K_DEC2}" rel="nofollow noopener">8-K, Dec 2, 2026</a>)</b></div>'
      '<div class="kv"><span>Chapter 11</span><b>Filed November 2, 2026, U.S. Bankruptcy Court for the Southern District '
      f'of Texas; the filing states that holders of the company\'s common stock will not receive any payment under the '
      f'prepackaged plan (<a href="{K_NOV2}" rel="nofollow noopener">8-K, Nov 2, 2026</a>)</b></div>')


def span(src, rid):
    i = src.index(f'"id": "{rid}"')
    j = src.find('"id": "', i + 8)
    return i, (j if j != -1 else len(src))


def main():
    raw = io.open(STATUS, encoding="utf-8").read()
    st = json.loads(raw)
    if st.get("KPTI", {}).get("items") != ITEMS:
        st["KPTI"] = {"items": ITEMS}
        io.open(STATUS, "w", encoding="utf-8", newline="").write(
            json.dumps(st, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
        print("  + ticker_status.json: KPTI, 2 lines")
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = span(src, "pdufa_kpti_2027-06-28")
    row = src[i:j]
    if '"listing"' not in row:
        m = re.search(r'\n(\s*)"indication": ', row)
        assert m, "KPTI _d"
        row = row[:m.start()] + f'\n{m.group(1)}"listing": {json.dumps(LISTING)},' + row[m.start():]
        src = src[:i] + row + src[j:]
        json.loads(src[src.index("["):src.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8").write(src)
        print("  + pdufa_kpti_2027-06-28: listing")
    doc = io.open(PAGE, encoding="utf-8").read()
    if KV not in doc:
        doc = re.sub(r'<div class="kv"><span>Listing</span><b>.*?</b></div><div class="kv"><span>Chapter 11</span><b>.*?</b></div>',
                     '', doc, flags=re.S)
        m = re.search(r'<div class="kv"><span>Company</span><b>[^<]*</b></div>', doc)
        assert m, "Company kv"
        doc = doc[:m.end()] + KV + doc[m.end():]
        io.open(PAGE, "w", encoding="utf-8", newline="").write(doc)
        print("  + /pdufa/KPTI-xpovio-myelofibrosis: Listing and Chapter 11 facts")
    return 0


if __name__ == "__main__":
    sys.exit(main())

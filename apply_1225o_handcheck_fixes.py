# -*- coding: utf-8 -*-
"""apply_1225o_handcheck_fixes.py -- what the hand check of the last 50 decision pages against their FDA letters found.

OMW 2026-12-25 (read at the source 2026-12-25 UTC, Dec 24-25 Eastern). The 50 decision pages whose FDA day openFDA's
drugsfda could not check were each read against the FDA's own letter: 47 were right as they stood. This script:

1. Retires /fda-decision/NVS-2025-06-18 (Monjuvi, filed under Novartis). The FDA letter for BLA 761163 S-013 (e-signed
   06/18/2025 02:07:53 PM, "provides for a new indication") is addressed to Incyte Corporation. Incyte announced on
   February 5, 2024 that it had acquired exclusive global rights to tafasitamab from MorphoSys, so Novartis (which
   acquired MorphoSys) was neither the applicant nor a party to the product. The approval's page is
   /fda-decision/INCY-2025-06-18. With the page gone, curate_runup_study.py drops its run-up study row on the next
   rebuild (one event fewer); the stats below are what runup_study_stats.py then gives.
2. Khondaya (NVS-2026-12-15): keeps December 14, 2026, which Drugs@FDA (BLA 761479 ORIG-1) and the FDA's Novel Drug
   Approvals for 2026 list both give, and says on the page that the FDA's approval letter is e-signed December 15, 2026
   ("12/15/2026 01:01:36 PM").
3. Cabometyx (IPSEY-2025-03-26): the US applicant on the FDA letter (NDA 208692 S-017, e-signed 03/26/2025 7:31:21 AM)
   is Exelixis; Ipsen holds "exclusive rights for the commercialization and further clinical development of
   cabozantinib outside of the U.S. and Japan" (Exelixis release, June 19, 2025). The page now says so. It stays:
   Ipsen is Exelixis's licensed partner for the drug, as Xencor is for Monjuvi.
4. GENGLYCOS (RARE-2026-08-19): the FDA letter (BL 125858/0, August 19, 2026) names the product GENGLYCOS
   (pariglasgene brecaparvovec-opnr). The row records the brand, so the title leads with it; the page's drug fact
   keeps "DTX401" and /drug/dtx401 is unchanged.
5. Ziihera (JAZZ-2026-08-25, ZYME-2026-08-25): both pages cite BLA 761416 S-002, the new-indication supplement
   (first-line HER2-positive gastroesophageal adenocarcinoma, e-signed 08/25/2026 06:57:37 AM), in place of S-003, a
   labeling supplement signed the same morning. The date is unchanged.

The dataset is edited in place, never re-serialised. Idempotent. Facts only, not investment advice.

    python apply_1225o_handcheck_fixes.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
TODAY = "2026-12-25"   # RULE 1: the Eastern date this was read

RETIRE = {
    "NVS-2025-06-18": (
        "/fda-decision/INCY-2025-06-18",
        "Filed under the wrong company. The FDA approved MONJUVI (tafasitamab) with lenalidomide and rituximab for "
        "relapsed or refractory follicular lymphoma on June 18, 2025; its letter for BLA 761163 S-013 is addressed to "
        "Incyte Corporation, which acquired exclusive global rights to tafasitamab from MorphoSys in February 2024. "
        "Novartis was not the applicant or a party to the product. The approval's page is "
        "/fda-decision/INCY-2025-06-18. The run-up study drops this row, one event fewer: the all-years median peak "
        "run-up moves from 17.26% to 17.24% (17.3% to 17.2% rounded) and the 2025 median 120-day run-up on "
        "/runup-by-year from +1.3% to +1.0%.",
        "FDA approval letter, BLA 761163 S-013, June 18, 2025 (applicant Incyte Corporation)",
        "A Novartis decision page dated 2025-06-18 listing MONJUVI (tafasitamab) as approved June 18, 2025, counted in "
        "the run-up study with Novartis's share-price move."),
}

KHON_SLUG = "NVS-2026-12-15"
KHON_LTR = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761479Orig1s000ltr.pdf"
KHON_KV = ('<div class="kv"><span>Source of that date</span><b>Drugs@FDA (BLA 761479) and the FDA\'s Novel Drug '
           'Approvals for 2026 list give December 14, 2026; the FDA\'s approval letter is e-signed December 15, 2026 '
           f'(<a href="{KHON_LTR}" rel="noopener">FDA letter</a>)</b></div>')
IPSEY_SLUG = "IPSEY-2025-03-26"
EXEL_PR = "https://www.businesswire.com/news/home/20250619250880/en/"
IPSEY_KV = ('<div class="kv"><span>US applicant</span><b>Exelixis, Inc. (FDA letter, NDA 208692 S-017); Ipsen holds '
            'Cabometyx rights outside the US and Japan (<a href="/fda-decision/EXEL-2025-03-26">Exelixis page</a>)'
            '</b></div>')
ZII_OLD = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761416Orig1s003ltr.pdf"
ZII_NEW = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761416Orig1s002ltr.pdf"
IPSEY_COR = {
    "date": TODAY,
    "page": "/fda-decision/IPSEY-2025-03-26",
    "was": "Ipsen's decision page for the March 26, 2025 Cabometyx approval (pancreatic and extra-pancreatic "
           "neuroendocrine tumors) did not say who the FDA's applicant was, so it read as Ipsen's own US application.",
    "now": "The page names Exelixis, Inc. as the US applicant on the FDA letter (NDA 208692 S-017) and Ipsen as the "
           "holder of Cabometyx rights outside the US and Japan, and links Exelixis's page for the same approval.",
    "source": "FDA approval letter, NDA 208692 S-017, e-signed 03/26/2025 7:31:21 AM (applicant Exelixis, Inc.); "
              "Exelixis release, June 19, 2025: Ipsen has \"exclusive rights for the commercialization and further "
              "clinical development of cabozantinib outside of the U.S. and Japan\" (" + EXEL_PR + ")",
}


def span(src, rid):
    i = src.index(f'"id": "{rid}"')
    j = src.find('"id": "', i + 8)
    return i, (j if j != -1 else len(src))


def dataset():
    src = io.open(DATASET, encoding="utf-8").read()
    for rid in ("pdufa_jazz_2026-08-25", "pdufa_zyme_2026-08-25"):
        i, j = span(src, rid)
        row = src[i:j]
        if ZII_OLD in row:
            row = row.replace(ZII_OLD, ZII_NEW).replace('"fda_action_record": "BLA 761416 S-003"',
                                                         '"fda_action_record": "BLA 761416 S-002"')
            assert ZII_OLD not in row and "S-002" in row, rid
            src = src[:i] + row + src[j:]
            print(f"  + {rid}: cites BLA 761416 S-002")
    i, j = span(src, "pdufa_rare_2026-08-23")
    row = src[i:j]
    if '"brand"' not in row:
        m = re.search(r'\n(\s*)"fda_action_date": "2026-08-19",\n', row)
        assert m, "RARE fda_action_date line"
        row = (row[:m.start()] + f'\n{m.group(1)}"brand": "GENGLYCOS",\n'
               f'{m.group(1)}"inn": "pariglasgene brecaparvovec-opnr",' + row[m.start():])
        src = src[:i] + row + src[j:]
        print("  + RARE: brand GENGLYCOS")
    json.loads(src[src.index("["):src.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(src)


def page_kv(slug, after_span, kv, key):
    p = os.path.join(SITE, "fda-decision", slug, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    if f"<span>{key}</span>" in doc:
        return
    m = re.search(r'<div class="kv"><span>' + re.escape(after_span) + r'</span><b>[^<]*</b></div>', doc)
    assert m, (slug, after_span)
    doc = doc[:m.end()] + kv + doc[m.end():]
    io.open(p, "w", encoding="utf-8", newline="").write(doc)
    print(f"  + {slug}: {key}")


def main():
    dataset()
    page_kv(KHON_SLUG, "FDA decision date", KHON_KV, "Source of that date")
    page_kv(IPSEY_SLUG, "Drug", IPSEY_KV, "US applicant")
    p = os.path.join(HERE, "_corrections.json")
    raw = io.open(p, encoding="utf-8").read()
    cor = json.loads(raw)
    if not any(e.get("page") == IPSEY_COR["page"] and e.get("date") == TODAY for e in cor["entries"]):
        cor["entries"].append(IPSEY_COR)
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(cor, indent=1, ensure_ascii=False) + "\n")
        print("  + /corrections: IPSEY applicant")
    import apply_1222d_retire_duplicates as M
    M.RETIRE = RETIRE
    M.TODAY = TODAY
    return M.main()


if __name__ == "__main__":
    sys.exit(main())

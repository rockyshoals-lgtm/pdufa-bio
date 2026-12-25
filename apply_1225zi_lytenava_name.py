# -*- coding: utf-8 -*-
"""apply_1225zi_lytenava_name.py -- /drug/lytenava said LYTENAVA was "not approved" (idempotent).

OMW second pass, 2026-12-25, checking the 353 drug pages that list FDA decisions against Drugs@FDA's original
approvals (2025 on): /drug/lytenava listed only the Dec 30, 2025 Complete Response Letter and answered "Has LYTENAVA
(bevacizumab-vikg) been approved by the FDA? The application tracked here was not approved". The FDA approved it on
Jul 24, 2026, and that decision sat on /drug/bevacizumab only, because its dataset row is named "bevacizumab" while
the CRL page is titled LYTENAVA.

Sources, read 2026-12-25:
  Drugs@FDA (_fda_approvals_months.json): BLA761320 ORIG-1, Lytenava, bevacizumab-vikg, Outlook Therapeutics, action
    date 2026-07-24, letter 761320Orig1s000ltr.pdf (the row's fda_action_source_url).
  Outlook Therapeutics 8-K exhibit 99.1, ISELIN, N.J., July 24, 2026: the FDA "has approved LYTENAVA\u2122
    (bevacizumab-vikg) for the treatment of neovascular age-related macular degeneration".
The row is renamed to the brand with its generic, as the CRL page names it. build_drug_pages' alias join then keeps all
three Outlook decisions on /drug/bevacizumab (now headed ONS-5010) and puts the approval on /drug/lytenava. One
/corrections entry.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
RID = "pdufa_otlk_2026-07-29"
NAME = "LYTENAVA (bevacizumab-vikg)"
REL = "https://www.sec.gov/Archives/edgar/data/0001649989/000110465926086685/tm2621316d1_ex99-1.htm"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761320Orig1s000ltr.pdf"
ENTRY = {
    "date": "2026-12-25", "page": "/drug/lytenava",
    "was": ("The page listed only the FDA's Complete Response Letter of Dec 30, 2025 and answered \u201cHas LYTENAVA "
            "(bevacizumab-vikg) been approved by the FDA? The application tracked here was not approved\u201d."),
    "now": ("The FDA approved LYTENAVA (bevacizumab-vikg) on July 24, 2026 for neovascular (wet) age-related macular "
            "degeneration. The page lists that approval after the Dec 30, 2025 letter."),
    "source": f"FDA approval letter, BLA 761320 (Drugs@FDA): {LETTER}; Outlook Therapeutics 8-K, July 24, 2026: {REL}"}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    r = next(x for x in rows if x["id"] == RID)
    assert r.get("st") == "Decided" and r.get("oc") == "Approved" and r["_d"].get("fda_action_date") == "2026-07-24"
    if r["name"] != NAME:
        r["name"] = NAME
        r["_d"]["name_fix"] = {"checked": "2026-12-25", "was": "bevacizumab",
                               "why": ("Outlook's approved product is LYTENAVA (bevacizumab-vikg), BLA 761320; the "
                                       "Dec 30, 2025 CRL page names it so, and /drug/lytenava missed the approval")}
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
        n += 1
    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    if not any(e.get("page") == "/drug/lytenava" and "July 24, 2026" in e.get("now", "") for e in cor["entries"]):
        cor["entries"].append(ENTRY)
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        n += 1
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()

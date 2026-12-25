# -*- coding: utf-8 -*-
"""apply_1225zb_faq_ld_match.py -- pages whose shown FAQ answer and FAQPage structured-data answer said different
things (search thread's audit, 2026-12-25) get one answer in both places. Idempotent. Pages are patched in place (only
the JSON-LD answer string changes); the builders now write the same text, so the rebuild keeps them equal.

- Five /pdufa/ "When is the ... PDUFA date?" answers (NVO Mim8, TLX Zircaix, IRON bitopertin, CAMRF CAM2029, ABBV
  trenibotE): the facts agreed (no goal date announced; each re-read at its source on 2026-12-25), only the closing
  caveat differed. The structured data now carries the shown words.
- /drug/datopotamab-deruxtecan: the structured data said "1L PD-L1 =50% non-squamous NSCLC" because
  build_drug_pages.py stripped "<50% ... >" as if it were a tag. It now carries the shown answer, both indications.
- Two /learn pages: the structured data said "No, it" and "Often, yes;" where the page shows "No: it" and
  "Often, yes:". The structured data now carries the shown punctuation.
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "pdufa_site_src")
CORR = os.path.join(ROOT, "_corrections.json")
DATROWAY = {
    "date": "2026-12-25", "page": "/drug/datopotamab-deruxtecan",
    "was": ("The page's structured data, which search engines and AI assistants read, answered \u201cWhat is "
            "datopotamab deruxtecan (Datroway) used for?\u201d with \u201cin clinical trials for 1L PD-L1 =50% "
            "non-squamous NSCLC\u201d: a wrong PD-L1 threshold, with one of the two trial groups missing."),
    "now": ("It gives the answer the page shows: in clinical trials for 1L PD-L1 <50% non-squamous NSCLC and 1L PD-L1 "
            ">=50% non-squamous NSCLC."),
    "source": ("AstraZeneca 9M and Q3 2026 clinical-trials appendix (TROPION-Lung07 and TROPION-Lung08): "
               "https://www.astrazeneca.com/content/dam/az/PDF/2026/9mq3/9M-and-Q3-2026-results-clinical-trials-appendix.pdf")}
OLD_TAIL = "; the sponsor's latest filing states none. Dates are company/FDA-sourced; verify against the filing."
NEW_TAIL = "; the sponsor's latest filing states none. Dates are company/FDA-sourced and can slip. Verify against primary filings."
EDITS = {
    "pdufa/NVO-mim8": [(OLD_TAIL, NEW_TAIL)],
    "pdufa/TLX-zircaix-ccrcc-imaging": [(OLD_TAIL, NEW_TAIL)],
    "pdufa/IRON-bitopertin-epp-xlp": [(OLD_TAIL, NEW_TAIL)],
    "pdufa/CAMRF-cam2029-acromegaly-resub": [(OLD_TAIL, NEW_TAIL)],
    "pdufa/ABBV-trenibote-glabellar-lines": [(OLD_TAIL, NEW_TAIL)],
    "drug/datopotamab-deruxtecan": [(
        '"text":"In our records datopotamab deruxtecan (Datroway) is in clinical trials for 1L PD-L1 =50% non-squamous NSCLC.',
        '"text":"In our records datopotamab deruxtecan (Datroway) is in clinical trials for 1L PD-L1 <50% non-squamous NSCLC; '
        '1L PD-L1 >=50% non-squamous NSCLC.')],
    "learn/priority-review-vs-standard-review": [(
        '"text":"No, it reflects the drug\'s potential importance', '"text":"No: it reflects the drug\'s potential importance')],
    "learn/what-happens-to-a-stock-on-a-pdufa-date": [(
        '"text":"Often, yes; there\'s frequently a run-up', '"text":"Often, yes: there\'s frequently a run-up')],
}


def main():
    n = 0
    for page, pairs in EDITS.items():
        p = os.path.join(SITE, page, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        for a, b in pairs:
            if a in new:
                new = new.replace(a, b)
            elif b not in new:
                print(f"WARN {page}: neither form found")
        if new != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            n += 1
    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    if not any(e.get("page") == DATROWAY["page"] and "PD-L1 =50%" in e.get("was", "") for e in cor["entries"]):
        cor["entries"].append(DATROWAY)
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        n += 1
    print(f"{n} pages patched or entries added")


if __name__ == "__main__":
    main()

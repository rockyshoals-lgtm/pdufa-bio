# -*- coding: utf-8 -*-
"""apply_1225f_pass2_quotes.py -- two quote fields that did not come from the page the row named.

Second accuracy pass, 2026-12-25 UTC (Dec 24 Eastern), every open row read at its source:
- Corcept relacorilant (pdufa_cort_2026-12-17): app_type_quote "New Drug Application for relacorilant resubmitted"
  and indication_quote "We resubmitted our New Drug Application (NDA) for relacorilant in Cushing's syndrome in June"
  are verbatim in Corcept's July 29, 2026 release (8-K exhibit 99.1), not in the December 11, 2026 extension release
  the row cites as source_url. The row now names the July 29 release as evidence_source_url (the page both quotes
  come from, as the publish gate defines it). The date, drug, NDA and indication are unchanged; both releases
  support them.
- Aquestive Libervant (pdufa_aqst_2027-03-23): app_type_quote was our own description of an FDA letter, not a quote.
  The FDA's tentative approval letter (signed 08/30/2022, to Aquestive Therapeutics) is headed "NDA 212641" "for
  Libervant (diazepam) buccal film"; the quote is now "NDA 212641" and the letter is app_type_source_url. Aquestive's
  November 3, 2026 release (the row's source) does not use the word NDA for Libervant.
The dataset is edited in place, never re-serialised. Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORT_EV = "https://www.sec.gov/Archives/edgar/data/1088856/000162828026050607/cort072926ex991pressrelease.htm"
AQST_LTR = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2022/212641Orig1s000TAltr.pdf"
AQST_OLD = ("NDA 212641 (FDA tentative approval letter to Aquestive Therapeutics for Libervant (diazepam) buccal film); "
            "release itself says only 'PDUFA goal date of March 23, 2027'")


def span(src, rid):
    i = src.index(f'"id": "{rid}"')
    j = src.find('"id": "', i + 8)
    return i, (j if j != -1 else len(src))


def main():
    sys.path.insert(0, HERE)
    from site_dates import eastern_today  # RULE 1: the Eastern date
    today = eastern_today().isoformat()
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = span(src, "pdufa_cort_2026-12-17")
    row = src[i:j]
    if '"evidence_source_url"' not in row:
        m = re.search(r'\n(\s*)"app_type_quote": "New Drug Application for relacorilant resubmitted",\n', row)
        assert m, "CORT app_type_quote line"
        row = row[:m.end()] + f'{m.group(1)}"evidence_source_url": "{CORT_EV}",\n' + row[m.end():]
        row = re.sub(r'"verified_at": "\d{4}-\d{2}-\d{2}"', f'"verified_at": "{today}"', row, count=1)
        src = src[:i] + row + src[j:]
        print("  + CORT: evidence_source_url (July 29, 2026 release)")
    i, j = span(src, "pdufa_aqst_2027-03-23")
    row = src[i:j]
    old = '"app_type_quote": ' + json.dumps(AQST_OLD)
    if old in row:
        m = re.search(r'\n(\s*)' + re.escape(old) + ',\n', row)
        assert m, "AQST app_type_quote line"
        row = (row[:m.start()] + f'\n{m.group(1)}"app_type_quote": "NDA 212641",\n'
               f'{m.group(1)}"app_type_source_url": "{AQST_LTR}",\n' + row[m.end():])
        row = re.sub(r'"verified_at": "\d{4}-\d{2}-\d{2}"', f'"verified_at": "{today}"', row, count=1)
        src = src[:i] + row + src[j:]
        print("  + AQST: app_type_quote now verbatim from the FDA letter")
    json.loads(src[src.index("["):src.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(src)
    return 0


if __name__ == "__main__":
    sys.exit(main())

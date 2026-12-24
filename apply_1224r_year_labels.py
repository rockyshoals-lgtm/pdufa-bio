# -*- coding: utf-8 -*-
"""apply_1224r_year_labels.py -- /corrections entry: drug pages printed year-only and half-year readouts as a quarter.

OMW 2026-12-24 (ET), reviewer's count. build_drug_pages.pretty() stated any row that was not day- or month-precise as the
quarter of its placeholder day, so a readout the company guided "in 2027" (stored dated 2027-12-31) read "Readout · Q4
2027", and one guided "in the first half of 2027" (dated 2027-06-30) read "Q2 2027". The reviewer counted 254 drug pages
saying "Q4 2027". build_drug_pages.py now states the year, or the half (H1 or H2), and
tests/test_drug_pages_precision_labels.py guards it; build_pdufa_ticker_index.py gets the same year fix. Ticker hubs,
/tickers and the calendar feeds already stated a year row as the year. Idempotent. Facts only.

    python apply_1224r_year_labels.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
ENTRY = {
    "page": "/drug/4d-150",
    "was": ("Drug pages showed readouts that companies had guided only to a year or a half-year as a quarter: about 254 "
            "drug pages listed a readout guided \"in 2027\" as \"Q4 2027\", and readouts guided to the first or second "
            "half of a year as Q2 or Q4. On the 4D-150 page, 4DMT's 4FRONT-2 topline, which 4DMT expects in the second "
            "half of 2027, read \"Q4 2027\"."),
    "now": ("Each drug page states the precision the company gave: the year (\"2027\"), the half (\"H1 2027\", "
            "\"H2 2027\"), or its own words for a window (\"mid 2027\", \"late 2027 or early 2028\"). A quarter is "
            "shown only where the company named the quarter."),
    "source": ("https://www.globenewswire.com/news-release/2026/11/12/3402186/0/en/4dmt-reports-third-quarter-2026-financial-"
               "results-operational-highlights-and-expected-upcoming-milestones.html"),
}


def main():
    corr = json.load(io.open(CORR, encoding="utf-8"))
    if any((e.get("page"), e.get("was")) == (ENTRY["page"], ENTRY["was"]) for e in corr["entries"]):
        print("done: 0 correction(s)")
        return 0
    if "--dry-run" in sys.argv:
        print("--dry-run: 1 correction")
        return 0
    corr["entries"].append(dict(ENTRY, date=DAY))
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print("done: 1 correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

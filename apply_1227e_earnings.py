# -*- coding: utf-8 -*-
"""apply_1227e_earnings.py -- three company-announced FY2026 results days, and Galapagos named as Lakefront.

OMW 2026-12-27 (dates Eastern; RULE 1: the companies' own calendar dates, no times stated by any of the three).

  IPSEY  2027-02-11  Ipsen 9M 2026 release (Oct 22, 2026): "Ipsen intends to publish its full-year results and
                     fourth-quarter sales on 11 February 2027."
  ZLDPF  2027-02-25  Zealand Pharma company announcement No. 56/2026 (Nov 12, 2026, 07:00 CET), financial calendar:
                     "Q4/FY 2026 | February 25, 2027". (Dec 27 batch held Zealand for want of a year; this has it.)
  GLPG   2027-02-24  Lakefront Biotherapeutics 6-K EX-99.1 (Nov 11, 2026), Corporate Calendar 2027:
                     "February 24, 2027 | Full-year results 2026".

Galapagos renamed itself Lakefront Biotherapeutics effective May 8, 2026, and its Euronext and Nasdaq ticker became
LKFT (Lakefront half-year release, Aug 10, 2026). The site's earnings page still files it under GLPG with the feed's
old name; "names" in _earnings_manual.json now names it as the company does (build_earnings_pages.add_manual), and
/corrections records the fix. Moving the ticker itself to LKFT across the site is a separate change. CSL is named
"CSL Limited" (the feed's "Csl" came from a capitals rule meant for long names).

Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-27"

LKFT_HY = ("https://www.globenewswire.com/news-release/2026/08/10/3342175/0/en/lakefront-biotherapeutics-reports-"
           "half-year-2026-financial-results-and-provides-business-update.html")
NAMES = {"GLPG": "Lakefront Biotherapeutics (formerly Galapagos)", "CSLLY": "CSL Limited"}
SHOWN = {"GLPG": "LKFT"}
LKFT_9M_GNW = ("https://www.globenewswire.com/news-release/2026/11/11/3401116/0/en/lakefront-biotherapeutics-reports-"
               "nine-months-2026-financial-results-and-provides-business-update.html")
RESULTS = [
    # Red team on #999: the feed missed both releases because they carry the Lakefront name.
    {"ticker": "GLPG", "kind": "results", "period": "Half-Year 2026", "period_key": "2026H1",
     "published_et": "2026-08-10 16:01", "site": "globenewswire.com", "stem": "Lakefront Biotherapeutics",
     "title": "Lakefront Biotherapeutics Reports Half-Year 2026 Financial Results and Provides Business Update",
     "url": LKFT_HY,
     "read_by_hand": f"{DAY}: GlobeNewswire header August 10, 2026, 16:01 ET; dateline 22.01 CET (Mechelen)."},
    {"ticker": "GLPG", "kind": "results", "period": "Nine Months 2026", "period_key": "20269M",
     "published_et": "2026-11-11 16:01", "site": "globenewswire.com", "stem": "Lakefront Biotherapeutics",
     "title": "Lakefront Biotherapeutics Reports Nine Months 2026 Financial Results and Provides Business Update",
     "url": LKFT_9M_GNW,
     "read_by_hand": f"{DAY}: GlobeNewswire header November 11, 2026, 16:01 ET; dateline 22.01 CET (Mechelen). Same text as the 6-K EX-99.1."},
]
ADD = [
    {"ticker": "IPSEY", "kind": "schedule", "period": "full-year results and fourth-quarter sales 2026",
     "period_key": "2026FY", "published_et": "2026-10-22", "report_date": "2027-02-11", "call_time": None,
     "timing": None, "timing_words": None, "site": "ipsen.com", "stem": "Ipsen",
     "title": "Ipsen: full-year 2026 results and fourth-quarter sales on 11 February 2027",
     "url": ("https://www.ipsen.com/press-release/ipsen-delivers-outstanding-sales-growth-in-the-first-nine-months-of-"
             "2026-and-further-upgrades-its-full-year-guidance-3386012/"),
     "source_label": "Ipsen's nine-month 2026 release, October 22, 2026", "source_link_text": "release",
     "read_by_hand": (f"{DAY}: Ipsen release (ipsen.com): \"Ipsen intends to publish its full-year results and "
                      "fourth-quarter sales on 11 February 2027.\" No time given.")},
    {"ticker": "ZLDPF", "kind": "schedule", "period": "Q4/FY 2026", "period_key": "2026Q4+FY",
     "published_et": "2026-11-12", "report_date": "2027-02-25", "call_time": None, "timing": None,
     "timing_words": None, "site": "via.ritzau.dk", "stem": "Zealand Pharma",
     "title": "Zealand Pharma financial calendar: Q4/FY 2026 results on February 25, 2027",
     "url": "https://via.ritzau.dk/pressemeddelelse/15284007/zealand-pharma?publisherId=90446",
     "source_label": "Zealand Pharma company announcement No. 56/2026, November 12, 2026",
     "source_link_text": "company announcement",
     "read_by_hand": (f"{DAY}: Zealand Pharma announcement No. 56/2026 (GlobeNewswire copy on via.ritzau.dk, "
                      "12.11.2026 07:00 CET), financial calendar: \"Q4/FY 2026 | February 25, 2027\". No time given.")},
    {"ticker": "GLPG", "kind": "schedule", "period": "Full-year results 2026", "period_key": "2026FY",
     "published_et": "2026-11-11", "report_date": "2027-02-24", "call_time": None, "timing": None,
     "timing_words": None, "site": "sec.gov", "stem": "Lakefront Biotherapeutics",
     "title": "Lakefront Biotherapeutics corporate calendar: full-year results 2026 on February 24, 2027",
     "url": "https://www.sec.gov/Archives/edgar/data/0001421876/000117184326007363/exh_991.htm",
     "source_label": "Lakefront Biotherapeutics 6-K exhibit 99.1, November 11, 2026",
     "source_link_text": "6-K exhibit",
     "read_by_hand": (f"{DAY}: Lakefront Biotherapeutics NV (Euronext & NASDAQ: LKFT; formerly Galapagos NV) 6-K "
                      "EX-99.1, Corporate Calendar 2027: \"February 24, 2027 | Full-year results 2026\". No time given.")},
]
CORRECTION = {
    "date": DAY, "page": "/earnings/GLPG",
    "was": ("The earnings page named the company Galapagos N.V. under ticker GLPG and gave its first-quarter 2026 "
            "results (May 6) as the latest. Galapagos renamed itself Lakefront Biotherapeutics effective May 8, 2026, "
            "its Euronext and Nasdaq ticker became LKFT, and it released half-year results on August 10, 2026 and "
            "nine-month results on November 11, 2026."),
    "now": ("The page names the company Lakefront Biotherapeutics (formerly Galapagos), shows ticker LKFT, lists the "
            "August 10 and November 11, 2026 results releases, and gives its full-year 2026 results day, February 24, "
            "2027, from the company's own calendar."),
    "source": LKFT_HY,
}


def main():
    m = json.load(io.open(MANUAL, encoding="utf-8"))
    names = m.setdefault("names", {})
    ch = 0
    for k, v in NAMES.items():
        if names.get(k) != v:
            names[k] = v
            ch += 1
    shown = m.setdefault("shown_tickers", {})
    for k, v in SHOWN.items():
        if shown.get(k) != v:
            shown[k] = v
            ch += 1
    for e in m["releases"]:     # first run wrote "2026Q4"; Zealand's own label is "Q4/FY 2026"
        if e.get("ticker") == "ZLDPF" and e.get("report_date") == "2027-02-25" and e.get("period_key") == "2026Q4":
            e["period_key"] = "2026Q4+FY"
            ch += 1
    urls = {r.get("url") for r in m["releases"]}
    for e in RESULTS:
        if e["url"] not in urls:
            m["releases"].append(e)
            ch += 1
            print(f"  + results {e['ticker']} {e['period_key']}")
    have = {(r["ticker"], r.get("period_key"), r.get("report_date")) for r in m["releases"]}
    for e in ADD:
        if (e["ticker"], e["period_key"], e["report_date"]) not in have:
            m["releases"].append(e)
            ch += 1
            print(f"  + {e['ticker']} {e['report_date']}")
    if ch:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    c = json.load(io.open(CORR, encoding="utf-8"))
    cur = next((x for x in c["entries"] if x.get("page") == CORRECTION["page"] and x.get("date") == DAY), None)
    if cur is None:
        c["entries"].append(CORRECTION)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
        print("  + correction /earnings/GLPG")
    elif cur != CORRECTION:
        cur.clear()
        cur.update(CORRECTION)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
        print("  = correction /earnings/GLPG widened")
    print(f"done: {ch} manual changes")


if __name__ == "__main__":
    main()

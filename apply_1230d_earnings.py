#!/usr/bin/env python3
"""apply_1230d_earnings.py -- OMW earnings currency audit, Dec 30, 2026 (Eastern), round d. Idempotent.

Read 2026-12-30 about 19:00-19:30 UTC (2:00-2:30 PM ET). Stored-copy times are the fetch tool's, in UTC.
Facts only; not investment advice.

1. Report days Dec 30, 2026 to Feb 28, 2027 not re-read in round a (which covered Dec 30 to Feb 15; no report day
   falls Dec 30 to Jan 25). Seven rows, each re-read on its source; date, status, name and ticker all as listed:
   IVA   Feb 18, 2027. Inventiva Q3 release (6-K exhibit), https://www.sec.gov/Archives/edgar/data/1756594/000117184326007656/exh_991.htm
         "The Company will report financial results for the full-year 2026 (as of December 31, 2026) on February 18,
         2027." Same sentence on the Ritzau copy (stored 2026-12-29 11:10 UTC). "Euronext Paris and NASDAQ: IVA".
   ALC   Feb 24, 2027. https://investor.alcon.com/news-and-events/events-and-presentations/event-details/2027/Alcons-Full-Year-2026-Earnings-Call-2027-jMxaOrqoJa/default.aspx
         "Alcon's Full-Year 2026 Earnings Call" / "02/24/2027 07:00 AM CT".
   BAYRY Feb 24, 2027. https://www.bayer.com/fr/node/46651 "Wednesday, February 24, 2027" / "FY/Q4 2026 Results /
         Annual Report" (stored copy undated by the tool).
   GLPG  Feb 24, 2027 (shown as LKFT). Lakefront Q3 release (6-K exhibit),
         https://www.sec.gov/Archives/edgar/data/0001421876/000117184326007363/exh_991.htm, Corporate Calendar 2027:
         "Full-year results 2026", February 24, 2027; "Lakefront Biotherapeutics NV", "Euronext & NASDAQ: LKFT".
   ARGX  Feb 25, 2027. argenx Q3 release, https://www.sec.gov/Archives/edgar/data/0001697862/000169786226000034/a02earningspressreleaseq3.htm
         "February 25, 2027: Full-year 2026 Financial Results and Fourth Quarter 2026 Business Update".
   UCBJY Feb 25, 2027. https://www.ucb.com/investors/financial-calendar-and-events "25 February 2027" /
         "2026 Full-Year Results" (stored 2026-12-30 12:42 UTC).
   ZLDPF Feb 25, 2027. Zealand Q3 release, https://via.ritzau.dk/pressemeddelelse/15284007/zealand-pharma?publisherId=90446
         Financial Calendar "Q4/FY 2026 | February 25, 2027" (stored 2026-12-29 22:08 UTC).
   No change to any of them.

2. ALC results rows (lead from round a): the feed's last Alcon results row was Q3 2025, so /earnings/ALC gave
   November 11, 2025 as the latest results. Four newer results releases added to _earnings_manual.json "releases",
   each read on the release Alcon furnished to the SEC on Form 6-K (headline and Geneva dateline quoted; day only,
   no release time in the documents):
   a. "Alcon Delivers Strong Fourth-Quarter 2025 Topline Growth as New Product Launches Accelerate Sales",
      "Geneva, February 24, 2026" (three and twelve months ended December 31, 2025).
      https://www.sec.gov/Archives/edgar/data/1167379/000116737926000013/q42025pressrelease.htm
   b. "New Product Launches Drive Alcon's First-Quarter 2026 Growth as Momentum from Unity and Tryptyr Builds",
      "Geneva, May 5, 2026". https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000022/q12026pressrelease.htm
   c. "New Product Launches and Strong Commercial Execution Drive Alcon's Second-Quarter 2026 Growth",
      "Geneva, August 10, 2026". https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000030/q22026pressrelease.htm
   d. "Innovation and Product Launch Momentum Drive Alcon's Third-Quarter 2026 Growth", "Geneva, November 10, 2026".
      https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000033/q32026pressrelease.htm
   The Business Wire copies are dated the same days (financialcontent.com bizwire-2026-2-24, -5-5, -8-10, -11-10), so
   the Eastern day is the Geneva day. One _corrections.json entry (date 2026-12-30, page /earnings/ALC).
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")


def alc(period, key, day, title, url, label):
    return {"ticker": "ALC", "kind": "results", "period": period, "period_key": key, "published_et": day,
            "report_date": None, "call_time": None, "timing": None, "timing_words": None, "site": "sec.gov",
            "stem": "Alcon", "title": title, "url": url,
            "source_label": f"Alcon's results release (Form 6-K exhibit), {label}", "source_link_text": "release",
            "read_by_hand": f"2026-12-30: Alcon Form 6-K exhibit, headline \"{title}\", dateline \"Geneva, {label}\". "
                            "Day only; the document gives no release time. The feed carried no row for it."}


RELEASES = [
    alc("Fourth-Quarter 2025", "2025Q4", "2026-02-24",
        "Alcon Delivers Strong Fourth-Quarter 2025 Topline Growth as New Product Launches Accelerate Sales",
        "https://www.sec.gov/Archives/edgar/data/1167379/000116737926000013/q42025pressrelease.htm",
        "February 24, 2026"),
    alc("First-Quarter 2026", "2026Q1", "2026-05-05",
        "New Product Launches Drive Alcon's First-Quarter 2026 Growth as Momentum from Unity and Tryptyr Builds",
        "https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000022/q12026pressrelease.htm",
        "May 5, 2026"),
    alc("Second-Quarter 2026", "2026Q2", "2026-08-10",
        "New Product Launches and Strong Commercial Execution Drive Alcon's Second-Quarter 2026 Growth",
        "https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000030/q22026pressrelease.htm",
        "August 10, 2026"),
    alc("Third-Quarter 2026", "2026Q3", "2026-11-10",
        "Innovation and Product Launch Momentum Drive Alcon's Third-Quarter 2026 Growth",
        "https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000033/q32026pressrelease.htm",
        "November 10, 2026"),
]

ENTRIES = [
    {"date": "2026-12-30", "page": "/earnings/ALC",
     "was": "The ALC earnings page listed Alcon's third-quarter 2025 release of November 11, 2025 as its latest "
            "results and showed no results release from 2026.",
     "now": "It lists Alcon's four later results releases, for the fourth quarter of 2025 (February 24, 2026) and the "
            "first, second and third quarters of 2026 (May 5, August 10 and November 10, 2026), each from the release "
            "Alcon furnished to the SEC on Form 6-K.",
     "source": "https://www.sec.gov/Archives/edgar/data/0001167379/000116737926000033/q32026pressrelease.htm"},
]


def dump(path, obj, raw):
    io.open(path, "w", encoding="utf-8").write(json.dumps(obj, indent=1, ensure_ascii=False) +
                                               ("\n" if raw.endswith("\n") else ""))


def main():
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    have = {(e.get("ticker"), e.get("url"), e.get("kind")) for e in m["releases"]}
    add = [e for e in RELEASES if (e["ticker"], e["url"], e["kind"]) not in have]
    if add:
        m["releases"].extend(add)
        dump(MANUAL, m, raw)
        print(f"_earnings_manual.json releases: +{len(add)} ALC results rows")
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add:
        c["entries"].extend(add)
        dump(CORR, c, raw)
        print(f"_corrections.json: {len(add)} entries")
    print("apply_1230d_earnings: done")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""apply_1226f_earnings_2027.py -- ten results days in Jan-Feb 2027 that the companies announced themselves.

OMW 2026-12-26 (UTC; read Dec 25, 2026 Eastern). The companies pdufa.bio tracks were checked for a fourth-quarter or
full-year 2026 results day that the company itself has announced: its own release, SEC filing or investor calendar.
Estimates from calendar sites never count. Ten are added to _earnings_manual.json, each in the company's own words.
Held: Zealand Pharma (Feb 25, 2027), read only on a site that reposts company announcements, while Zealand's own
calendar prints "25 Feb" with no year. Checked with nothing announced yet: LLY, ABBV, AMGN, GILD, VRTX, ALNY, NBIX,
INCY, EXEL, UTHR and others. Idempotent. Facts only, not investment advice.

    python apply_1226f_earnings_2027.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
READ = "2026-12-25"

E = [
 dict(ticker="RHHBY", period="Full Year Results of 2026", period_key="2026FY", published_et="2026-12-22",
      report_date="2027-01-28", call_time="14:00 CET (08:00 AM EST), webinar", timing="before_open",
      timing_words="prior to the opening of the Swiss Stock Exchange", site="roche.com", stem="Roche",
      title="Roche investor update: Full Year Results 2026 on January 28, 2027",
      url="https://www.roche.com/investors/updates/inv-update-2026-12-22",
      source_label="Roche's investor update of December 22, 2026", source_link_text="investor update",
      read_by_hand=("2026-12-25: roche.com investor update dated December 22, 2026: \"Roche will publish its Full Year "
                    "Results of 2026 prior to the opening of the Swiss Stock Exchange on Thursday, 28 January 2027.\"")),
 dict(ticker="SNY", period="Q4 and full-year 2026 results", period_key="2026Q4", published_et=READ,
      report_date="2027-01-28", call_time=None, timing=None, timing_words=None, site="sanofi.com", stem="Sanofi",
      title="Sanofi Q4 2026 results page: webcast January 28, 2027",
      url="https://www.sanofi.com/en/investors/financial-results-and-events/financial-results/q4-results-2026",
      source_label="Sanofi's Q4 2026 results page, read Dec 25, 2026", source_link_text="Q4 2026 results page",
      read_by_hand=("2026-12-25: sanofi.com Q4 2026 results page: the fourth-quarter and full-year 2026 results will be "
                    "reviewed during \"a live audio webcast with the financial community on January 28, 2027\". No "
                    "time is printed on that page.")),
 dict(ticker="GSK", period="full year and fourth quarter results", period_key="2026Q4", published_et=READ,
      report_date="2027-02-03", call_time=None, timing=None, timing_words=None, site="gsk.com", stem="GSK",
      title="GSK events calendar: full year and fourth quarter results on February 3, 2027",
      url="https://www.gsk.com/en-gb/investors/events-calendar",
      source_label="GSK's investor events calendar, read Dec 25, 2026", source_link_text="events calendar",
      read_by_hand=("2026-12-25: gsk.com events calendar: \"We will announce our full year and fourth quarter results "
                    "on Wednesday, 3 February 2027.\"")),
 dict(ticker="NVS", period="Novartis 2026 Financial Results", period_key="2026FY", published_et=READ,
      report_date="2027-02-03", call_time=None, timing=None, timing_words=None, site="novartis.com", stem="Novartis",
      title="Novartis event calendar: 2026 Financial Results on February 3, 2027",
      url="https://www.novartis.com/investors/event-calendar",
      source_label="Novartis's investor event calendar, read Dec 25, 2026", source_link_text="event calendar",
      read_by_hand=("2026-12-25: novartis.com event calendar lists \"Feb 03, 2027\", \"Novartis 2026 Financial "
                    "Results\", Basel, Switzerland. No time printed.")),
 dict(ticker="NVO", period="Financial statement for 2026 and Annual Report 2026", period_key="2026FY",
      published_et="2026-11-04", report_date="2027-02-03", call_time=None, timing=None, timing_words=None,
      site="via.ritzau.dk", stem="Novo Nordisk", title="Novo Nordisk financial calendar (Q1-Q3 2026 report, November 4, 2026)",
      url="https://via.ritzau.dk/files/90446/15268956/599137/en",
      source_label="Novo Nordisk's financial calendar in its Q1-Q3 2026 report, November 4, 2026",
      source_link_text="financial calendar",
      read_by_hand=("2026-12-25: Novo Nordisk's report for the first nine months of 2026 (November 4, 2026) lists "
                    "\"3 February 2027 Financial statement for 2026 and Annual Report 2026\".")),
 dict(ticker="AZN", period="FY and Q4 2026 results", period_key="2026Q4", published_et="2026-10-30",
      report_date="2027-02-09", call_time=None, timing=None, timing_words=None, site="sec.gov", stem="AstraZeneca",
      title="AstraZeneca Q3 2026 results (Form 6-K)",
      url="https://www.sec.gov/Archives/edgar/data/0000901832/000165495426009256/a0835b.htm",
      source_label="AstraZeneca's Q3 2026 results (Form 6-K), October 30, 2026", source_link_text="Q3 2026 results",
      read_by_hand=("2026-12-25: AstraZeneca Form 6-K of October 30, 2026: \"The Company intends to publish its FY and "
                    "Q4 2026 results on 9 February 2027.\"")),
 dict(ticker="CAMRF", period="full year report 2026", period_key="2026FY", published_et=READ,
      report_date="2027-02-11", call_time=None, timing=None, timing_words=None, site="camurus.com", stem="Camurus",
      title="Camurus financial calendar: full year report 2026 on February 11, 2027",
      url="https://www.camurus.com/investors/calendar/",
      source_label="Camurus's investor calendar, read Dec 25, 2026", source_link_text="investor calendar",
      read_by_hand="2026-12-25: camurus.com calendar: \"The full year report 2026 is published on 11 February 2027.\""),
 dict(ticker="OTSKY", period="FY2026 Financial Results", period_key="2026FY", published_et=READ,
      report_date="2027-02-12", call_time="13:30 JST (11:30 PM ET on February 11)", timing=None, timing_words=None,
      site="otsuka.com", stem="Otsuka", title="Otsuka IR calendar: FY2026 financial results on February 12, 2027",
      url="https://www.otsuka.com/en/ir/calendar/",
      source_label="Otsuka's IR calendar, read Dec 25, 2026 (subject to change, per the page)",
      source_link_text="IR calendar",
      read_by_hand=("2026-12-25: otsuka.com IR calendar: \"February 12, 2027 13:30 Announcement of FY2026 Financial "
                    "Results\" (Japan time); the page notes the schedule may change.")),
 dict(ticker="ARGX", period="Full-year 2026 Financial Results and Fourth Quarter 2026 Business Update",
      period_key="2026Q4", published_et="2026-10-22", report_date="2027-02-25", call_time=None, timing=None,
      timing_words=None, site="sec.gov", stem="argenx", title="argenx Q3 2026 results (Form 6-K): expected financial calendar",
      url="https://www.sec.gov/Archives/edgar/data/0001697862/000169786226000034/a02earningspressreleaseq3.htm",
      source_label="argenx's expected financial calendar (Form 6-K), October 22, 2026",
      source_link_text="expected financial calendar",
      read_by_hand=("2026-12-25: argenx Q3 2026 release (Form 6-K, October 22, 2026), \"EXPECTED FINANCIAL CALENDAR\": "
                    "\"February 25, 2027: Full-year 2026 Financial Results and Fourth Quarter 2026 Business Update\".")),
 dict(ticker="UCBJY", period="2026 Full-Year Results", period_key="2026FY", published_et="2026-12-18",
      report_date="2027-02-25", call_time=None, timing=None, timing_words=None, site="ucb.com", stem="UCB",
      title="UCB financial calendar: 2026 Full-Year Results on February 25, 2027",
      url="https://www.ucb.com/investors/financial-calendar-and-events",
      source_label="UCB's financial calendar (updated Dec 18, 2026)", source_link_text="financial calendar",
      read_by_hand="2026-12-25: ucb.com financial calendar, updated December 18, 2026: \"25 February 2027\", \"2026 Full-Year Results\"."),
]


def main():
    dry = "--dry-run" in sys.argv
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    have = {(r["ticker"], r.get("url"), r.get("report_date")) for r in m["releases"]}
    n = 0
    for e in E:
        if (e["ticker"], e["url"], e["report_date"]) in have:
            continue
        m["releases"].append(dict(ticker=e["ticker"], kind="schedule", **{k: v for k, v in e.items() if k != "ticker"}))
        n += 1
        print(f"  + {e['ticker']} {e['report_date']}  {e['period']}")
    print(f"{n} announced day(s) {'would be ' if dry else ''}added")
    if n and not dry:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

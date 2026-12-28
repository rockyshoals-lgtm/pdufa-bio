#!/usr/bin/env python3
"""apply_1228d_conferences.py -- OMW conference audit, Dec 28, 2026 (Eastern). Idempotent.

Writes catalysts_out/conference_presenters_VERIFIED_2026-12-28.csv (a new red-team file; build_conferences.py
publishes every conference_presenters_VERIFIED_*.csv, and a round adds a file rather than editing an old one).
Four JPM 2027 (45th Annual J.P. Morgan Healthcare Conference, Jan 11-14, 2027) presenters announced by listed
companies on Dec 28, 2026, each read on the company's release (times as printed; Eastern equivalents in the note):

1. REPL, Replimune Group, Mon Jan 11, 5:15 PM ET.
   https://www.globenewswire.com/news-release/2026/12/28/3427681/0/en/replimune-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html
   "members of the Replimune management team will present at the 45th Annual J.P. Morgan Healthcare Conference" /
   "on Monday, January 11 at 5:15 PM ET."
2. GEHC, GE HealthCare, Tue Jan 12, 2027, 1:30 p.m. PT / 4:30 p.m. ET.
   https://biospace.com/press-releases/ge-healthcare-management-to-present-at-the-j-p-morgan-2027-healthcare-conference
   "will present at the J.P. Morgan 2027 Healthcare Conference in San Francisco, CA on January 12, 2027," /
   "at 1:30 p.m. PT/4:30 p.m. ET/3:30 p.m. CT."
3. CLYM, Climb Bio, Thu Jan 14, 9:00 to 9:40 a.m. PST.
   https://www.globenewswire.com/news-release/2026/12/28/3427663/0/en/climb-bio-to-present-at-45th-annual-j-p-morgan-healthcare-conference.html
   "45th Annual J.P. Morgan Healthcare Conference" / "Format: Presentation" / "Date: Thursday, January 14" /
   "Time: 9:00" ... "9:40 a.m. PST"
4. UTHR, United Therapeutics, Mon Jan 11, 2027, 3:00 to 3:40 p.m. PST.
   https://finance.yahoo.com/healthcare/articles/united-therapeutics-corporation-present-45th-120000660.html
   (Business Wire release, Yahoo Finance copy) "Michael Benkowitz," / "President and Chief Operating Officer, will
   provide a company overview and update on Monday, January 11, 2027," / "from 3:00 p.m. to 3:40 p.m., PST, at the
   45th Annual J.P. Morgan Healthcare Conference in San Francisco."

Left out: Strand Therapeutics (no ticker stated; private), InnovAge (INNV, a care provider, not a drug, biotech or
device company), J-Pharma (ASCO GI 2027 posters; Tokyo, no US listing).
"""
import csv
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_2026-12-28.csv")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-28 audit agent"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time.")

ROWS = [
    dict(ticker="REPL", cik="1737953", company="Replimune Group, Inc.", conference="JPM", conf_start="2027-01-11",
         drug="", pres_type="presentation",
         filing_url="https://www.globenewswire.com/news-release/2026/12/28/3427681/0/en/replimune-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html",
         accession="", filed="2026-12-28",
         matched_sentence="members of the Replimune management team will present at the 45th Annual J.P. Morgan "
                          "Healthcare Conference on Monday, January 11 at 5:15 PM ET.",
         retrieved_at="2026-12-28T13:16:00Z", reviewer=REV,
         review_note="NASDAQ: REPL (as stated); Mon Jan 11, 2027 5:15 PM ET (= 2:15 PM PT) (sentence gives no year; "
                     "the 45th Annual conference is Jan 11-14, 2027); presenter not named (management team); "
                     "dateline WOBURN, Mass., Dec. 28, 2026 (GLOBE NEWSWIRE)." + TAIL),
    dict(ticker="GEHC", cik="1932393", company="GE HealthCare Technologies Inc.", conference="JPM",
         conf_start="2027-01-11", drug="", pres_type="presentation",
         filing_url="https://biospace.com/press-releases/ge-healthcare-management-to-present-at-the-j-p-morgan-2027-healthcare-conference",
         accession="", filed="2026-12-28",
         matched_sentence="members of its management team will present at the J.P. Morgan 2027 Healthcare "
                          "Conference in San Francisco, CA on January 12, 2027, at 1:30 p.m. PT/4:30 p.m. "
                          "ET/3:30 p.m. CT.",
         retrieved_at="2026-12-28T16:30:00Z", reviewer=REV,
         review_note="Nasdaq: GEHC (as stated); Tue Jan 12, 2027 1:30 p.m. PT / 4:30 p.m. ET (as stated); presenter "
                     "not named (management team); dateline CHICAGO--(BUSINESS WIRE), dated December 28, 2026 on "
                     "BioSpace's copy." + TAIL),
    dict(ticker="CLYM", cik="1768446", company="Climb Bio, Inc.", conference="JPM", conf_start="2027-01-11",
         drug="", pres_type="presentation",
         filing_url="https://www.globenewswire.com/news-release/2026/12/28/3427663/0/en/climb-bio-to-present-at-45th-annual-j-p-morgan-healthcare-conference.html",
         accession="", filed="2026-12-28",
         matched_sentence="45th Annual J.P. Morgan Healthcare Conference ... Format: Presentation ... Date: "
                          "Thursday, January 14 ... Time: 9:00 ... 9:40 a.m. PST",
         retrieved_at="2026-12-28T12:28:00Z", reviewer=REV,
         review_note="Nasdaq: CLYM (as stated); Thu Jan 14, 2027 9:00 to 9:40 a.m. PST (= 12:00 to 12:40 p.m. ET) "
                     "(the release gives no year; Jan 14 is a Thursday in 2027 and the 45th Annual conference is "
                     "Jan 11-14, 2027); presenter not named (members of its executive team); live webcast; dateline "
                     "WELLESLEY HILLS, Mass., Dec. 28, 2026 (GLOBE NEWSWIRE)." + TAIL),
    dict(ticker="UTHR", cik="1082554", company="United Therapeutics Corporation", conference="JPM",
         conf_start="2027-01-11", drug="", pres_type="presentation",
         filing_url="https://finance.yahoo.com/healthcare/articles/united-therapeutics-corporation-present-45th-120000660.html",
         accession="", filed="2026-12-28",
         matched_sentence="Michael Benkowitz, President and Chief Operating Officer, will provide a company "
                          "overview and update on Monday, January 11, 2027, from 3:00 p.m. to 3:40 p.m., PST, at "
                          "the 45th Annual J.P. Morgan Healthcare Conference in San Francisco.",
         retrieved_at="2026-12-28T12:27:00Z", reviewer=REV,
         review_note="Nasdaq: UTHR (as stated); Mon Jan 11, 2027 3:00 to 3:40 p.m. PST (= 6:00 to 6:40 p.m. ET); "
                     "presenter Michael Benkowitz, President and COO; live webcast; dateline SILVER SPRING, Md. & "
                     "RESEARCH TRIANGLE PARK, N.C., December 28, 2026 (Business Wire release, read on Yahoo "
                     "Finance's copy)." + TAIL),
]


def render():
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)
    return buf.getvalue()


def main():
    new = render()
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != new:
        io.open(OUT, "w", encoding="utf-8", newline="").write(new)
        print(f"wrote {os.path.relpath(OUT, HERE)} ({len(ROWS)} rows)")
    print("apply_1228d_conferences: done")


if __name__ == "__main__":
    main()

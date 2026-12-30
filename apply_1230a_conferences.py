#!/usr/bin/env python3
"""apply_1230a_conferences.py -- OMW conference audit, Dec 30, 2026 (Eastern). Idempotent.

Conference dates, Dec 30, 2026 to Feb 28, 2027 (7 meetings in conferences.json), re-read 2026-12-30 on the organisers'
pages: JPM Jan 11-14 (jpmorgan.com: "The 45th Annual Healthcare Conference will take place on January 11-14, 2027 in
San Francisco, California"), WORLD (worldsymposia.org future meeting dates), ISC Feb 10-12 Houston (heart.org:
"Sessions: February 10-12, 2027"), Tandem Feb 17-20 Orlando (cibmtr.org), AAAAI Feb 19-22 New Orleans (aaaai.org).
All as listed; no change. ASCO GI and ASCO GU pages (asco.org) did not load this round (verified 2026-12-28).
Note for a later round: the WORLDSymposium page's main text reads "January 31, 2027: The Patient Voice" / "February
1-4, 2027: Research Meeting", while its sidebar lists the research meeting as January 31 - February 4, 2027; the site
keeps Jan 31 to Feb 4.

Presenters: 6 existing JPM rows re-read on their releases (LEGN, VERA, BEAM, ARDX, KURA, TNGX): all match. IMMX still
gives no slot (Oct 5 release only).

Writes catalysts_out/conference_presenters_VERIFIED_2026-12-30.csv (a round adds a file; build_conferences.py publishes
every conference_presenters_VERIFIED_*.csv). Seven JPM 2027 presenters announced by listed companies Dec 28-29, 2026,
each read on the company's own release (times as printed; Eastern equivalents in the note):

1. BDX, BD (Becton, Dickinson), Mon Jan 11, 2027, 12:00 p.m. ET.
   https://www.prnewswire.com/news-releases/bd-to-present-at-the-jp-morgan-2027-healthcare-conference-302973125.html
   "FRANKLIN LAKES, N.J., Dec. 28, 2026 /PRNewswire/" / "it will present at the J.P. Morgan 2027 Healthcare
   Conference" ... "on Monday, January 11, 2027, at 12:00 p.m. Eastern Time."
2. ZBH, Zimmer Biomet, Tue Jan 12, 2027, 7:30 a.m. PT (10:30 a.m. ET).
   https://www.prnewswire.com/news-releases/zimmer-biomet-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302975341.html
   "members of the Zimmer Biomet management team will be presenting at the 45th Annual J.P. Morgan Healthcare
   Conference" ... "on Tuesday, January 12, 2027, at 7:30 a.m. PT (10:30 a.m. ET)."
3. NTRA, Natera, Tue Jan 12, 2027, 2:15 p.m. PT (5:15 p.m. ET).
   https://www.stocktitan.net/news/NTRA/natera-to-participate-in-the-45th-annual-j-p-morgan-healthcare-ygtago7lqz9p.html
   (Business Wire release, StockTitan copy) "participate in the 45th Annual J.P. Morgan Healthcare Conference in San
   Francisco, CA" ... "on Tuesday, Jan. 12, 2027 at 2:15 p.m. PT (5:15 p.m. ET)."
4. RGEN, Repligen, Tue Jan 12, 3:45 p.m. PT.
   https://www.stocktitan.net/news/RGEN/repligen-corporation-to-present-at-j-p-morgan-2027-healthcare-6ggp66zfv1pf.html
   (GlobeNewswire release, StockTitan copy) "Olivier Loeillot, President and Chief Executive Officer, will present an
   overview of the company" ... "on Tuesday, January 12 at 3:45 p.m. PT."
5. AXGN, Axogen, Thu Jan 14, 2027, 8:15 AM PST.
   https://www.stocktitan.net/news/AXGN/axogen-inc-to-participate-in-the-j-p-morgan-2027-healthcare-03kcenlls8rw.html
   (GlobeNewswire release, StockTitan copy) "Axogen's management is scheduled to present on Thursday, January 14,
   2027, at 8:15 AM Pacific Standard Time."
6. CARL, Carlsmed, Wed Jan 13, 2027, 3:45 p.m. PT.
   https://www.biopharmawatch.com/news/CARL/carlsmed-jpmorgan-2027-healthcare-conference-presentation
   (GlobeNewswire release, BiopharmaWatch copy) "Mike Cordonnier, Chairman and CEO of Carlsmed, will be presenting at
   the J.P. Morgan 2027 Healthcare Conference" ... "on Wednesday, January 13, 2027, at 3:45 p.m. PT in San Francisco,
   CA."
7. ZTS, Zoetis, Mon Jan 11, 2027, 3:00 p.m. PT.
   https://6ix.com/news/zoetis-to-participate-in-the-45th-annual-jp-morgan-healthcare-conference
   (Business Wire release, 6ix copy) "Kristin Peck, Chief Executive Officer, and Jay Saccaro, Executive Vice President,"
   ... "will participate in the 45th Annual J.P. Morgan Healthcare Conference on Monday, January 11, 2027 at 3:00 p.m.
   PT."

Left out: JCR Pharmaceuticals (TSE 4552 only, no US listing), Waystar (healthcare payments software, not a drug,
biotech or device company).
"""
import csv
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_2026-12-30.csv")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-30 audit agent"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time.")


def row(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


ROWS = [
    row(ticker="BDX", cik="10795", company="Becton, Dickinson and Company",
        filing_url="https://www.prnewswire.com/news-releases/bd-to-present-at-the-jp-morgan-2027-healthcare-conference-302973125.html",
        filed="2026-12-28",
        matched_sentence="it will present at the J.P. Morgan 2027 Healthcare Conference ... on Monday, January 11, "
                         "2027, at 12:00 p.m. Eastern Time.",
        retrieved_at="2026-12-29T04:23:00Z",
        review_note="NYSE: BDX (as stated); Mon Jan 11, 2027 12:00 p.m. ET (= 9:00 a.m. PT); presenter not named; "
                    "dateline FRANKLIN LAKES, N.J., Dec. 28, 2026 /PRNewswire/." + TAIL),
    row(ticker="ZBH", cik="1136869", company="Zimmer Biomet Holdings, Inc.",
        filing_url="https://www.prnewswire.com/news-releases/zimmer-biomet-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302975341.html",
        filed="2026-12-28",
        matched_sentence="members of the Zimmer Biomet management team will be presenting at the 45th Annual J.P. "
                         "Morgan Healthcare Conference ... on Tuesday, January 12, 2027, at 7:30 a.m. PT (10:30 a.m. "
                         "ET).",
        retrieved_at="2026-12-29T03:31:00Z",
        review_note="NYSE and SIX: ZBH (as stated); Tue Jan 12, 2027 7:30 a.m. PT / 10:30 a.m. ET (as stated); "
                    "presenter not named (management team); dateline WARSAW, Ind., Dec. 28, 2026 /PRNewswire/, (16:15 ET), read "
                    "on the PR Newswire original." + TAIL),
    row(ticker="NTRA", cik="1604821", company="Natera, Inc.",
        filing_url="https://www.stocktitan.net/news/NTRA/natera-to-participate-in-the-45th-annual-j-p-morgan-healthcare-ygtago7lqz9p.html",
        filed="2026-12-29",
        matched_sentence="participate in the 45th Annual J.P. Morgan Healthcare Conference in San Francisco, CA ... "
                         "on Tuesday, Jan. 12, 2027 at 2:15 p.m. PT (5:15 p.m. ET).",
        retrieved_at="2026-12-29T12:06:00Z",
        review_note="NASDAQ: NTRA (as stated); Tue Jan 12, 2027 2:15 p.m. PT / 5:15 p.m. ET (as stated); presenter "
                    "not named (Natera management; presentation and Q&A); dateline AUSTIN, Texas--(BUSINESS WIRE)-- "
                    "(no date in the dateline; StockTitan dates its copy December 29, 2026), Business Wire release "
                    "read on StockTitan's copy." + TAIL),
    row(ticker="RGEN", cik="730272", company="Repligen Corporation",
        filing_url="https://www.stocktitan.net/news/RGEN/repligen-corporation-to-present-at-j-p-morgan-2027-healthcare-6ggp66zfv1pf.html",
        filed="2026-12-29",
        matched_sentence="Olivier Loeillot, President and Chief Executive Officer, will present an overview of the "
                         "company ... on Tuesday, January 12 at 3:45 p.m. PT.",
        retrieved_at="2026-12-29T13:14:00Z",
        review_note="NASDAQ:RGEN (as stated); Tue Jan 12, 2027 3:45 p.m. PT (= 6:45 p.m. ET) (the sentence gives no "
                    "year; the release names the J.P. Morgan 2027 Healthcare Conference, Jan 11-14, 2027); presenter "
                    "Olivier Loeillot, President and CEO; dateline WALTHAM, Mass., Dec. 29, 2026 (GLOBE NEWSWIRE), "
                    "read on StockTitan's copy." + TAIL),
    row(ticker="AXGN", cik="805928", company="Axogen, Inc.", conf_start="2027-01-11",
        filing_url="https://www.stocktitan.net/news/AXGN/axogen-inc-to-participate-in-the-j-p-morgan-2027-healthcare-03kcenlls8rw.html",
        filed="2026-12-29",
        matched_sentence="Axogen's management is scheduled to present on Thursday, January 14, 2027, at 8:15 AM "
                         "Pacific Standard Time.",
        retrieved_at="2026-12-29T23:02:00Z",
        review_note="NASDAQ: AXGN (as stated); Thu Jan 14, 2027 8:15 AM PST (= 11:15 AM ET); presenter not named "
                    "(management); dateline ALACHUA, Fla. and TAMPA, Fla., Dec. 29, 2026 (GLOBE NEWSWIRE), read on "
                    "StockTitan's copy." + TAIL),
    row(ticker="CARL", cik="1794546", company="Carlsmed, Inc.",
        filing_url="https://www.biopharmawatch.com/news/CARL/carlsmed-jpmorgan-2027-healthcare-conference-presentation",
        filed="2026-12-29",
        matched_sentence="Mike Cordonnier, Chairman and CEO of Carlsmed, will be presenting at the J.P. Morgan 2027 "
                         "Healthcare Conference ... on Wednesday, January 13, 2027, at 3:45 p.m. PT in San Francisco, "
                         "CA.",
        retrieved_at="2026-12-29T23:02:00Z",
        review_note="Nasdaq: CARL (as stated); Wed Jan 13, 2027 3:45 p.m. PT (= 6:45 p.m. ET); presenter Mike "
                    "Cordonnier, Chairman and CEO; dateline CARLSBAD, Calif., Dec. 29, 2026 (GLOBE NEWSWIRE), read "
                    "on BiopharmaWatch's copy of the release." + TAIL),
    row(ticker="ZTS", cik="1555280", company="Zoetis Inc.",
        filing_url="https://6ix.com/news/zoetis-to-participate-in-the-45th-annual-jp-morgan-healthcare-conference",
        filed="2026-12-29",
        matched_sentence="Kristin Peck, Chief Executive Officer, and Jay Saccaro, Executive Vice President, ... will "
                         "participate in the 45th Annual J.P. Morgan Healthcare Conference on Monday, January 11, 2027 "
                         "at 3:00 p.m. PT.",
        retrieved_at="2026-12-30T08:10:00Z",
        review_note="NYSE:ZTS (as stated); Mon Jan 11, 2027 3:00 p.m. PT (= 6:00 p.m. ET); presenters Kristin Peck, "
                    "CEO, and Jay Saccaro, EVP, CFO and COO; webcast; dateline PARSIPPANY, N.J.--(BUSINESS WIRE)-- "
                    "(6ix dates its copy Dec 29, 2026 at 7:30 AM EST), Business Wire release read on 6ix's copy; "
                    "retrieved_at is the read time (the tool gave no stored-copy time)." + TAIL),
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
    print("apply_1230a_conferences: done")


if __name__ == "__main__":
    main()

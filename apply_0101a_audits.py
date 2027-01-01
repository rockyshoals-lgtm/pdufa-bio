#!/usr/bin/env python3
"""apply_0101a_audits.py -- OMW standing audits (devices, conferences, earnings) at the year turn. Idempotent.

Read 2027-01-01 about 04:00-05:00 UTC (Dec 31, 2026, 11:00 PM to Jan 1, 2027, 12:00 AM ET; 8:00-9:00 PM PT on this
machine's Pacific clock, CLAUDE.md rule 1). Stored-copy times are the fetch tool's, in UTC. Times are as the
releases print them. Facts only; not investment advice.

A. DEVICE APPROVALS (no data change)
   1. openFDA has not moved past its Dec 14 load:
      https://api.fda.gov/device/pma.json?search=decision_date:[20261201+TO+20261231]&sort=decision_date:desc&limit=8
      meta.last_updated "2026-12-14", 91 December PMA records, newest decision 2026-12-11 (as in round 1231c).
      510(k) records dated Dec 15-31: none (the API answers no match).
   2. FDA 2026 Device Approvals page (stored copy 2026-12-31 12:57 UTC): "Content current as of 12/15/2026", one
      entry, Galleri P260005, already listed. FDA press announcements (stored 2026-12-31 11:36 UTC): newest Dec 18
      (xylazine tests, pathway not stated; noted Dec 28).
   3. Leads still without an FDA record: Evolus (EOLS) Evolysse Sculpt. openFDA trade_name:evolysse lists only
      P240022 records by Symatese (newest S007, 2026-11-25, a process change; no "Sculpt"). InspireMD (NSPR):
      openFDA applicant:inspiremd shows no record past the Dec 14 load for an original CGuard. No row until the FDA
      record exists.
   4. device_milestones.json (13 rows): no decision announced for vCLAS (ADGM) or SSi Mantra (SSII) in searches.
   5. Year turn, /devices: title, og/twitter titles, breadcrumb, BreadcrumbList and WebPage names and the h1 read
      "2026 FDA Medical Device Calendar", a literal from build_category_calendars.py, above windows ending in 2027.
      fix_readouts_devices_stale.fix_devices now writes the Eastern year of the build (as build_readout_results
      does on /readouts). Wording only, no _corrections.json entry. /devices/decisions and its 2026 page checked
      with a Jan 1, 2027 build: "2026 runs through December 15, 2026" kept (round 1231c fix).

B. CONFERENCES
   JPM Jan 11-14, 2027; ASCO GI Jan 21-23; WORLDSymposium Jan 31-Feb 4: dates as listed (round 1231c reads).
   No new ASCO GI or WORLDSymposium presenter found (searches). IMMX still gives no slot (its Oct 5 release only).
   FRNM, IBRX, GENB, RCEL, CBLL rows compared with their releases: match.
   Writes catalysts_out/conference_presenters_VERIFIED_2026-12-31e.csv, four JPM 2027 presenters, each read on the
   original release:
      IRTC iRhythm Holdings, Wed Jan 13, 2027, 9:45 a.m. PT / 12:45 p.m. ET (GlobeNewswire, Dec 30, 2026)
           https://www.globenewswire.com/news-release/2026/12/30/3428651/0/en/irhythm-holdings-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html
      GMED Globus Medical, Wed Jan 13, 2027, 9:00 AM PST (GlobeNewswire, Dec 30, 2026)
           https://www.globenewswire.com/news-release/2026/12/30/3428649/0/en/globus-medical-to-participate-in-the-j-p-morgan-2027-healthcare-conference.html
      WST  West Pharmaceutical Services, Mon Jan 11, 2027, 9:45 a.m. PST (PR Newswire, Dec 18, 2026, 06:00 ET)
           https://www.prnewswire.com/news-releases/west-to-participate-in-upcoming-investor-conference-302971126.html
      TXG  10x Genomics, Mon Jan 11, 9:00 a.m. PT (PR Newswire, Dec 28, 2026, 16:05 ET)
           https://www.prnewswire.com/news-releases/10x-genomics-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302975394.html
   Left out: Baxter (no 2027 release found), Medline, Henry Schein, Neogen, GoodRx, Alignment, Clover, Omada,
   Waystar, Lumexa (left out in earlier rounds or not drug, biotech, device or tools companies); Hemab and
   Marengo (no US listing stated in what was read; Hemab is already listed as COAG).
   Builder: build_conference_pages.key_dates_html marks a month-only key date ("Early November 2026",
   "Mid-December 2026") "(passed)" once that whole month has ended; before, only a dated entry could read passed,
   so on Jan 1 ASCO GI's 2026 month entries showed with no marker. Wording only.

C. EARNINGS
   Report days Jan 1 to Feb 20, 2027: the 22 through Feb 15 were re-read in round 1231c (Dec 31, 3:00-4:30 PM ET),
   no source changed since. IVA Feb 18 re-read on its 6-K exhibit (stored 2026-11-24 08:37 UTC): "The Company will
   report financial results for the full-year 2026 (as of December 31, 2026) on February 18, 2027." As listed.
   No newly announced Q4 2026 report day for a tracked company found (searches).
   1. AVXL (Anavex Life Sciences): /earnings/AVXL said its latest results release was for fiscal 2026 Q1 (February
      9, 2026). The feed missed the later releases (their headlines word the period differently). The fiscal 2026
      fourth-quarter and full-year release is added from its GlobeNewswire original (stored 2026-12-31 05:56 UTC):
      headline "Anavex Life Sciences Reports Fiscal Fourth Quarter and Full Year 2026 Financial Results and
      Provides Business Update", byline "December 29, 2026 16:00 ET", dateline "NEW YORK, Dec. 29, 2026 (GLOBE
      NEWSWIRE)", "(Nasdaq: AVXL)", "for the fiscal year ended September 30, 2026", call "today at 4:30 p.m. ET".
      Same text in the 8-K exhibit
      https://www.sec.gov/Archives/edgar/data/1314052/000173112226001574/e8146_ex99-1.htm . One _corrections.json
      entry. Fiscal Q2 ("Preliminary Second Quarter 2026", July) and Q3 ("Third Fiscal Quarter 2026", August)
      releases are still missing: originals not found this round (lead).
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2026-12-31e.csv")
CORR = os.path.join(HERE, "_corrections.json")
MANUAL = os.path.join(HERE, "_earnings_manual.json")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-31 (ET) audit agent (round 0101a, at the year turn)"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time, "
        "or the read time where the tool gave none.")


def row(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


ROWS = [
    row(ticker="IRTC", cik="1388658", company="iRhythm Holdings, Inc.",
        filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428651/0/en/"
                   "irhythm-holdings-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html",
        filed="2026-12-30",
        matched_sentence="announced today that the company will be participating in the upcoming 45th Annual J.P. "
                         "Morgan Healthcare Conference. ... iRhythm\u2019s management is scheduled to present on "
                         "Wednesday, January 13, 2027, at 9:45 a.m. Pacific Time / 12:45 p.m. Eastern Time.",
        retrieved_at="2026-12-31T22:03:00Z",
        review_note="NASDAQ: IRTC (as stated); Wed Jan 13, 2027 9:45 a.m. PT / 12:45 p.m. ET (as stated); presenter "
                    "not named (management); headline \"iRhythm Holdings to Present at the 45th Annual J.P. Morgan "
                    "Healthcare Conference\"; dateline SAN FRANCISCO, Dec. 30, 2026 (GLOBE NEWSWIRE); read on "
                    "GlobeNewswire." + TAIL),
    row(ticker="GMED", cik="1237831", company="Globus Medical, Inc.",
        filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428649/0/en/"
                   "globus-medical-to-participate-in-the-j-p-morgan-2027-healthcare-conference.html",
        filed="2026-12-30",
        matched_sentence="today announced it is scheduled to participate in the J.P. Morgan 2027 Healthcare "
                         "Conference. ... Management is scheduled to present on Wednesday January 13, 2027, at 9:00 "
                         "AM PST.",
        retrieved_at="2026-12-30T22:52:00Z",
        review_note="NYSE: GMED (as stated); Wed Jan 13, 2027 9:00 AM PST (= 12:00 p.m. ET); presenter not named "
                    "(management); headline \"Globus Medical to Participate in the J.P. Morgan 2027 Healthcare "
                    "Conference\"; dateline AUDUBON, Pa., Dec. 30, 2026 (GLOBE NEWSWIRE); read on GlobeNewswire."
                    + TAIL),
    row(ticker="WST", cik="105770", company="West Pharmaceutical Services, Inc.",
        filing_url="https://www.prnewswire.com/news-releases/west-to-participate-in-upcoming-investor-conference-"
                   "302971126.html",
        filed="2026-12-18",
        matched_sentence="will present at the JP Morgan Global Healthcare Conference on Monday, January 11, 2027 ... "
                         "at 9:45 a.m. PST in San Francisco, California.",
        retrieved_at="2027-01-01T04:05:00Z",
        review_note="NYSE: WST (as stated); Mon Jan 11, 2027 9:45 a.m. PST (= 12:45 p.m. ET); presenter not named "
                    "(the company); the release names the meeting \"JP Morgan Global Healthcare Conference\" (San "
                    "Francisco, January 11, 2027, the J.P. Morgan Healthcare Conference week); headline \"West to "
                    "Participate in Upcoming Investor Conference\"; dateline EXTON, Pa., Dec. 18, 2026 /PRNewswire/, "
                    "posted Dec 18, 2026, 06:00 ET; read on PR Newswire." + TAIL),
    row(ticker="TXG", cik="1770787", company="10x Genomics, Inc.",
        filing_url="https://www.prnewswire.com/news-releases/10x-genomics-to-present-at-the-45th-annual-jp-morgan-"
                   "healthcare-conference-302975394.html",
        filed="2026-12-28",
        matched_sentence="10x Genomics, Inc. (Nasdaq: TXG) ... announced today that members of its management team "
                         "will present at the 45th Annual J.P. Morgan Healthcare Conference on Monday, January 11, at "
                         "9:00 a.m. Pacific Time.",
        retrieved_at="2026-12-31T15:59:00Z",
        review_note="Nasdaq: TXG (as stated); Mon Jan 11, 2027 9:00 a.m. PT (= 12:00 p.m. ET; the sentence gives no "
                    "year, the headline names the 45th Annual conference, January 11-14, 2027); presenter not named "
                    "(members of the management team); headline \"10x Genomics to Present at the 45th Annual J.P. "
                    "Morgan Healthcare Conference\"; dateline PLEASANTON, Calif., Dec. 28, 2026 /PRNewswire/, posted "
                    "Dec 28, 2026, 16:05 ET; read on PR Newswire." + TAIL),
]

AVXL = {
    "ticker": "AVXL",
    "kind": "results",
    "period": "Fiscal Fourth Quarter and Full Year 2026",
    "period_key": "FY2026Q4",
    "published_et": "2026-12-29 16:00",
    "report_date": None,
    "call_time": "4:30 p.m. ET",
    "timing": None,
    "timing_words": None,
    "site": "globenewswire.com",
    "stem": "Anavex Life Sciences",
    "title": "Anavex Life Sciences Reports Fiscal Fourth Quarter and Full Year 2026 Financial Results and Provides "
             "Business Update",
    "url": "https://www.globenewswire.com/news-release/2026/12/29/3428218/29248/en/anavex-life-sciences-reports-"
           "fiscal-fourth-quarter-and-full-year-2026-financial-results-and-provides-business-update.html",
    "read_by_hand": "2026-12-31: (Eastern day; 2027-01-01 about 04:00 UTC) GlobeNewswire, byline \"December 29, 2026 16:00 ET\", dateline \"NEW YORK, Dec. 29, "
                    "2026 (GLOBE NEWSWIRE)\", \"(Nasdaq: AVXL)\", headline \"Anavex Life Sciences Reports Fiscal "
                    "Fourth Quarter and Full Year 2026 Financial Results and Provides Business Update\"; period: "
                    "\"for the fiscal year ended September 30, 2026\"; call \"today at 4:30 p.m. ET\". Same release in "
                    "the 8-K exhibit https://www.sec.gov/Archives/edgar/data/1314052/000173112226001574/"
                    "e8146_ex99-1.htm . The feed carried no row for it (its headline words the period differently).",
}

ENTRIES = [
    {"date": "2026-12-31", "page": "/earnings/AVXL",
     "was": "The Anavex Life Sciences (AVXL) earnings page said its latest results release was for fiscal 2026 Q1, "
            "issued February 9, 2026.",
     "now": "It shows Anavex's fiscal fourth-quarter and full-year 2026 results release (fiscal year ended September "
            "30, 2026), issued December 29, 2026 at 4:00 p.m. ET.",
     "source": AVXL["url"]},
]


def render(rows, cols):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def write_if(path, new):
    old = io.open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
    if old != new:
        io.open(path, "w", encoding="utf-8", newline="").write(new)
        return True
    return False


def add_json(path, fn):
    raw = io.open(path, encoding="utf-8").read()
    d = json.loads(raw)
    n = fn(d)
    if n:
        io.open(path, "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) +
                                                   ("\n" if raw.endswith("\n") else ""))
    return n


def add_manual(d):
    if AVXL["url"] in {e.get("url") for e in d["releases"]}:
        return 0
    d["releases"].append(dict(AVXL))
    return 1


def add_corr(d):
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in d["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    d["entries"].extend(add)
    return len(add)


def main():
    if write_if(OUT, render(ROWS, COLS)):
        print(f"wrote {os.path.relpath(OUT, HERE)} ({len(ROWS)} rows)")
    if add_json(MANUAL, add_manual):
        print("_earnings_manual.json: AVXL fiscal 2026 Q4 results release added")
    n = add_json(CORR, add_corr)
    if n:
        print(f"_corrections.json: {n} entries")
    print("apply_0101a_audits: done")


if __name__ == "__main__":
    main()

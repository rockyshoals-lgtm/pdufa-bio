#!/usr/bin/env python3
"""apply_1230b_leads.py -- OMW Dec 30, 2026 (Eastern) leftover leads. Idempotent.

Read 2026-12-30 about 09:00-10:30 UTC (4:00-5:30 AM ET). Stored-copy times below are the fetch tool's, in UTC.
Facts only; not investment advice.

1. JPM 2027 presenters (catalysts_out/conference_presenters_VERIFIED_2026-12-30.csv, written by
   apply_1230a_conferences.py, not yet merged). Five rows were read on aggregator copies; each is now re-read on the
   original wire release or the company's own IR page. Presenter, day and time match in all five, so only the source
   URL, the read time and the review note change (no _corrections.json entry: the rows are not live yet).
   NTRA  https://www.businesswire.com/news/home/20261229163782/en/  (Business Wire; the financialcontent.com copy
         names it as its source, "Published at December 29th 2026, 7:00 AM EST via Business Wire")
         "45th Annual J.P. Morgan Healthcare Conference in San Francisco, CA on Tuesday, Jan. 12, 2027 at 2:15 p.m. PT"
         ... 5:15 p.m. ET; "Natera management will deliver a presentation and host a Q&A with the investment
         community during that time." Dateline "AUSTIN, Texas--(BUSINESS WIRE)--".
   RGEN  https://www.globenewswire.com/news-release/2026/12/29/3427970/24603/en/repligen-corporation-to-present-at-j-p-morgan-2027-healthcare-conference.html
         "WALTHAM, Mass., Dec. 29, 2026 (GLOBE NEWSWIRE)"; "Olivier Loeillot, President and Chief Executive Officer,
         will present an overview of the company" ... "on Tuesday, January 12 at 3:45 p.m. PT." (stored 12:47 UTC)
   AXGN  https://ir.axogeninc.com/news-events/press-releases/detail/1032/axogen-inc-to-participate-in-the-j-p-morgan-2027-healthcare-conference
         (Axogen IR) "ALACHUA, Fla. and TAMPA, Fla., Dec. 29, 2026 (GLOBE NEWSWIRE)"; "Axogen's management is
         scheduled to present on Thursday, January 14, 2027, at 8:15 AM Pacific Standard Time." (stored 14:47 UTC)
   CARL  https://www.globenewswire.com/news-release/2026/12/29/3428220/0/en/carlsmed-to-participate-in-the-j-p-morgan-2027-healthcare-conference.html
         "CARLSBAD, Calif., Dec. 29, 2026 (GLOBE NEWSWIRE)"; Mike Cordonnier, "Chairman and CEO of Carlsmed, will be
         presenting at the J.P. Morgan 2027 Healthcare Conference" ... "on Wednesday, January 13, 2027, at 3:45 p.m.
         PT in San Francisco, CA." (stored 21:44 UTC). The release title is "Carlsmed to Participate in the J.P.
         Morgan 2027 Healthcare Conference".
   ZTS   https://www.businesswire.com/news/home/20261229571032/en/Zoetis-to-Participate-in-the-45th-Annual-J.P.-Morgan-Healthcare-Conference
         Dateline "PARSIPPANY, N.J.--(BUSINESS WIRE)--"; Kristin Peck (CEO) and Jay Saccaro (EVP, CFO and COO) take
         part "on Monday, January 11, 2027 at 3:00 p.m. PT." (stored 16:31 UTC)
   ZBH stays on its BioSpace copy (no PR Newswire original found in this round).

2. Viatris cenerimod: no new row. The OPUS Phase 3 readout is already on the site as readout_vtrs_2026-10-15 (date
   2027-06-30, half precision, 2027-H1), sourced to Viatris's Q3 2026 earnings presentation (Nov 5, 2026):
   "OPUS Studies Fully Enrolled with >70% IFN-1 High Patients; Results Expected in H1 2027". The morning sweep missed
   it because the row id still carries its first date.

3. WORLDSymposium 2027: no change; review note only. worldsymposia.org states Jan 31 to Feb 4, 2027 on the home page
   ("January 31 - February 4, 2027, in San Diego, California"), the program page (days "Sun. Jan. 31" through
   "Thurs. Feb. 4"; "Thursday, February 4, 2027: Rapid Fire Competition") and every page's sidebar ("January 31 -
   February 4, 2027: Research Meeting"). Only the main text of the future meeting dates page reads "January 31, 2027:
   The Patient Voice" / "February 1-4, 2027: Research Meeting & 6th Annual Robert J. Gorlin Symposium". The organiser
   itself is inconsistent on that one page; the site keeps Jan 31 to Feb 4, the span of the program.

4. ALC display name: names.ALC = "Alcon Inc." (was the feed's "Alcon INC", live on /earnings/ALC). Alcon's Form 20-F
   for FY2025, cover page, "Exact name of Registrant as specified in its charter": "Alcon Inc."
   https://www.sec.gov/Archives/edgar/data/1167379/000116737926000014/alc-20251231.htm
   One _corrections.json entry (date 2026-12-30).
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PRES = os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_2026-12-30.csv")
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")

TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time.")
RE = " Re-read 2026-12-30 on the original release (aggregator copy replaced); presenter, day and time match."

PRES_FIX = {
    "NTRA": dict(
        filing_url="https://www.businesswire.com/news/home/20261229163782/en/",
        retrieved_at="2026-12-30T09:40:00Z",
        review_note="NASDAQ: NTRA (as stated); Tue Jan 12, 2027 2:15 p.m. PT / 5:15 p.m. ET (as stated); presenter not "
                    "named (Natera management; presentation and Q&A); dateline AUSTIN, Texas--(BUSINESS WIRE)--, "
                    "release dated Dec 29, 2026, 7:00 AM EST by its financialcontent.com copy; read on Business Wire; "
                    "retrieved_at is the read time (the tool gave no stored-copy time)." + RE + TAIL),
    "RGEN": dict(
        filing_url="https://www.globenewswire.com/news-release/2026/12/29/3427970/24603/en/"
                   "repligen-corporation-to-present-at-j-p-morgan-2027-healthcare-conference.html",
        retrieved_at="2026-12-29T12:47:00Z",
        review_note="NASDAQ:RGEN (as stated); Tue Jan 12, 2027 3:45 p.m. PT (= 6:45 p.m. ET) (the sentence gives no "
                    "year; the release names the J.P. Morgan 2027 Healthcare Conference in San Francisco); presenter "
                    "Olivier Loeillot, President and CEO; dateline WALTHAM, Mass., Dec. 29, 2026 (GLOBE NEWSWIRE), "
                    "read on GlobeNewswire." + RE + TAIL),
    "AXGN": dict(
        filing_url="https://ir.axogeninc.com/news-events/press-releases/detail/1032/"
                   "axogen-inc-to-participate-in-the-j-p-morgan-2027-healthcare-conference",
        retrieved_at="2026-12-29T14:47:00Z",
        review_note="NASDAQ: AXGN (as stated); Thu Jan 14, 2027 8:15 AM PST (= 11:15 AM ET); presenter not named "
                    "(management); dateline ALACHUA, Fla. and TAMPA, Fla., Dec. 29, 2026 (GLOBE NEWSWIRE), read on "
                    "Axogen's own IR site." + RE + TAIL),
    "CARL": dict(
        filing_url="https://www.globenewswire.com/news-release/2026/12/29/3428220/0/en/"
                   "carlsmed-to-participate-in-the-j-p-morgan-2027-healthcare-conference.html",
        retrieved_at="2026-12-29T21:44:00Z",
        review_note="Nasdaq: CARL (as stated); Wed Jan 13, 2027 3:45 p.m. PT (= 6:45 p.m. ET); presenter Mike "
                    "Cordonnier, Chairman and CEO; dateline CARLSBAD, Calif., Dec. 29, 2026 (GLOBE NEWSWIRE), read "
                    "on GlobeNewswire." + RE + TAIL),
    "ZTS": dict(
        filing_url="https://www.businesswire.com/news/home/20261229571032/en/"
                   "Zoetis-to-Participate-in-the-45th-Annual-J.P.-Morgan-Healthcare-Conference",
        retrieved_at="2026-12-29T16:31:00Z",
        review_note="NYSE:ZTS (as stated); Mon Jan 11, 2027 3:00 p.m. PT (= 6:00 p.m. ET); presenters Kristin Peck, "
                    "CEO, and Jay Saccaro, EVP, CFO and COO; webcast; dateline PARSIPPANY, N.J.--(BUSINESS WIRE)-- "
                    "(6ix dates its copy Dec 29, 2026 at 7:30 AM EST); read on Business Wire." + RE + TAIL),
}

NAMES = {"ALC": "Alcon Inc."}
ENTRIES = [
    {"date": "2026-12-30", "page": "/earnings/ALC",
     "was": "The ALC earnings page named the company \"Alcon INC\".",
     "now": "It names the company Alcon Inc., as Alcon names itself in its SEC annual report.",
     "source": "https://www.sec.gov/Archives/edgar/data/1167379/000116737926000014/alc-20251231.htm"},
]


def dump(path, obj, raw):
    io.open(path, "w", encoding="utf-8").write(json.dumps(obj, indent=1, ensure_ascii=False) +
                                               ("\n" if raw.endswith("\n") else ""))


def fix_presenters():
    raw = io.open(PRES, encoding="utf-8").read()
    rd = csv.DictReader(io.StringIO(raw))
    cols, rows = rd.fieldnames, list(rd)
    seen, ch = set(), []
    for r in rows:
        f = PRES_FIX.get(r["ticker"])
        if not f:
            continue
        seen.add(r["ticker"])
        if any(r[k] != v for k, v in f.items()):
            r.update(f)
            ch.append(r["ticker"])
    assert seen == set(PRES_FIX), sorted(set(PRES_FIX) - seen)
    if ch:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        io.open(PRES, "w", encoding="utf-8", newline="").write(buf.getvalue())
        print("presenters re-sourced:", ", ".join(ch))


def fix_names():
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    ch = [k for k, v in NAMES.items() if m["names"].get(k) != v]
    if ch:
        for k in ch:
            m["names"][k] = NAMES[k]
        dump(MANUAL, m, raw)
        print("_earnings_manual.json names:", ", ".join(ch))
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"]) not in have]
    if add:
        c["entries"].extend(add)
        dump(CORR, c, raw)
        print(f"_corrections.json: {len(add)} entries")


def main():
    fix_presenters()
    fix_names()
    print("apply_1230b_leads: done")


if __name__ == "__main__":
    main()

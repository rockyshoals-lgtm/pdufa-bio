#!/usr/bin/env python3
"""apply_1230d_conferences.py -- OMW conference audit, Dec 30, 2026 (Eastern), round d. Idempotent.

Read 2026-12-30 about 18:00-19:30 UTC (1:00-2:30 PM ET). Stored-copy times are the fetch tool's, in UTC. Times are
as the releases print them; Eastern equivalents in the notes. Facts only; not investment advice.

1. JPM 2027 (45th Annual J.P. Morgan Healthcare Conference, Jan 11-14, 2027) presenter rows not re-read on Dec 27
   (31 rows) or in round a (6 rows): all 42 re-read at their filing_url. Day, date and time match the release in
   every row: AVZO EYPT ACAD RGNX AAPG ADRX ATEC BBNX BFLY BLLN CADL COAG CTKB DFTX DHR EMBC FDMT FRNM GENB GKOS GMRS
   HAE ILMN LH MBX MDGL MMED ONC PALI PGEN PODD RCEL RMD RVTY SENS TRAX TWST VSTM REPL GEHC CLYM UTHR.
   Four rows change in place (build_conferences.presenters_for keeps the first row per ticker in file order, so a
   newer file cannot replace an older row; only the fields named below change):
   a. AVZO (VERIFIED_2026-12-11.csv): the sentence shown gave no time. Avenzo's release,
      https://www.businesswire.com/news/home/20261210145169/en/ (stored 2026-12-11 07:11 UTC): "at the 45th Annual
      J.P. Morgan Healthcare Conference on Monday, January 11, 2027, in San Francisco, California." / "Presentation
      Time: 5:15 p.m. PST" (= 8:15 p.m. ET). matched_sentence gains the time. One _corrections.json entry.
   b. CLYM (VERIFIED_2026-12-28.csv): the sentence shown gave no time. Climb Bio's release,
      https://www.globenewswire.com/news-release/2026/12/28/3427663/0/en/climb-bio-to-present-at-45th-annual-j-p-morgan-healthcare-conference.html
      (stored 2026-12-29 13:00 UTC): "Date: Thursday, January 14" / "Time: 9:00" ... "9:40 a.m. PST" (= 12:00 to
      12:40 p.m. ET). matched_sentence gains the time. One _corrections.json entry.
   c. UTHR (VERIFIED_2026-12-28.csv): Yahoo Finance copy replaced by the Business Wire original,
      https://www.businesswire.com/news/home/20261228446912/en/ (stored 2026-12-29 10:54 UTC), same words: "will
      provide a company overview" / "and update on Monday, January 11, 2027, from 3:00 p.m. to 3:40 p.m., PST,".
   d. GEHC (VERIFIED_2026-12-28.csv): BioSpace copy replaced by the Business Wire original,
      https://www.businesswire.com/news/home/20261228231361/en/GE-HealthCare-management-to-present-at-the-J.P.-Morgan-2027-Healthcare-Conference
      (stored 2026-12-30 05:43 UTC), same words: "on January 12, 2027," / "at 1:30 p.m. PT/4:30 p.m. ET/3:30 p.m. CT."
   c and d change only the source link and note; the facts shown are the same, so no _corrections.json entry.
   RGNX stays on its BioSpace copy (PR Newswire original not found). IMMX still gives no slot.

2. Writes catalysts_out/conference_presenters_VERIFIED_2026-12-30d.csv: seven JPM 2027 presenters announced by listed
   companies Dec 28-30, 2026, each read on the original wire release:
   ADPT Adaptive Biotechnologies, Wed Jan 13, 11:15 a.m. PT / 2:15 p.m. ET.
        https://www.globenewswire.com/news-release/2026/12/30/3428498/0/en/adaptive-biotechnologies-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html
   INSP Inspire Medical Systems, Mon Jan 11, 2027, 11:15 a.m. ET.
        https://www.globenewswire.com/news-release/2026/12/28/3427861/0/en/inspire-medical-systems-inc-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html
   PLSE Pulse Biosciences, Wed Jan 13, 2027, 8:15 am PT.  https://www.businesswire.com/news/home/20261230542787/en/
   MOBI Mobia Medical, Wed Jan 13, 2027, 4:30 p.m. PT / 7:30 p.m. ET.
        https://www.globenewswire.com/news-release/2026/12/30/3428514/0/en/mobia-medical-to-participate-in-the-45th-annual-j-p-morgan-healthcare-conference.html
   KMTS Kestra Medical Technologies, Wed Jan 13, 2:15 p.m. PT.
        https://www.globenewswire.com/news-release/2026/12/30/3428406/0/en/kestra-medical-technologies-to-present-at-the-j-p-morgan-2027-healthcare-conference.html
   GH   Guardant Health, Mon Jan 11, 2027, 2:15 p.m. PT / 5:15 p.m. ET.  https://www.businesswire.com/news/home/20261230506199/en/
   NEO  NeoGenomics, Mon Jan 11, 2027, 4:30 pm PT / 7:30 pm ET.  https://www.businesswire.com/news/home/20261228448027/en/
   Left out: GeneDx (WGS, Wed Jan 13, 2:15 p.m. PT), TransMedics (TMDX, Mon Jan 11, 2027, 7:30 a.m. PT) and Veracyte
   (VCYT): only aggregator copies could be read this round. Gain Therapeutics (Sachs and LifeSci side events, not the
   JPM programme), GoodRx (not a drug, biotech or device company), UCB (JPM listed on its IR page with no slot).

3. ASCO GI (Jan 21-23, 2027) and ASCO GU (Feb 11-13, 2027): asco.org/gi/dates-know and asco.org/gu/dates-know still
   fail to load; ASCO Daily News pages returned a cookie page. ASCO's GU 2027 exhibitor document
   (events.jspargo.com/GU27/CUSTOM/PDF27/GU2027IET.pdf) lists session days "Thursday, February 11, 2027 and Friday,
   February 12, 2027", consistent with the row. No change.
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2026-12-30d.csv")
CORR = os.path.join(HERE, "_corrections.json")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-30 audit agent (round d)"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time, "
        "or the read time where the tool gave none.")
RE_NOTE = " Re-read 2026-12-30 (round d) on the original release."


def row(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


ROWS = [
    row(ticker="ADPT", cik="1478320", company="Adaptive Biotechnologies Corporation",
        filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428498/0/en/"
                   "adaptive-biotechnologies-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html",
        filed="2026-12-30",
        matched_sentence="Adaptive Biotechnologies\u2019 management is scheduled to present on Wednesday, January 13th "
                         "at 11:15 a.m. Pacific Time ... 2:15 p.m. Eastern Time.",
        retrieved_at="2026-12-30T13:33:00Z",
        review_note="Nasdaq: ADPT (as stated); Wed Jan 13, 2027 11:15 a.m. PT / 2:15 p.m. ET (as stated; the sentence "
                    "gives no year, the release title names the 45th Annual J.P. Morgan Healthcare Conference); "
                    "presenter not named (management); dateline SEATTLE, Dec. 30, 2026 (GLOBE NEWSWIRE)." + TAIL),
    row(ticker="INSP", cik="1609550", company="Inspire Medical Systems, Inc.",
        filing_url="https://www.globenewswire.com/news-release/2026/12/28/3427861/0/en/"
                   "inspire-medical-systems-inc-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html",
        filed="2026-12-28",
        matched_sentence="its management team will present at the 45th Annual J.P. Morgan Healthcare Conference on "
                         "Monday, January 11, 2027. ... Inspire is scheduled to present at 11:15 a.m. Eastern Time.",
        retrieved_at="2026-12-30T09:49:00Z",
        review_note="NYSE: INSP (as stated); Mon Jan 11, 2027 11:15 a.m. ET (= 8:15 a.m. PT); presenter not named "
                    "(management team); dateline MINNEAPOLIS, Dec. 28, 2026 (GLOBE NEWSWIRE)." + TAIL),
    row(ticker="PLSE", cik="1625101", company="Pulse Biosciences, Inc.",
        filing_url="https://www.businesswire.com/news/home/20261230542787/en/",
        filed="2026-12-30",
        matched_sentence="today announced plans to present at the upcoming 45th Annual J.P. Morgan Healthcare "
                         "Conference in San Francisco. ... Pulse Biosciences\u2019 Management is scheduled to present on "
                         "Wednesday, January 13, 2027, at 8:15 am PT.",
        retrieved_at="2026-12-30T19:00:00Z",
        review_note="Nasdaq: PLSE (as stated); Wed Jan 13, 2027 8:15 am PT (= 11:15 am ET); presenter not named "
                    "(management); dateline HAYWARD, Calif.--(BUSINESS WIRE)--, published December 30, 2026, 7:00 AM "
                    "EST per its financialcontent.com copy; read on Business Wire." + TAIL),
    row(ticker="MOBI", cik="1489993", company="Mobia Medical, Inc.",
        filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428514/0/en/"
                   "mobia-medical-to-participate-in-the-45th-annual-j-p-morgan-healthcare-conference.html",
        filed="2026-12-30",
        matched_sentence="members of management will present and host one-on-one investor meetings ... The "
                         "presentation will take place on Wednesday, January 13, 2027, at 4:30 p.m. Pacific Time / "
                         "7:30 p.m. Eastern Time.",
        retrieved_at="2026-12-30T13:52:00Z",
        review_note="Nasdaq: MOBI (as stated); Wed Jan 13, 2027 4:30 p.m. PT / 7:30 p.m. ET (as stated); presenter "
                    "not named (management); the release title and the same sentence name the 45th Annual J.P. Morgan "
                    "Healthcare Conference in San Francisco; dateline AUSTIN, Texas, Dec. 30, 2026 (GLOBE NEWSWIRE)."
                    + TAIL),
    row(ticker="KMTS", cik="1877184", company="Kestra Medical Technologies, Ltd.",
        filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428406/0/en/"
                   "kestra-medical-technologies-to-present-at-the-j-p-morgan-2027-healthcare-conference.html",
        filed="2026-12-30",
        matched_sentence="Kestra Medical Technologies, Ltd. (Nasdaq: KMTS) ... is scheduled to present at the J.P. "
                         "Morgan 2027 Healthcare Conference on Wednesday, January 13 at 2:15 p.m. Pacific Time.",
        retrieved_at="2026-12-30T14:35:00Z",
        review_note="Nasdaq: KMTS (as stated); Wed Jan 13, 2027 2:15 p.m. PT (= 5:15 p.m. ET) (the sentence gives no "
                    "year for the day; it names the J.P. Morgan 2027 Healthcare Conference); presenter not named "
                    "(the company); dateline KIRKLAND, Wash., Dec. 30, 2026 (GLOBE NEWSWIRE)." + TAIL),
    row(ticker="GH", cik="1576280", company="Guardant Health, Inc.",
        filing_url="https://www.businesswire.com/news/home/20261230506199/en/",
        filed="2026-12-30",
        matched_sentence="Guardant Health\u2019s management is scheduled to present and participate in a Q&A session "
                         "... on Monday, January 11, 2027, at 2:15 p.m. Pacific Time / 5:15 p.m. Eastern Time.",
        retrieved_at="2026-12-30T19:10:00Z",
        review_note="Nasdaq: GH (as stated); Mon Jan 11, 2027 2:15 p.m. PT / 5:15 p.m. ET (as stated); presenter not "
                    "named (management); the release names the upcoming 45th Annual J.P. Morgan Healthcare Conference "
                    "in San Francisco; dateline PALO ALTO, Calif.--(BUSINESS WIRE)--, published December 30, 2026, "
                    "8:00 AM EST per its financialcontent.com copy; read on Business Wire." + TAIL),
    row(ticker="NEO", cik="1077183", company="NeoGenomics, Inc.",
        filing_url="https://www.businesswire.com/news/home/20261228448027/en/",
        filed="2026-12-28",
        matched_sentence="NeoGenomics' management is scheduled to present and participate in a Q&A session ... on "
                         "Monday, January 11, 2027, at 4:30 pm PT / 7:30 pm ET",
        retrieved_at="2026-12-30T19:10:00Z",
        review_note="NASDAQ:NEO (as stated); Mon Jan 11, 2027 4:30 pm PT / 7:30 pm ET (as stated); presenter not named "
                    "(management); the release names the upcoming 45th Annual J.P. Morgan Healthcare Conference in San "
                    "Francisco; dateline FORT MYERS, Fla.--(BUSINESS WIRE)--, published December 28, 2026, 7:05 AM EST "
                    "per its financialcontent.com copy; read on Business Wire." + TAIL),
]

# (file, ticker, conference) -> fields to set
FIXES = {
    ("conference_presenters_VERIFIED_2026-12-11.csv", "AVZO", "JPM"): dict(
        matched_sentence="will present and host investor meetings at the 45th Annual J.P. Morgan Healthcare "
                         "Conference ... on Monday, January 11, 2027, in San Francisco, California. ... Presentation "
                         "Time: 5:15 p.m. PST",
        review_note_add=" 2026-12-30 (round d): re-read on Business Wire (stored 2026-12-11 07:11 UTC); the time "
                        "'Presentation Time: 5:15 p.m. PST' (= 8:15 p.m. ET) added to the sentence shown."),
    ("conference_presenters_VERIFIED_2026-12-28.csv", "CLYM", "JPM"): dict(
        matched_sentence="45th Annual J.P. Morgan Healthcare Conference ... Format: Presentation ... Date: Thursday, "
                         "January 14 ... Time: 9:00 ... 9:40 a.m. PST",
        review_note_add=" 2026-12-30 (round d): re-read on GlobeNewswire (stored 2026-12-29 13:00 UTC); the time "
                        "(9:00 to 9:40 a.m. PST = 12:00 to 12:40 p.m. ET) added to the sentence shown."),
    ("conference_presenters_VERIFIED_2026-12-28.csv", "UTHR", "JPM"): dict(
        filing_url="https://www.businesswire.com/news/home/20261228446912/en/",
        retrieved_at="2026-12-29T10:54:00Z",
        review_note_add=" 2026-12-30 (round d): the Yahoo Finance copy replaced by the Business Wire original; "
                        "presenter, day and time match."),
    ("conference_presenters_VERIFIED_2026-12-28.csv", "GEHC", "JPM"): dict(
        filing_url="https://www.businesswire.com/news/home/20261228231361/en/"
                   "GE-HealthCare-management-to-present-at-the-J.P.-Morgan-2027-Healthcare-Conference",
        retrieved_at="2026-12-30T05:43:00Z",
        review_note_add=" 2026-12-30 (round d): the BioSpace copy replaced by the Business Wire original; day and "
                        "time match."),
}

ENTRIES = [
    {"date": "2026-12-30", "page": "/conference/JPM",
     "was": "The JPM 2027 page showed Avenzo Therapeutics (AVZO) presenting on Monday, January 11, 2027 with no time.",
     "now": "It shows the time Avenzo's release gives: \"Presentation Time: 5:15 p.m. PST\" (8:15 p.m. ET).",
     "source": "https://www.businesswire.com/news/home/20261210145169/en/"},
    {"date": "2026-12-30", "page": "/conference/JPM",
     "was": "The JPM 2027 page showed Climb Bio (CLYM) presenting on Thursday, January 14 with no time.",
     "now": "It shows the time Climb Bio's release gives: 9:00 to 9:40 a.m. PST (12:00 to 12:40 p.m. ET).",
     "source": "https://www.globenewswire.com/news-release/2026/12/28/3427663/0/en/"
               "climb-bio-to-present-at-45th-annual-j-p-morgan-healthcare-conference.html"},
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


def fix_files():
    by_file = {}
    for (fn, tk, conf), f in FIXES.items():
        by_file.setdefault(fn, []).append((tk, conf, f))
    for fn, fixes in by_file.items():
        path = os.path.join(CO, fn)
        raw = io.open(path, encoding="utf-8", newline="").read()
        rd = csv.DictReader(io.StringIO(raw, newline=""))
        cols, rows = rd.fieldnames, list(rd)
        hits = 0
        for tk, conf, f in fixes:
            for r in rows:
                if r["ticker"] == tk and r["conference"] == conf:
                    hits += 1
                    for k, v in f.items():
                        if k == "review_note_add":
                            if v not in r["review_note"]:
                                r["review_note"] = r["review_note"] + v
                        else:
                            r[k] = v
        assert hits == len(fixes), f"{fn}: expected {len(fixes)} rows, found {hits}"
        term = "\r\n" if "\r\n" in raw else "\n"
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator=term)
        w.writeheader()
        for r in rows:
            w.writerow(r)
        if write_if(path, buf.getvalue()):
            print(f"updated {fn}")


def main():
    if write_if(OUT, render(ROWS, COLS)):
        print(f"wrote {os.path.relpath(OUT, HERE)} ({len(ROWS)} rows)")
    fix_files()
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) +
                                                   ("\n" if raw.endswith("\n") else ""))
        print(f"_corrections.json: {len(add)} entries")
    print("apply_1230d_conferences: done")


if __name__ == "__main__":
    main()

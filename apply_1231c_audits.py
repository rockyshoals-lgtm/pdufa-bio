#!/usr/bin/env python3
"""apply_1231c_audits.py -- OMW standing audits (devices, conferences, earnings), Dec 31, 2026 (Eastern). Idempotent.

Read 2026-12-31 about 20:00-21:30 UTC (3:00-4:30 PM ET). Stored-copy times are the fetch tool's, in UTC. Times are
as the releases print them. Facts only; not investment advice.

A. DEVICE APPROVALS (no data change)
   1. openFDA has not moved past its Dec 14 load.
      https://api.fda.gov/device/pma.json?search=decision_date:[20261201+TO+20261231]&sort=decision_date:desc&limit=8
      meta.last_updated "2026-12-14", 91 December PMA records, newest decision 2026-12-11 (same as round 1230d).
      _fda_devices.json (fetched 2026-12-31T17:54Z) ends at P240010S006, 2026-12-11; Galleri P260005 (Dec 15) is in
      device_fda_records_manual.json. Nothing to add or correct.
   2. FDA 2026 Device Approvals page,
      https://www.fda.gov/medical-devices/recently-approved-devices/2026-device-approvals : stored copy 2026-12-31
      12:57 UTC, "Content current as of 12/15/2026", one entry "Galleri - P260005" (12/15/2026), already listed.
   3. Company-announced, no FDA record yet (so no row; the manual file takes a row only from the FDA record page):
      Evolus (Nasdaq: EOLS) Evolysse Sculpt, Business Wire 20261228209217 ("has approved Evolysse Sculpt injectable
      hyaluronic acid (HA) gel product for cheek augmentation"; no date or PMA number); InspireMD original CGuard
      (Dec 28). Re-check when openFDA loads past Dec 14.
   4. device_milestones.json (13 company-expected rows on /devices): no decision announced for vCLAS (ADGM) or SSi
      Mantra (SSII) in searches; none of the 13 windows ends before Mar 31, 2027.
   5. Year turn: build_device_decisions.py showed "<year> runs through <date>" on /devices/decisions and "dated
      <year> through <date>" on the year page only while <year> was the Eastern year now. At midnight ET on Jan 1,
      2027 both would have dropped, and /devices/decisions/2026 would have read "109 device approvals and grants
      dated 2026" as if the year were complete, while openFDA stops at Dec 14. The builder now keeps the note for
      the newest year while it is this year or the year just ended (still_filling). Wording only; no fact changes,
      so no _corrections.json entry.

B. CONFERENCES
   Dates: J.P. Morgan page (stored 2026-12-31 14:23 UTC) "January 11-14, 2027", San Francisco, as listed. ASCO GI:
   asco.org/gi/dates-know still fails; Moscone Center event page "January 21-23, 2027", as listed. WORLDSymposium:
   main text "February 1-4, 2027: Research Meeting", sidebar "January 31 - February 4, 2027: Research Meeting" (as
   noted Dec 30; row Jan 31 to Feb 4 unchanged).
   1. JPM presenter rows not re-read on Dec 30 (round d) or Dec 31 (round b): all 36 re-read at their filing_url;
      day, date and time match the release in every row: A ABSI ATRC AXGN AZTA BDX BIIB CARL CDNA DRTS DSGN EW GILD
      GRAL GSK IBRX ICUI IMMX INCY IRD JAZZ JNJ MRNA NTRA PTCT REGN RGEN SABS SEPN SLS SRPT TLX VRTX VTRS ZBH ZTS.
      (INCY, SEPN, SRPT on BioSpace copies and PTCT on a Morningstar copy, as before; IMMX still gives no slot.)
   2. JNJ (VERIFIED_2026-12-11.csv): the sentence shown gave no time, though the release has one. Business Wire
      https://www.businesswire.com/news/home/20261209557146/en/ (stored 2026-12-11 07:05 UTC): "Management will
      participate in a Fireside Chat at 12:00 p.m. Eastern Time." matched_sentence gains it. One _corrections.json
      entry.
   3. Writes catalysts_out/conference_presenters_VERIFIED_2026-12-31c.csv: five JPM 2027 presenters, each read on
      the original Business Wire release:
      ABCL AbCellera, January 13, 2027 (no day or time given). https://www.businesswire.com/news/home/20261216018631/en/
      WGS  GeneDx, Wed Jan 13, 2027, 2:15 p.m. PT.  https://www.businesswire.com/news/home/20261230488072/en/
      CNMD CONMED, Tue Jan 12, 4:30 p.m. PT / 7:30 p.m. ET.  https://www.businesswire.com/news/home/20261230498453/en/
      LIVN LivaNova, Mon Jan 11, 2027, 7:30 a.m. PST.  https://www.businesswire.com/news/home/20261228850488/en/
      TMO  Thermo Fisher, Tue Jan 12, 2027, 12:45 p.m. ET.
           https://www.businesswire.com/news/home/20261228846917/en/Thermo-Fisher-Scientific-to-Present-at-the-J.P.-Morgan-2027-Healthcare-Conference
      Left out: Heartflow (HTFL, Wed Jan 13, 8:15 a.m. PT) and Treace (TMCI, Thu Jan 14, about 11:15 am ET): only the
      StockTitan copies could be read (GlobeNewswire's ReleaseNg links are closed to the fetch tool).

C. EARNINGS (no data change)
   All 22 report days Dec 31, 2026 to Feb 15, 2027 re-read on their sources; date, name, ticker and status as
   listed: JNJ Jan 26 (call 8:30 a.m. ET, release about 6:45 a.m. ET), TEVA Jan 27 (release 7:00 a.m. ET, call
   8:00 a.m. ET), RHHBY Jan 28 (release 07:00 CET, webinar 14:00 CET), SNY Jan 28, TAK Jan 28, DSNKY Jan 29
   (5:30-6:30 pm JST), REGN Jan 29 (before the open, call 8:30 a.m. ET), BMY Feb 2, MRK Feb 2, PFE Feb 2 (webcast
   10:00 a.m. EST), GSK Feb 3, NVO Feb 3, NVS Feb 3, BIIB Feb 4 (before the open, 8:30 a.m. ET), SGIOY Feb 5 (4:30pm
   JST), AZN Feb 9, CSLLY Feb 10, GMAB Feb 10 (after 5:00 PM CET, call 6:00 pm CET), CAMRF Feb 11, HNSBF Feb 11, IPSEY
   Feb 11, OTSKY Feb 12 (13:30 JST). No newly announced Q4 2026 report day for a tracked company found in searches
   (the daily newswire fetch last ran 2026-12-31 13:07 UTC). Year turn: /earnings built for 2026-12-31 and
   2027-01-01 differs only in the lede's "as of" date.
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2026-12-31c.csv")
CORR = os.path.join(HERE, "_corrections.json")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-31 audit agent (round c)"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time, "
        "or the read time where the tool gave none.")


def row(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


ROWS = [
    row(ticker="ABCL", cik="1703057", company="AbCellera Biologics Inc.",
        filing_url="https://www.businesswire.com/news/home/20261216018631/en/",
        filed="2026-12-30",
        matched_sentence="AbCellera (Nasdaq: ABCL) ... announced that it will present at the J.P. Morgan Healthcare "
                         "Conference on January 13, 2027.",
        retrieved_at="2026-12-31T21:00:00Z",
        review_note="Nasdaq: ABCL (as stated); January 13, 2027 (the release gives no day of the week and no time); "
                    "presenter not named; headline \"AbCellera to Present at the J.P. Morgan Healthcare Conference on "
                    "January 13, 2027\"; dateline VANCOUVER, British Columbia--(BUSINESS WIRE)-- (no date in the "
                    "dateline; StockTitan dates its copy December 30, 2026, 4:05 PM EST); read on Business Wire."
                    + TAIL),
    row(ticker="WGS", cik="1818331", company="GeneDx Holdings Corp.",
        filing_url="https://www.businesswire.com/news/home/20261230488072/en/",
        filed="2026-12-30",
        matched_sentence="company management will participate in the 45th Annual J.P. Morgan Healthcare Conference "
                         "from January 11-14 in San Francisco, CA. ... Company management will participate in a "
                         "presentation on Wednesday, January 13, 2027, at 2:15 p.m. PT.",
        retrieved_at="2026-12-31T21:00:00Z",
        review_note="Nasdaq: WGS (as stated); Wed Jan 13, 2027 2:15 p.m. PT (= 5:15 p.m. ET); presenter not named "
                    "(company management); headline \"GeneDx to Present at the J.P. Morgan 2027 Healthcare "
                    "Conference\"; dateline GAITHERSBURG, Md.--(BUSINESS WIRE)-- (StockTitan dates its copy December "
                    "30, 2026, 8:00 AM EST); read on Business Wire (a lead on Dec 30, when the page came back empty)."
                    + TAIL),
    row(ticker="CNMD", cik="816956", company="CONMED Corporation",
        filing_url="https://www.businesswire.com/news/home/20261230498453/en/",
        filed="2026-12-30",
        matched_sentence="which is being held January 11-14, 2027 at The Westin St. Francis Hotel in San Francisco, "
                         "CA. ... Management will present on Tuesday, January 12th at 4:30 p.m. Pacific Time (7:30 "
                         "p.m. Eastern Time).",
        retrieved_at="2026-12-31T05:41:00Z",
        review_note="NYSE: CNMD (as stated); Tue Jan 12, 2027 4:30 p.m. PT / 7:30 p.m. ET (as stated; the sentence "
                    "gives no year, the same release dates the conference January 11-14, 2027); presenter not named "
                    "(management); headline \"CONMED Corporation to Participate in the J.P. Morgan Healthcare "
                    "Conference\"; dateline LARGO, Fla.--(BUSINESS WIRE)-- (StockTitan dates its copy December 30, "
                    "2026, 4:05 PM EST); read on Business Wire." + TAIL),
    row(ticker="LIVN", cik="1639691", company="LivaNova PLC",
        filing_url="https://www.businesswire.com/news/home/20261228850488/en/",
        filed="2026-12-28",
        matched_sentence="LivaNova PLC (Nasdaq: LIVN) ... will present a general business update at the 45th Annual "
                         "J.P. Morgan Healthcare Conference in San Francisco ... on Monday, Jan. 11, 2027, at 7:30 a.m. "
                         "Pacific Standard Time.",
        retrieved_at="2026-12-31T06:08:00Z",
        review_note="Nasdaq: LIVN (as stated); Mon Jan 11, 2027 7:30 a.m. PST (= 10:30 a.m. ET); presenter not named "
                    "(the company); headline \"LivaNova to Present at J.P. Morgan Healthcare Conference in January\"; "
                    "dateline GLOUCESTER, England--(BUSINESS WIRE)-- (Yahoo Finance dates its copy December 28, 2026, "
                    "6:00 a.m. PT); read on Business Wire." + TAIL),
    row(ticker="TMO", cik="97745", company="Thermo Fisher Scientific Inc.",
        filing_url="https://www.businesswire.com/news/home/20261228846917/en/"
                   "Thermo-Fisher-Scientific-to-Present-at-the-J.P.-Morgan-2027-Healthcare-Conference",
        filed="2026-12-28",
        matched_sentence="Marc N. Casper, chairman and chief executive officer ... will present at the J.P. Morgan "
                         "2027 Healthcare Conference on Tuesday, January 12, 2027, at 12:45 p.m. (ET).",
        retrieved_at="2026-12-29T12:50:00Z",
        review_note="NYSE: TMO (as stated); Tue Jan 12, 2027 12:45 p.m. ET (= 9:45 a.m. PT); presenter Marc N. Casper, "
                    "chairman and chief executive officer; dateline WALTHAM, Mass.--(BUSINESS WIRE)-- (StockTitan "
                    "dates its copy December 28, 2026, 8:00 AM EST); read on Business Wire." + TAIL),
]

# (file, ticker, conference) -> fields to set
FIXES = {
    ("conference_presenters_VERIFIED_2026-12-11.csv", "JNJ", "JPM"): dict(
        matched_sentence="Johnson & Johnson (NYSE: JNJ) will present at the 45th Annual J.P. Morgan Healthcare "
                         "Conference ... on Monday, January 11th, 2027. ... Management will participate in a Fireside "
                         "Chat at 12:00 p.m. Eastern Time.",
        review_note_add=" 2026-12-31 (round c): re-read on Business Wire (stored 2026-12-11 07:05 UTC); the time "
                        "(Fireside Chat at 12:00 p.m. Eastern Time = 9:00 a.m. PT) added to the sentence shown."),
}

ENTRIES = [
    {"date": "2026-12-31", "page": "/conference/JPM",
     "was": "The JPM 2027 page showed Johnson & Johnson (JNJ) presenting on Monday, January 11, 2027 with no time.",
     "now": "It shows the time Johnson & Johnson's release gives: \"Management will participate in a Fireside Chat at "
            "12:00 p.m. Eastern Time.\"",
     "source": "https://www.businesswire.com/news/home/20261209557146/en/"},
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
    print("apply_1231c_audits: done")


if __name__ == "__main__":
    main()

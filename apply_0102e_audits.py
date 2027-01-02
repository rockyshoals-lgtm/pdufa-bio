#!/usr/bin/env python3
"""apply_0102e_audits.py -- OMW standing audits, round 12 (earnings, conferences, devices), Jan 1, 2027 (Eastern). Idempotent.

Read 2027-01-02 about 03:00-04:20 UTC (10:00-11:20 PM ET Jan 1; 7:00-8:20 PM PT Jan 1 on this machine's Pacific
clock, CLAUDE.md rule 1). Stored-copy times are the fetch tool's, in UTC. JPM session times are as the pages print
them (Pacific). Facts only; not investment advice. Round 0101e (apply_0101e_audits.py) ran about 17 hours earlier;
this round does not repeat its reads except where noted.

A. EARNINGS
   1. Name change, one _corrections.json entry (date 2027-01-01, the Eastern day of the fix):
      _earnings_manual.json names.SLGL = "Sol-Gel Therapeutics Ltd." (was the feed's "Sol-Gel Technologies").
      Source: Sol-Gel Form 6-K, EX-99.1, filed 2026-12-30 (stored copy 2026-12-31 08:35 UTC),
      https://www.sec.gov/Archives/edgar/data/1684693/000117891326005937/exhibit_99-1.htm
      "Sol-Gel Technologies, Ltd. (NASDAQ: SLGL) ... today announced that it has changed its corporate name to Sol-Gel
      Therapeutics Ltd." / "The Company's ordinary shares will begin trading on Nasdaq under its new corporate name
      effective December 31, 2026." / "will continue to trade on Nasdaq under the existing ticker symbol "SLGL"."
      Ticker unchanged, so no status or shown_tickers entry.
   2. No new company-announced Q4 2026 / full-year 2026 report day for a tracked ticker found. Searched: EDGAR full
      text (8-K/6-K, Dec 1, 2026-Jan 1, 2027) for "fourth quarter 2026" + "conference call" + "2027" (32 hits),
      "fourth quarter and full year 2026" + "2027" (12 hits), "financial calendar" + "February 2027" / "March 2027"
      (12 / 7 hits): only AVXL (fiscal Q4 results Dec 29, already on file), ARGX, NVO, AZN (already on file) and
      Ascendis (articles of association, no results day) among tracked tickers. Web searches for "to report fourth
      quarter" notices found only REGN, BMY, TEVA (already on file). Company pages read: Lilly, AbbVie and BioNTech IR
      pages failed to load; Astellas results library (no Q3 FY2026 date), Grifols (no date), Pharming (no calendar),
      Valneva's Euronext list (no 2027 calendar release).
   3. Re-read, as listed: MRK Feb 2, 2027 "Q4 2026 Earnings Call" (merck.com events page, no time printed); TAK Jan 28,
      2027 "Quarterly Results - Quarter 3 FY2026" (takeda.com events, stored 2027-01-01 07:48 UTC, no time).
      Not added: later days on the same pages (MRK Q1 2027 April 29, 2027; TAK Q4 FY2026 May 13, 2027), because
      add_manual keeps one entry per source URL per ticker and these are outside the Jan-Mar window (lead).

B. CONFERENCES
   Dates re-read on the organisers, all as listed: AACR Apr 2-7, 2027, Orange County Convention Center, Orlando
   (aacr.org, stored 2027-01-01 19:06 UTC); AAN May 1-5, 2027, Washington, DC, and online (aan.com); EULAR 9-12 June
   2027, Messe Berlin (congress.eular.org, stored 2027-01-01 08:12 UTC); ADA June 18-21, 2027, Walter E. Washington
   Convention Center (diabetes.org, stored 2027-01-01 22:53 UTC); ASH December 4-7, 2027, San Diego (hematology.org,
   stored 2027-01-02 01:10 UTC). Not readable tonight: asco.org (ASCO, ASCO GI), acc.org (maintenance page), esmo.org
   ESMO Congress 2027 page (no dates in the text the tool got).

   1. Writes catalysts_out/conference_presenters_VERIFIED_2027-01-02.csv, two JPM 2027 presenters, each from the
      company's own page:
      SNY   Sanofi, Mon Jan 11, 2027, 7:30am PST (= 10:30 AM ET); Belén Garijo (CEO), Paulo Fontoura (EVP, Head of R&D),
            François Roger (EVP, CFO), as the page names them. Sanofi's own 2027 event page (stored 2027-01-01 09:15 UTC)
            https://www.sanofi.com/en/investors/broker-conferences/j-p-morgan-2027-healthcare-conference
            (round 0101e found only the 2026 edition page; this 2027 page is new.)
      RHHBY Roche, Mon Jan 11, 2027, 08:00 PST (= 11:00 AM ET), San Francisco; presenter not named. Roche's investors
            page event list (stored 2027-01-01 23:12 UTC): "J.P. Morgan 2027 Healthcare Conference", "January 11, 2027
            at 08:00 PST | San Francisco, US".  https://www.roche.com/investors
      Left out: Medline (MDLN), Tue Jan 12, 2027 9:45 a.m. PST (newsroom.medline.com, Dec 21, 2026): a medical
      supplies maker and distributor; McKesson and Cardinal Health were left out in round 0101e as outside scope, so
      Medline waits for that scope call (lead). Intuitive (ISRG): its event-details page now prints "01/13/21" 8:40 AM
      PST (an older edition), the events list "01/13/27" with no month word; still no release (lead). Royalty Pharma
      (RPRX), Genmab (GMAB): no 2027 own-source time found. Sol-Gel (SLGL): its Dec 30 release names the 2027
      Dermatology Summit on Jan 10, "ahead of" JPM, not a JPM presentation.

C. DEVICES (no data change)
   openFDA pma.json still at its Dec 14 load (meta.last_updated "2026-12-14", 91 December records, newest 2026-12-11).
   FDA 2026 Device Approvals page: stored copy 2026-12-31 12:57 UTC, "Content current as of 12/15/2026", Galleri
   P260005 only (listed). FDA record pages: P240022 (Symatese, EVOLYSSE SMOOTH/FORM; supplements S001, S003-S005,
   S007; stored 2027-01-01 06:37 UTC) has no Sculpt entry; P240029 (InspireMD, CGuard Prime) is a Nov 16 stored copy.
   Evolus's own 8-K EX-99.1 filed Dec 31, 2026 (a8k1226ex991.htm) restates the Dec 29 approval announcement, no PMA
   number or FDA date. Both stay leads (repo rule: FDA record page only).
   2027 device timing search: EDGAR full text for "PMA approval" + "in 2027" (13 hits, Oct 1-Dec 31, 2026), "FDA
   approval" + "first quarter of 2027" + device (4 hits: EOLS, ADGM already listed, BFRI drug, BCDA already listed),
   "510(k) clearance" + "2027" (6 hits). Read: INSP (no PMA-2027 sentence), NYXH (none), SENS 10-Q and Q3 release (no
   Gemini timing), NPCE (none), NeuroOne (a 510(k) submission target by end of 2027, not a decision; not a milestone
   row). PLSE and FRNM 10-Qs were cut off before the hit. No new company-announced 2027 device decision timing.
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2027-01-02.csv")
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2027-01-01 (ET) audit agent (round 0102e)"
TAIL = (" CIK from sec_company_tickers.json in the repo (none for Roche, which does not file with the SEC); quotes are "
        "fragments returned by the fetch tool, joined with ' ... ' where the tool split a sentence; retrieved_at is "
        "the fetch tool's stored-copy time.")
PAGE = " Company page, not a press release (as TAK and ROIV in VERIFIED_2026-12-31d); filed = the day read."

ROWS = [
    dict(ticker="SNY", cik="1121404", company="Sanofi", conference="JPM", conf_start="2027-01-11", drug="",
         pres_type="presentation",
         filing_url="https://www.sanofi.com/en/investors/broker-conferences/j-p-morgan-2027-healthcare-conference",
         accession="", filed="2027-01-01",
         matched_sentence="45th Annual J.P. Morgan Healthcare Conference ... Monday, January 11th, 2027 ... 7:30am PST",
         retrieved_at="2027-01-01T09:15:00Z", reviewer=REV,
         review_note="Nasdaq: SNY (Sanofi ADS); Mon Jan 11, 2027 7:30am PST (= 10:30 AM ET), San Francisco; presenters "
                     "as the page names them: Belén Garijo, Chief Executive Officer; Paulo Fontoura, Executive Vice "
                     "President, Head of Research and Development; François Roger, Executive Vice President, Chief "
                     "Financial Officer. Sanofi's own event page for the 2027 edition (heading \"J.P. Morgan 2027 "
                     "Healthcare Conference\"); round 0101e found only the 2026 edition page." + PAGE + TAIL),
    dict(ticker="RHHBY", cik="", company="Roche Holding", conference="JPM", conf_start="2027-01-11", drug="",
         pres_type="presentation", filing_url="https://www.roche.com/investors", accession="", filed="2027-01-01",
         matched_sentence="J.P. Morgan 2027 Healthcare Conference ... January 11, 2027 at 08:00 PST | San Francisco, US",
         retrieved_at="2027-01-01T23:12:00Z", reviewer=REV,
         review_note="OTC: RHHBY (Roche ADR; the ticker the earnings pages track); Mon Jan 11, 2027 08:00 PST (= 11:00 "
                     "AM ET), as listed in the investor events list on Roche's own investors page; presenter not "
                     "named." + PAGE + TAIL),
]

NAMES = {"SLGL": "Sol-Gel Therapeutics Ltd."}
SRC_SLGL = "https://www.sec.gov/Archives/edgar/data/1684693/000117891326005937/exhibit_99-1.htm"
ENTRIES = [
    {"date": "2027-01-01", "page": "/earnings/SLGL",
     "was": "The SLGL earnings page named the company Sol-Gel Technologies. The company changed its corporate name to "
            "Sol-Gel Therapeutics Ltd., and its shares began trading on Nasdaq under the new name on December 31, 2026.",
     "now": "It names the company Sol-Gel Therapeutics Ltd. The ticker stays SLGL, as the company's release says.",
     "source": "Sol-Gel Form 6-K, exhibit 99.1, December 30, 2026: " + SRC_SLGL},
]


def dump(path, obj, raw):
    io.open(path, "w", encoding="utf-8").write(json.dumps(obj, indent=1, ensure_ascii=False) +
                                               ("\n" if raw.endswith("\n") else ""))


def main():
    # A. earnings name
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    names = m.setdefault("names", {})
    ch = [tk for tk, nm in NAMES.items() if names.get(tk) != nm]
    for tk in ch:
        names[tk] = NAMES[tk]
    if ch:
        dump(MANUAL, m, raw)
    print("_earnings_manual.json names:", ", ".join(ch) or "unchanged")
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("page"), e.get("date"), e.get("source")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["page"], e["date"], e["source"]) not in have]
    if add:
        c["entries"].extend(add)
        dump(CORR, c, raw)
    print(f"_corrections.json: {len(add)} entr{'y' if len(add) == 1 else 'ies'} added")
    # B. presenters
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)
    new = buf.getvalue()
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != new:
        io.open(OUT, "w", encoding="utf-8", newline="").write(new)
    print(f"{os.path.basename(OUT)}: {len(ROWS)} rows ({'unchanged' if old == new else 'written'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""apply_0102i_jpm.py -- OMW round 0102i: J.P. Morgan Healthcare Conference 2027 presenters for tracked tickers. Idempotent.

Read 2027-01-02 about 07:55-08:30 UTC (2:55-3:30 AM ET Jan 2; 11:55 PM Jan 1 to 12:30 AM Jan 2 PT on this machine's
Pacific clock, CLAUDE.md rule 1). Stored-copy times are the fetch tool's, in UTC. The conference runs Jan 11-14, 2027,
San Francisco; session times are as the company page prints them (PST), and Eastern = PST + 3 hours.
Facts only; not investment advice.

Scope: tickers that appear in pdufa_site_src/api/v1/dataset.mjs (the site's tracked tickers) with no JPM 2027 row yet in
any catalysts_out/conference_presenters_VERIFIED_*.csv (116 tickers already on file before this round). Only the
company's own release or IR page counts; the 2027 edition must be explicit.

1. Writes catalysts_out/conference_presenters_VERIFIED_2027-01-02i.csv, one JPM 2027 presenter:
   GMAB  Genmab A/S, Tue Jan 12, 2027, 8:15 AM PST (= 11:15 AM ET); presenter not named. Genmab's own investor event
         page (stored copy 2026-12-21 18:45 UTC):
         https://ir.genmab.com/events/event-details/45th-annual-jp-morgan-healthcare-conference
         Page words: title "45th Annual J.P. Morgan Healthcare Conference", date "Jan 12, 2027", time "8:15 AM PST";
         webcast link; no location field. Red team re-read 2027-01-02 about 08:05 UTC: full string "Jan 12, 2027 8:15 AM PST";
         the page's calendar link carries 20270112T161500Z (16:15 UTC = 8:15 AM PST = 11:15 AM ET). Rounds 0101e and 0102e found no 2027 own source for Genmab; this event page
         is it. Still trades: Genmab filed 18 Form 6-K documents on EDGAR Dec 1-16, 2026 (EDGAR full text lists them
         under "GENMAB A/S (GMAB, GNMSF)"); no Form 25 or 15-series filing naming Genmab June 1, 2026-Jan 2, 2027 (EDGAR
         full text, 0 hits); not in acquisitions.json. CIK 1434265 from sec_company_tickers.json in the repo.

Searched and not added (no own-source 2027 time for a tracked ticker):
   - EDGAR full text "J.P. Morgan Healthcare Conference", 8-K and 6-K, Dec 1, 2026-Jan 2, 2027: 8 hits (LH, SLS, AAPG
     on file; SLGL names the Dermatology Summit on Jan 10, not a JPM slot; OPTH 6-Ks of Dec 3 and Dec 7 say only that
     management "will be in San Francisco during the J.P. Morgan Healthcare Conference, January 11-14, 2027", not a
     presentation).
   - Lead lists compared (not sources): newscience.ac (156 companies, stored 2027-01-02 00:51 UTC), autumn.ai (154,
     updated Jan 1), founden-bot GitHub list (98, Dec 27). Every tracked ticker they name with a time is on file except
     GMAB (added here). Bayer (BAYRY) is listed for Tue Jan 12 with no time; Bayer's own investor events page copy
     still shows the 2026 edition only, so not added (lead).
   - Company IR event lists with no JPM 2027 entry yet: Alnylam (stored 2027-01-02 03:48 UTC, "no upcoming events"),
     Revolution Medicines (2027-01-01 08:49 UTC), Ionis ("More events are coming soon"). Intellia's JPM event page is
     the January 13, 2025 edition. Amgen 45th-edition event page, Ultragenyx, Lilly, AbbVie, Exelixis, BioNTech event
     pages did not load. Large US biopharma usually post JPM notices the week of Jan 4: re-run then.
"""
import csv
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2027-01-02i.csv")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2027-01-02 (ET) JPM agent (round 0102i)"
TAIL = (" CIK from sec_company_tickers.json in the repo; quotes are fragments returned by the fetch tool, joined with "
        "' ... ' where the tool split them; retrieved_at is the fetch tool's stored-copy time.")
PAGE = " Company events page, not a press release (as TAK and ROIV in VERIFIED_2026-12-31d); filed = the day read."

ROWS = [
    dict(ticker="GMAB", cik="1434265", company="Genmab A/S", conference="JPM", conf_start="2027-01-11", drug="",
         pres_type="presentation",
         filing_url="https://ir.genmab.com/events/event-details/45th-annual-jp-morgan-healthcare-conference",
         accession="", filed="2027-01-02",
         matched_sentence="45th Annual J.P. Morgan Healthcare Conference ... Jan 12, 2027 ... 8:15 AM PST",
         retrieved_at="2026-12-21T18:45:00Z", reviewer=REV,
         review_note="Nasdaq: GMAB (Genmab ADS); Tue Jan 12, 2027 8:15 AM PST (= 11:15 AM ET), as listed on Genmab's "
                     "own investor event page for the 45th edition (title \"45th Annual J.P. Morgan Healthcare "
                     "Conference\", date \"Jan 12, 2027\"); presenter not named; webcast link on the page; no location "
                     "field (the conference is in San Francisco). Rounds 0101e and 0102e found no 2027 own source "
                     "for Genmab. Still files 6-Ks as GMAB (Dec 1-16, 2026); no Form 25 or 15-series filing; not in "
                     "acquisitions.json." + PAGE + TAIL),
]


def main():
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)
    new = buf.getvalue()
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != new:
        io.open(OUT, "w", encoding="utf-8", newline="").write(new)
    print(f"{os.path.basename(OUT)}: {len(ROWS)} row(s) ({'unchanged' if old == new else 'written'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

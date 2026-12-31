# -*- coding: utf-8 -*-
"""apply_1231c_mining.py -- OMW Dec 31, 2026 (round c): sourced 2027 dates no page had (idempotent).

Read with WebFetch on 2026-12-31 between about 19:20 and 20:05 UTC (2:20 to 3:05 PM ET); this sandbox's clock reads UTC
(the site's builders run Pacific, CLAUDE.md rule 1), the dates below are as each source prints them, and stored-copy
times are the fetch tool's, in UTC. Every quote was copied from the source named. Facts only; not investment advice.

1. NEW READOUT ROW (company guidance):
   SLXN  readout_slxn_2027-03-31  SIL204 (siRNA), Phase 2/3 trial in locally advanced pancreatic cancer (LAPC), initial
         biomarker data. Silexion 8-K exhibit 99.1, "Grand Cayman, Cayman Islands, December 31, 2026" (accession
         0001178913-26-005954, filed 2026-12-31), headline "Silexion Therapeutics Announces Successful Completion of
         First Cohort Dosing in Phase 2/3 Clinical Trial of SIL204 in Locally Advanced Pancreatic Cancer":
           "Biomarker samples are being collected from treated patients, with initial biomarker data expected by the
            end of the first quarter of 2027, followed by initial CT-based tumor assessments."
         (the fetch tool returned the sentence in two consecutive pieces, split after "by the end of the"). Opening:
         "Silexion Therapeutics Corp. (NASDAQ: SLXN)". The release names no trial acronym or NCT number. Q1 -> quarter
         precision keyed to March 31, as readout_avxl_2027-03-31. No SLXN row before this one.

2. J.P. MORGAN 2027 PRESENTERS (writes catalysts_out/conference_presenters_VERIFIED_2026-12-31d.csv; build_conferences.py
   publishes every conference_presenters_VERIFIED_*.csv). Seven listed companies, none in an earlier VERIFIED file (LivaNova, GeneDx and AbCellera were
   also found here but went in with the audit pass, catalysts_out/conference_presenters_VERIFIED_2026-12-31c.csv):
   TAK   Takeda, Tue Jan 12, 2027, 2:15-2:55 pm PST. Takeda's own investor events page (as GSK's company-page row).
   ROIV  Roivant Sciences, Mon Jan 11, 2027, 8:15-8:55 AM PST. Roivant's own investor events page.
   TEM   Tempus AI, Mon Jan 11 (2027 conference), 10:30 a.m. PT. Tempus's own newsroom copy, dateline Dec 28, 2026.
   VCYT  Veracyte, Tue Jan 12, 2027, 9:00 a.m. PT. GlobeNewswire original, Dec 29, 2026.
   HTFL  Heartflow, Wed Jan 13, 2027, 8:15 a.m. PT / 11:15 a.m. ET. GlobeNewswire original, Dec 30, 2026.
   TMCI  Treace Medical Concepts, Thu Jan 14, 2027, approximately 11:15 am ET. GlobeNewswire original, Dec 30, 2026.
   CBLL  Ceribell, Wed Jan 13, 2027, 7:30 am PST. BioSpace copy of the GLOBE NEWSWIRE release (dateline Dec 28, 2026),
         as SEPN, INCY, SRPT and RGNX in conference_presenters_VERIFIED_2026-12-23.csv.

Checked, no row (r1231c/mining.md): Novartis (its event calendar lists "Jan 11 - 14, 2027 J.P. Morgan Healthcare
Conference 2027" at "08:15 PST" but the featured entry reads "January 11, 2026"; held until the page agrees with
itself). Merck and Genmab pages list no 2027 JPM entry; Royalty Pharma's "January 12" release is from 2021. EDGAR
full-text ("PDUFA", "target action date", 8-K/6-K/424B, Dec 1-31): every hit already on the site or decided (INO).
Federal Register FDA meeting notices since Dec 15: compounding, WRClear (private), troriluzole (on site). Elicio
(ELTX) January 2027 deck (8-K Dec 31): AMPLIFY-103 Phase 1 "readouts anticipated 3-6 months after study start"
(window, not a month or quarter). Oncolytics (ONCY) SITC Spring posters Feb 24-25, 2027 (translational posters).
Earnings: no tracked ticker announced a new January or February 2027 report day (Danaher is not tracked).

    python apply_1231c_mining.py [--dry-run]
"""
import csv
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CSV_OUT = os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_2026-12-31d.csv")
DRY = "--dry-run" in sys.argv
TODAY = eastern_today()
DAY = TODAY.isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ---------------------------------------------------------------- 1. readout row
SLXN_URL = "https://www.sec.gov/Archives/edgar/data/2022416/000117891326005954/exhibit_99-1.htm"
SLXN_Q = ("Biomarker samples are being collected from treated patients, with initial biomarker data expected by the end "
          "of the first quarter of 2027, followed by initial CT-based tumor assessments.")
SEC = "company guidance (SEC filing)"

# (rid, ticker, company, name, ta, program, trial, indication, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
#  extra _d)
G = [
 ("readout_slxn_2027-03-31", "SLXN", "Silexion Therapeutics Corp.",
  "SIL204 Phase 2/3 (locally advanced pancreatic cancer): initial biomarker data",
  "Oncology", "SIL204 (siRNA)", "Phase 2/3 clinical trial of SIL204 (dose escalation)",
  "Locally advanced pancreatic cancer (LAPC)",
  "2027-03-31", "quarter", "quarter", "2027-Q1", "by the end of the first quarter of 2027", "8-K exhibit 99.1",
  "2026-12-31", SLXN_Q, SLXN_URL,
  "initial biomarker data (followed by initial CT-based tumor assessments)",
  "The release (\u201cGrand Cayman, Cayman Islands, December 31, 2026\u201d) reports \u201cthe successful completion of "
  "dosing in the first patient cohort of its Phase 2/3 clinical trial of SIL204 in locally advanced pancreatic cancer "
  "(LAPC)\u201d and that \u201cSIL204 has been well tolerated to date, with no dose-limiting toxicities (DLTs) "
  "observed.\u201d It calls SIL204 \u201ca small interfering RNA (siRNA)\u201d. The Safety Review Committee meets "
  "\u201cin late January 2027\u201d on dose escalation, and the dose-escalation portion is expected to complete \u201cin "
  "the third quarter of 2027\u201d (neither is a data readout, so no row). The release gives no trial acronym or NCT "
  "number.",
  {"listing": ("Nasdaq: SLXN (Silexion 8-K exhibit 99.1, December 31, 2026: \u201cSilexion Therapeutics Corp. "
               "(NASDAQ: SLXN)\u201d)")}),
]

# ---------------------------------------------------------------- 2. JPM presenters
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-31 mining agent (round c)"
TAIL = (" CIK from sec_company_tickers.json in the repo; quotes are fragments returned by the fetch tool, joined with "
        "' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time, or the read time "
        "where the tool gave none.")
BIOSPACE = (" Read on BioSpace's press-release copy (the wire original was not reached), as SEPN, INCY, SRPT and RGNX in "
            "conference_presenters_VERIFIED_2026-12-23.csv.")


def prow(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


PRESENTERS = [
    prow(ticker="TAK", cik="1395064", company="Takeda Pharmaceutical Company Limited",
         filing_url="https://www.takeda.com/investors/events",
         filed="2026-12-31",
         matched_sentence="45th Annual J.P. Morgan Healthcare Conference (2:15 ... 2:55pm PST on January 12, 2027)",
         retrieved_at="2026-12-31T05:41:00Z",
         review_note="NYSE: TAK (Takeda ADS); Tue Jan 12, 2027 2:15-2:55 pm PST (= 5:15 pm ET), as listed on Takeda's "
                     "own investor events page; presenter not named. Company events page, not a press release (as "
                     "GSK's company-page row in VERIFIED_2026-12-11b); filed = the day read." + TAIL),
    prow(ticker="ROIV", cik="1635088", company="Roivant Sciences Ltd.",
         filing_url="https://investor.roivant.com/news-events/events",
         filed="2026-12-31",
         matched_sentence="J.P. Morgan 2027 Healthcare Conference ... January 11, 2027 from 8:15 AM to 8:55 AM PST",
         retrieved_at="2026-12-31T19:30:00Z",
         review_note="Nasdaq: ROIV; Mon Jan 11, 2027 8:15-8:55 AM PST (= 11:15 AM ET), the Roivant Sciences Ltd. "
                     "session listed under Upcoming on Roivant's own investor events page; presenter not named. Company "
                     "events page, not a press release; filed = the day read." + TAIL),
    prow(ticker="TEM", cik="1717115", company="Tempus AI, Inc.",
         filing_url="https://www.tempus.com/news/pr/tempus-to-present-at-the-2027-j-p-morgan-healthcare-conference/",
         filed="2026-12-28",
         matched_sentence="is scheduled to present and participate in a Q&A session on Monday, January 11, at 10:30 "
                          "a.m. Pacific Time",
         retrieved_at="2026-12-31T19:35:00Z",
         review_note="NASDAQ: TEM (as stated); Mon Jan 11, 2027 10:30 a.m. PT (= 1:30 p.m. ET; the sentence gives no "
                     "year, the headline reads \"Tempus to Present at the 2027 J.P. Morgan Healthcare Conference\"); "
                     "presenter Tempus Founder and CEO Eric Lefkofsky; dateline CHICAGO, December 28, 2026; read on "
                     "Tempus's own newsroom (Business Wire item 20261228169689)." + TAIL),
    prow(ticker="VCYT", cik="1384101", company="Veracyte, Inc.",
         filing_url="https://www.globenewswire.com/news-release/2026/12/29/3428017/0/en/veracyte-to-participate-in-the-j-p-morgan-2027-healthcare-conference.html",
         filed="2026-12-29",
         matched_sentence="management will present ... on Tuesday, January 12, 2027, at 9:00 a.m. Pacific Time",
         retrieved_at="2026-12-31T12:45:00Z",
         review_note="Nasdaq: VCYT (as stated); Tue Jan 12, 2027 9:00 a.m. PT (= 12:00 p.m. ET); presenter not named "
                     "(management); dateline SOUTH SAN FRANCISCO, Calif., Dec. 29, 2026 (GLOBE NEWSWIRE); headline "
                     "\"Veracyte to Participate in the J.P. Morgan 2027 Healthcare Conference\"." + TAIL),
    prow(ticker="HTFL", cik="1464521", company="Heartflow, Inc.",
         filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428647/0/en/heartflow-to-participate-in-the-45th-annual-j-p-morgan-healthcare-conference.html",
         filed="2026-12-30",
         matched_sentence="The presentation will take place in San Francisco on Wednesday, January 13, 2027, at 8:15 "
                          "a.m. PT / 11:15 a.m. ET.",
         retrieved_at="2026-12-31T14:38:00Z",
         review_note="Nasdaq: HTFL (as stated: \"Heartflow, Inc. (Heartflow) (Nasdaq: HTFL)\"); Wed Jan 13, 2027 8:15 "
                     "a.m. PT / 11:15 a.m. ET (as stated); presenter not named (\"members of management will participate "
                     "in a presentation and Q&A session\"); dateline SAN FRANCISCO, Dec. 30, 2026 (GLOBE NEWSWIRE)."
                     + TAIL),
    prow(ticker="TMCI", cik="1630627", company="Treace Medical Concepts, Inc.",
         filing_url="https://www.globenewswire.com/news-release/2026/12/30/3428655/0/en/treace-to-present-at-the-45th-annual-j-p-morgan-healthcare-conference.html",
         filed="2026-12-30",
         matched_sentence="on Thursday, January 14, 2027, beginning at approximately 11:15 am ET",
         retrieved_at="2026-12-30T23:02:00Z",
         review_note="NasdaqGS: TMCI (as stated); Thu Jan 14, 2027 approximately 11:15 am ET (= 8:15 am PT); fireside "
                     "chat, presenter not named; dateline PONTE VEDRA, Fla., Dec. 30, 2026 (GLOBE NEWSWIRE); headline "
                     "\"Treace to Present at the 45th Annual J.P Morgan Healthcare Conference\"." + TAIL),
    prow(ticker="CBLL", cik="1861107", company="Ceribell, Inc.",
         filing_url="https://www.biospace.com/press-releases/ceribell-to-participate-in-the-45th-annual-j-p-morgan-healthcare-conference",
         filed="2026-12-28",
         matched_sentence="The presentation will take place on Wednesday, January 13, 2027, at 7:30 am Pacific Standard "
                          "Time.",
         retrieved_at="2026-12-29T12:26:00Z",
         review_note="Nasdaq: CBLL (as stated); Wed Jan 13, 2027 7:30 am PST / 10:30 am EST (event details as stated); "
                     "presenter Jane Chao, Ph.D., co-founder and CEO; dateline SUNNYVALE, Calif., Dec. 28, 2026 (GLOBE "
                     "NEWSWIRE)." + BIOSPACE + TAIL),
]


def render_csv():
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in PRESENTERS:
        w.writerow(r)
    return buf.getvalue()


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    n = 0
    for (rid, tk, company, name, ta, program, trial, ind, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
         extra) in G:
        if rid in ids:
            continue
        assert rid.split("_", 2)[2].startswith(d) and label in quote, rid
        assert not any(r.get("t") == tk and (r.get("_d") or {}).get("program") == program and r.get("d") == d
                       for r in rows), rid
        known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
        company = company or (known or {}).get("company")
        assert company, tk
        row = {"id": rid, "t": tk, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
               "cap": (known or {}).get("cap") or "", "st": "Guided", "url": url, "ua": NOW,
               "_d": {"nct_id": None, "indication": ind, "market_cap_usd": None, "program": program, "trial": trial,
                      "guided_precision": gp, "guided_window": gw, "guided_label": label, "guided_form": form,
                      "guided_filed": filed, "guidance_text": quote, "source_url": url, "source": SEC,
                      "readout_described": desc, "date_quote": quote,
                      "red_team": (f"{DAY}: found by an OMW sweep of SEC filings (8-K and 6-K, Dec 15-31, 2026); quote, "
                                   f"program, timing and date copied from the company's own filing. {rt}"),
                      "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement "
                                                           f"({form} {filed})"}],
                      "ta_basis": f"indication named in company source: {ind}"}}
        row["_d"].update(extra)
        rows.append(row)
        ids.add(rid)
        n += 1
        print(f"  + {rid}: {tk} {d} ({dp}, {gp} {gw}) {label}")
    if n and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    print(f"{n} row(s) {'would be ' if DRY else ''}added")

    # presenters: never repeat a ticker already in an earlier VERIFIED file for this edition
    import glob
    seen = set()
    for f in glob.glob(os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_*.csv")):
        if os.path.abspath(f) == os.path.abspath(CSV_OUT):
            continue
        for r in csv.DictReader(io.open(f, encoding="utf-8-sig")):
            if r.get("conference") == "JPM" and str(r.get("conf_start", "")).startswith("2027"):
                seen.add(r.get("ticker"))
    dup = [p["ticker"] for p in PRESENTERS if p["ticker"] in seen]
    assert not dup, dup
    new = render_csv()
    old = io.open(CSV_OUT, encoding="utf-8").read() if os.path.exists(CSV_OUT) else None
    if old != new:
        if not DRY:
            io.open(CSV_OUT, "w", encoding="utf-8", newline="").write(new)
        print(f"{'would write' if DRY else 'wrote'} {os.path.relpath(CSV_OUT, HERE)} ({len(PRESENTERS)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

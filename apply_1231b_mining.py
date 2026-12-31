# -*- coding: utf-8 -*-
"""apply_1231b_mining.py -- OMW Dec 30, 2026 (after-close round): sourced 2027 dates no page had (idempotent).

Read with WebFetch on 2026-12-31 between about 01:15 and 02:45 UTC (Dec 30, 8:15 to 9:45 PM ET); the machine clock is
Pacific, the dates below are as each source prints them, and stored-copy times are the fetch tool's, in UTC. Every
quote was copied from the source named. Facts only; not investment advice.

1. NEW READOUT ROW (company guidance):
   CUVL  readout_cuvl_2027-12-31-cuv105  afamelanotide (SCENESSE), CUV105, non-registration Phase III study in vitiligo
         patients of darker skin types (Fitzpatrick III-VI), final results. Clinuvel 6-K exhibit 99.1, "Melbourne - 16
         December 2026" (accession 0001493152-26-056944, filed 2026-12-16), headline "SCENESSE (R) in vitiligo: CUV105
         topline results":
           "Final results from CUV105 are expected in the middle of 2027."
         The release calls CUV105 a "non-registration Phase III study (CUV105) of SCENESSE (R) (afamelanotide)" and
         reports topline: "there was no statistically significant difference in vitiligo patients' repigmentary
         response to afamelanotide and adjunct NB-UVB compared to NB-UVB monotherapy." Listing as printed: "ASX: CUV |
         Nasdaq: CUVL". "in the middle of 2027" -> year precision keyed to Dec 31, 2027, as readout_rmtx_2027-12-31-aria
         ("mid-2027"). No CUVL row before this one.

2. J.P. MORGAN 2027 PRESENTERS (writes catalysts_out/conference_presenters_VERIFIED_2026-12-31b.csv; build_conferences.py
   publishes every conference_presenters_VERIFIED_*.csv). Three listed companies, each read on the release:
   ALKS  Alkermes plc, Mon Jan 11, 2027, 11:15 a.m. PST (2:15 p.m. EST). Business Wire original,
         https://www.businesswire.com/news/home/20261227542641/en/Alkermes-to-Present-at-the-45th-Annual-J.P.-Morgan-Healthcare-Conference
         "The presentation will take place on Monday, Jan. 11, 2027 at 11:15 a.m. PST (2:15 p.m. EST/7:15 p.m. GMT)."
         Presenter: "Chief Executive Officer, Blair Jackson, will provide a corporate overview". StockTitan's copy is
         dated December 28, 2026, 4:00 PM EST.
   ALC   Alcon Inc., Tue Jan 12, 2027, 9:00 a.m. PST (12:00 p.m. ET). Business Wire original,
         https://www.businesswire.com/news/home/20261226654434/en/Alcon-to-Present-at-2027-Annual-J.P.-Morgan-Healthcare-Conference
         "Alcon (SIX/NYSE: ALC) CEO David Endicott will present at the 2027 J.P. Morgan Healthcare Conference" ... "on
         Tuesday, January 12, 2027, at 9:00 a.m. PST." StockTitan's copy is dated December 28, 2026, 4:30 PM EST.
   TMDX  TransMedics Group, Inc., Mon Jan 11, 2027, 7:30 a.m. PT / 10:30 a.m. ET. PR Newswire release read on
         PR Newswire original, https://www.prnewswire.com/news-releases/transmedics-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302975457.html
         "ANDOVER, Mass., Dec. 28, 2026 /PRNewswire/"; "The presentation will take place on Monday, January 11, 2027, at
         7:30 a.m. PT / 10:30 a.m. ET". Presenter not named (members of the management team).

Checked, no row (leads, r1231/mining_1231b.md): Clinuvel Board decision on the vitiligo program "in mid-January 2027"
(a corporate decision, not data); Molecular Partners (MOLN) "March 5, 2027 | Full Year 2026 results" (Q3 release
Oct 29, 2026; outside January and February); Optimi Health (OPTH, Nasdaq) Phase 2b "topline data expected in 2028";
Evolus (EOLS) Evolysse Sculpt (device; still no FDA record, openFDA updated through Dec 28 shows no PMA for it).
Earnings: no January or February 2027 report day newly announced by a tracked company was found beyond those on the
site (EDGAR full-text "fourth quarter and full year 2026" "conference call", 8-K and 6-K, Dec 10-31: no tracked
ticker; "financial calendar" "2027", 6-K, Oct 15 - Dec 31: MOLN only, March). FDA advisory committees: none new.

    python apply_1231b_mining.py [--dry-run]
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
CSV_OUT = os.path.join(HERE, "catalysts_out", "conference_presenters_VERIFIED_2026-12-31b.csv")
DRY = "--dry-run" in sys.argv
TODAY = eastern_today()
DAY = TODAY.isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ---------------------------------------------------------------- 1. readout row
CUVL_URL = "https://www.sec.gov/Archives/edgar/data/1290877/000149315226056944/ex99-1.htm"
CUVL_Q = "Final results from CUV105 are expected in the middle of 2027."
SEC = "company guidance (SEC filing)"

# (rid, ticker, company, name, ta, program, trial, indication, d, dp, gp, gw, label, form, filed, quote, url, desc, rt,
#  extra _d)
G = [
 ("readout_cuvl_2027-12-31-cuv105", "CUVL", "Clinuvel Pharmaceuticals Ltd",
  "afamelanotide (SCENESSE) CUV105 Phase III (vitiligo): final results",
  "Dermatology", "afamelanotide (SCENESSE)", "CUV105 (non-registration Phase III)",
  "Vitiligo in patients of darker skin types (Fitzpatrick III-VI)",
  "2027-12-31", "year", "year", "2027", "in the middle of 2027", "6-K exhibit 99.1", "2026-12-16", CUVL_Q, CUVL_URL,
  "final results",
  "The release (\u201cMelbourne \u2013 16 December 2026\u201d) calls CUV105 a \u201cnon-registration Phase III study "
  "(CUV105) of SCENESSE\u00ae (afamelanotide)\u201d and reports topline: \u201cthere was no statistically significant "
  "difference in vitiligo patients\u2019 repigmentary response to afamelanotide and adjunct NB-UVB compared to NB-UVB "
  "monotherapy.\u201d The company expects to publish its Board\u2019s decision on the vitiligo program in January 2027 "
  "(not a data readout, so no row).",
  {"listing": "Nasdaq: CUVL (Clinuvel 6-K exhibit 99.1, December 16, 2026: \u201cASX: CUV | Nasdaq: CUVL\u201d)"}),
]

# ---------------------------------------------------------------- 2. JPM presenters
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2026-12-31 sweep agent (round b)"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time.")


def prow(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


PRESENTERS = [
    prow(ticker="ALKS", cik="1520262", company="Alkermes plc",
         filing_url="https://www.businesswire.com/news/home/20261227542641/en/Alkermes-to-Present-at-the-45th-Annual-J.P.-Morgan-Healthcare-Conference",
         filed="2026-12-28",
         matched_sentence="The presentation will take place on Monday, Jan. 11, 2027 at 11:15 a.m. PST (2:15 p.m. "
                          "EST/7:15 p.m. GMT).",
         retrieved_at="2026-12-29T03:29:00Z",
         review_note="NASDAQ:ALKS (as stated); Mon Jan 11, 2027 11:15 a.m. PST / 2:15 p.m. EST (as stated); presenter "
                     "Blair Jackson, Chief Executive Officer (\"will provide a corporate overview\"); dateline DUBLIN--"
                     "(BUSINESS WIRE)-- (no date in the dateline; StockTitan dates its copy December 28, 2026, 4:00 PM "
                     "EST); read on Business Wire." + TAIL),
    prow(ticker="ALC", cik="1167379", company="Alcon Inc.",
         filing_url="https://www.businesswire.com/news/home/20261226654434/en/Alcon-to-Present-at-2027-Annual-J.P.-Morgan-Healthcare-Conference",
         filed="2026-12-28",
         matched_sentence="Alcon (SIX/NYSE: ALC) CEO David Endicott will present at the 2027 J.P. Morgan Healthcare "
                          "Conference ... on Tuesday, January 12, 2027, at 9:00 a.m. PST.",
         retrieved_at="2026-12-30T12:08:00Z",
         review_note="SIX/NYSE: ALC (as stated); Tue Jan 12, 2027 9:00 a.m. PST (= 12:00 p.m. ET); presenter David "
                     "Endicott, CEO; dateline GENEVA--(BUSINESS WIRE)-- (no date in the dateline; StockTitan dates its "
                     "copy December 28, 2026, 4:30 PM EST); read on Business Wire." + TAIL),
    prow(ticker="TMDX", cik="1756262", company="TransMedics Group, Inc.",
         filing_url="https://www.prnewswire.com/news-releases/transmedics-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302975457.html",
         filed="2026-12-28",
         matched_sentence="The presentation will take place on Monday, January 11, 2027, at 7:30 a.m. PT / 10:30 a.m. "
                          "ET",
         retrieved_at="2026-12-28T22:34:00Z",
         review_note="NASDAQ: TMDX (as stated); Mon Jan 11, 2027 7:30 a.m. PT / 10:30 a.m. ET (as stated); presenter "
                     "not named (members of the management team); dateline ANDOVER, Mass., Dec. 28, 2026 /PRNewswire/ "
                     "PR Newswire release read on PR Newswire's original." + TAIL),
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

    new = render_csv()
    old = io.open(CSV_OUT, encoding="utf-8").read() if os.path.exists(CSV_OUT) else None
    if old != new:
        if not DRY:
            io.open(CSV_OUT, "w", encoding="utf-8", newline="").write(new)
        print(f"{'would write' if DRY else 'wrote'} {os.path.relpath(CSV_OUT, HERE)} ({len(PRESENTERS)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""apply_0102f_readouts.py -- one company-stated 2027 readout pdufa.bio did not list, and one listed row re-sourced
to the company's newer SEC filing (OMW, Jan 2, 2027 ET).

Scope: companies already on pdufa.bio, readout windows from May 2027 onward, trials the site does not list yet or
newer company timing for trials it lists. Found by EDGAR full-text search (8-K and 6-K, Oct 1, 2026 to Jan 4,
2027: "third quarter of 2027", "fourth quarter of 2027" data, "second half of 2027" topline, "2H 2027", "2H27",
"H2 2027" data, "mid-2027" topline, "topline data" 2027 all three result pages, "topline" 2027 Dec 1 to Jan 4,
"data in the second half of 2027", "R&D Day" 2027, "investor day" 2027 data) and company-name searches.
Every filing was read with WebFetch on the Eastern day Jan 2, 2027 (the fetch tool served stored copies).
Quotes are the filings' own words. ClinicalTrials.gov records (read through the registry connector the same day)
are context only; the window is always the company's.

Added:
1. readout_stok_2027-09-30-emperor (Stoke Therapeutics, Nasdaq STOK). Zorevunersen (STK-001) Phase 3 EMPEROR,
   Dravet syndrome. 8-K exhibit 99.1 (dateline October 29, 2026, third quarter 2026 results):
   https://www.sec.gov/Archives/edgar/data/1623526/000119312526437775/stok-ex99_1.htm
   "a data readout is anticipated in the third quarter of 2027." Q3 2027. The release calls it "The Phase 3
   EMPEROR Study (NCT06872125)" and says enrollment of the 162-patient primary analysis population (U.S., U.K.,
   Japan) completed in June 2026. Biogen's row readout_biib_2027-09-30 lists the same trial from Biogen's own
   release (Biogen holds rest-of-world rights; Stoke holds U.S., Canada and Mexico and runs the study), and its
   red-team note says "may duplicate a STOK row": Stoke had no EMPEROR row. EDGAR full-text search for
   zorevunersen, Nov 1, 2026 to Jan 4, 2027: only Stoke's 10-Q of Nov 3, 2026. Registry NCT06872125 (Phase 3,
   Active, not recruiting, sponsor Stoke, enrollment 170 estimated, primary completion 2027-03 estimated).

Updated (window unchanged, so no _corrections.json entry: nothing published was wrong):
2. readout_abvx_2027-12-31 (Abivax, Nasdaq ABVX). Obefazimod Phase 2b ENHANCE-CD induction trial. Re-sourced from
   the company's Sept 21, 2026 release to its newer Q3 2026 results release, furnished on Form 6-K (dateline
   "PARIS, France - December 14, 2026 - 10:05 PM CET"):
   https://www.sec.gov/Archives/edgar/data/1956827/000195682726000031/a6-kpressreleaseq32026fina.htm
   The milestone line is word for word the row's quote ("Mid-2027" ... "Topline results from the Phase 2b
   ENHANCE-CD induction trial evaluating obefazimod in CD"), so the quote, label and date stay; the source link,
   form and filed date move to the newer filing.

Rejected and read-only filings are listed in the notes file (r0102f/readouts.md).

Idempotent. Facts only, not investment advice. RULE 1: dates are the companies' own calendar words; the read day
is the Eastern day, Jan 2, 2027 (read ~05:30-07:30 UTC Jan 2 = 12:30-2:30 AM ET, 9:30-11:30 PM PT Jan 1).
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T07:30:00Z"
SWEEP = (f"{DAY}: found by an OMW sweep of SEC filings (EDGAR full text, 8-K and 6-K, Oct 1, 2026 to Jan 4, "
         "2027); quote, program, timing and date copied from the company's own filing. ")

PRECISION = {"quarter": ("quarter", "quarter"), "half": ("year", "half"), "year": ("year", "year")}


def row(rid, t, company, d, prec, window, label, name, ta, url, form, filed, quote, described, indication,
        program, trial, red, listing, registry, extra=None):
    dp, gp = PRECISION[prec]
    dd = {
        "nct_id": None,
        "indication": indication,
        "market_cap_usd": None,
        "program": program,
        "trial": trial,
        "guided_precision": gp,
        "guided_window": window,
        "guided_label": label,
        "guided_form": form,
        "guided_filed": filed,
        "guidance_text": quote,
        "source_url": url,
        "source": "company guidance (SEC filing)",
        "readout_described": described,
        "date_quote": quote,
        "red_team": SWEEP + red,
        "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement ({form} {filed})"}],
        "ta_basis": f"indication named in company source: {indication}",
        "listing": listing,
        "registry_context": dict(registry, checked=DAY,
                                 note="context only; the row's window is the company's statement"),
    }
    dd.update(extra or {})
    return {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
            "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


STOK_URL = "https://www.sec.gov/Archives/edgar/data/1623526/000119312526437775/stok-ex99_1.htm"

ROWS = [
    row("readout_stok_2027-09-30-emperor", "STOK", "Stoke Therapeutics, Inc.", "2027-09-30", "quarter", "2027-Q3",
        "in the third quarter of 2027", "zorevunersen (STK-001) Phase 3 EMPEROR data readout (Dravet syndrome)",
        "CNS", STOK_URL, "8-K exhibit 99.1 (third quarter 2026 results)", "2026-10-29",
        "a data readout is anticipated in the third quarter of 2027.",
        "data readout from the primary analysis population", "Dravet syndrome", "zorevunersen (STK-001)",
        "EMPEROR (Phase 3, NCT06872125)",
        "The release (\u201cBEDFORD, Mass., October 29, 2026\u201d) says enrollment of the 162 patients in the "
        "primary analysis population (U.S., U.K. and Japan) completed in June 2026 and that \u201ca data readout "
        "from these patients is anticipated in the third quarter of 2027\u201d; its \u201cAbout the Phase 3 EMPEROR "
        "Study\u201d paragraph names \u201cThe Phase 3 EMPEROR Study (NCT06872125)\u201d, a global, double-blind, "
        "sham-controlled study with a Week 28 primary endpoint in the U.S.; Europe and China finished enrolling in "
        "August and October 2026. The CEO quote reads \u201cWe look forward to the Phase 3 data readout in the "
        "third quarter of 2027\u201d. Stoke develops zorevunersen with Biogen (Stoke: U.S., Canada, Mexico; Biogen: "
        "rest of world); Biogen's own row readout_biib_2027-09-30 gives the same quarter from Biogen's release. "
        "EDGAR full-text search for zorevunersen, Nov 1, 2026 to Jan 4, 2027: only Stoke's 10-Q of Nov 3, 2026; no "
        f"later timing. ClinicalTrials.gov NCT06872125 (read {DAY}): Phase 3, Active, not recruiting, sponsor "
        "Stoke, enrollment 170 (estimated), primary completion 2027-03 (estimated, record verified 2026-08).",
        "Nasdaq: STOK (Stoke 8-K exhibit 99.1, October 29, 2026: \u201cStoke Therapeutics, Inc. (Nasdaq: "
        "STOK)\u201d)",
        {"nct": "NCT06872125", "phase": "PHASE3", "sponsor": "Stoke Therapeutics, Inc",
         "status": "ACTIVE_NOT_RECRUITING", "pcd": "2027-03"},
        extra={"partner_row": {"id": "readout_biib_2027-09-30",
                               "note": "same trial listed under Biogen (partner) from Biogen's own release"}}),
]

ABVX_ID = "readout_abvx_2027-12-31"
ABVX_URL = "https://www.sec.gov/Archives/edgar/data/1956827/000195682726000031/a6-kpressreleaseq32026fina.htm"
ABVX_FORM = "6-K exhibit (third quarter 2026 results release)"
ABVX_FILED = "2026-12-14"
ABVX_OLD_URL = ("https://ir.abivax.com/news-releases/news-release-details/"
                "abivax-presents-business-updates-and-first-half-2026-financial")

ENTRIES = []
_UNUSED_ENTRIES = [{
    "date": DAY,
    "page": "/ticker/ABVX",
    "was": ("Abivax's obefazimod Phase 2b ENHANCE-CD induction topline was listed as expected \u201cMid-2027\u201d, "
            "sourced to its September 21, 2026 release."),
    "now": ("Abivax's newer third quarter 2026 results release of December 14, 2026 (furnished to the SEC on Form "
            "6-K) repeats the same milestone word for word. The row now cites that filing; the mid-2027 timing and "
            "the year window are unchanged."),
    "source": ABVX_URL,
}]


def update_abvx(r):
    d = r["_d"]
    if d.get("source_url") == ABVX_URL:
        return False
    assert d.get("source_url") == ABVX_OLD_URL, d.get("source_url")
    assert d.get("guidance_text", "").startswith("Mid-2027") and "ENHANCE-CD induction trial" in d["guidance_text"]
    assert r["d"] == "2027-12-31"
    r["url"] = ABVX_URL
    r["ua"] = UA
    d["source_url"] = ABVX_URL
    d["source"] = "company guidance (SEC filing)"
    d["guided_form"] = ABVX_FORM
    d["guided_filed"] = ABVX_FILED
    d["prior_source"] = {"url": ABVX_OLD_URL, "filed": "2026-09-21", "form": "press release"}
    d["date_history"].append({
        "date": r["d"], "changed": DAY,
        "why": ("Re-sourced to the company's newer statement (6-K, Q3 2026 results release, December 14, 2026), "
                "which repeats the milestone word for word; was the September 21, 2026 release; window unchanged.")})
    d["red_team"] = (f"{DAY}: re-read Abivax's Q3 2026 results release (6-K; Paris, December 14, 2026, 10:05 PM "
                     "CET; Euronext Paris and Nasdaq: ABVX): it lists one 2027 readout, the same ENHANCE-CD line. "
                     + d.get("red_team", ""))
    return True


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for r in ROWS:
        if r["id"] in ids:
            continue
        # no other 2027+ row for the same ticker and trial
        tr = r["_d"]["trial"].split()[0].lower()
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and x["d"] >= "2027-01-01"
                       and tr in json.dumps(x).lower() for x in rows), r["id"]
        q = r["_d"]["guidance_text"]
        blob = json.dumps(r, ensure_ascii=False)
        assert r["d"][:4] in q and "\u2014" not in blob and "\u2013" not in blob, r["id"]
        assert "\x08" not in blob
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    for r in rows:
        if r["id"] == ABVX_ID and update_abvx(r):
            ch.append(f"~ {ABVX_ID} (re-sourced to 6-K Dec 14, 2026)")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add and not DRY:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) +
                                                  ("\n" if raw.endswith("\n") else ""))
    for x in ch:
        print("  " + x)
    print(f"{len(ch)} change(s), {len(add)} correction(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

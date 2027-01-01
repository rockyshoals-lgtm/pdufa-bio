# -*- coding: utf-8 -*-
"""apply_0101a_mining.py -- OMW Jan 1, 2027 (ET) mining pass: one new 2027 readout row, one readout result the site
lacked, and one fix to a published result date (idempotent).

Read with WebFetch on 2027-01-01 between about 04:05 and 04:40 UTC (Dec 31, 2026, 11:05 to 11:40 PM ET; this sandbox's
clock reads UTC, the site's builders run Pacific, CLAUDE.md rule 1). Dates below are as each source prints them; stored
copy times are the fetch tool's, in UTC. Every quote was copied from the source named. Facts only; not investment advice.

1. NEW READOUT ROW (company guidance):
   OKYO  readout_okyo_2027-12-31-neptune  urcosimod (formerly OK-101) ophthalmic solution, Phase 3 NEPTUNE trial in
         neuropathic corneal pain (NCP), topline results. OKYO Pharma 6-K exhibit 99.1, "LONDON and NEW YORK, NY,
         December 31, 2026", headline "OKYO Pharma Interim Results for the Six Months Ended 30 September 2026" (accession
         0001493152-26-059057, filed 2026-12-31):
           "We anticipate top line results from this trial at the end of 2027."
           "Full enrolment is expected mid-2027."
         Same filing: "listed on the NASDAQ Capital Market (NASDAQ: OKYO)". The Dec 16, 2026 release (6-K exhibit
         99.1, accession 0001493152-26-056952) said "remain on track to deliver topline data by the end of 2027", named
         the trial "NEPTUNE ( Neuropathic Eye Pain Treatment with Urcosimod & Nerve Evaluation)" and pointed to
         NCT07838506. ClinicalTrials.gov NCT07838506 (read 2027-01-01): acronym NEPTUNE, Phase 3, Recruiting, condition
         Neuropathic Corneal Pain, sponsor Okyo Pharma Ltd, enrollment 111 (estimated), primary completion 2027-05
         (estimated). The company's statement sets the row ("end of 2027" -> year precision keyed to Dec 31, as
         readout_sls_2027-12-31-regal-analyses). No OKYO row before this one.

2. READOUT RESULT (found here too; recorded by apply_0101a_sweep.py in this batch, not by this script):
   OCS   readout_ocs_2026-12-31 (d 2027-01-31, guided "topline results are expected by the beginning of January 2027").
         Oculis 6-K exhibit 99.1, "ZUG, Switzerland, December 31, 2026" (no time printed; accession
         0001193125-26-516440), headline "Oculis Announces Topline Results from PREDICT-1 Trial of Licaminlimab in Dry
         Eye Disease": "today announced topline results from its PREDICT-1 genotype-guided registrational trial in dry
         eye disease (DED)"; the primary endpoint (change from baseline to Day 29 in TNFR1 genotype-positive patients)
         was not met, and "the key secondary endpoint in the overall study population was also not met."
         -> _d.resolution sponsor_release (reviewed), and a readout_reported_manual.json entry (outcome "primary
         endpoint not met", as readout_tenx_2026-08-31 and readout_mnov_2026-12-31) so /readouts stops listing it as
         ahead. No /corrections entry: the guidance shown was the company's and nothing published was wrong.

3. FIX TO A PUBLISHED RESULT DATE:
   ELTX  readout_eltx_2026-11-15 (ELI-002 7P, AMPLIFY-7P, NCT05726864). /ticker/ELTX showed "Results released Oct 23,
         2026" linking the ESMO late-breaker release. Elicio first reported the Phase 2 AMPLIFY-7P results on June 15,
         2026: 8-K exhibit 99.1 (accession 0001601485-26-000046), "BOSTON, Mass., June 15, 2026 (GLOBE NEWSWIRE)",
         headline "Elicio Therapeutics Reports Results from Phase 2 AMPLIFY-7P Study and Outlines Refined Phase 3
         Development Strategy for ELI-002 7P in Adjuvant Pancreatic Cancer": "The AMPLIFY-7P study did not meet its
         pre-specified primary DFS endpoint in the intent-to-treat population." The Dec 11 review had noted "an earlier
         sponsor release on this result may exist"; this is it. Elicio's January 2027 corporate deck (8-K exhibit
         99.1, Dec 31, 2026, accession 0001601485-26-000074) still reads "Primary DFS Endpoint Not Met in ITT
         Population" and gives no new AMPLIFY-7P readout timing; its only new trial timing is the Phase 1 mPDAC study
         "with readouts anticipated 3-6 months after study start" (a window, no row).
         -> _d.resolution moved to the June 15 release (the Oct 23 release kept as later_release), a
         readout_reported_manual.json entry, and one _corrections.json entry (/ticker/ELTX).

Checked, no row (r0101/mining.md): EDGAR full-text 8-K/6-K Dec 28 to Jan 1 for "topline"/"top-line"/"readout"/
"initial data"/"mid-2027"/"first quarter of 2027"/"first half of 2027"/"second half of 2027" with 2027, "PDUFA",
"action date", "advisory committee": SLS, RFL, AVXL, DRTS, SLXN, COGT, BFRI, INO already on the site; HOWL (Ambros)
CRPS-RISE topline 2028 (row exists); OAKH BEACON topline early 2029; SKYE/Redx 2028; MIRA first patient H1 2027
(not a readout); NSPR CGuard Prime 135 reintroduction H1 2027 (commercial); MTXL SAD/MAD start late 2027 (not a
readout); VRXA, TCRT, QTEX: no dated readout; BETRF is OTC only. Federal Register FDA meeting notices since Dec 10:
compounding, WRClear (private), troriluzole (on site).

    python apply_0101a_mining.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
REPORTED = os.path.join(HERE, "readout_reported_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-01"          # the Eastern day these were read and fixed (fixed so a rerun writes the same)
UA = "2027-01-01T04:40:00Z"

# ---------------------------------------------------------------- 1. OKYO
OKYO_URL = "https://www.sec.gov/Archives/edgar/data/1849296/000149315226059057/ex99-1.htm"
OKYO_DEC16 = "https://www.sec.gov/Archives/edgar/data/1849296/000149315226056952/ex99-1.htm"
OKYO_Q = "We anticipate top line results from this trial at the end of 2027."
OKYO_ROW = {
    "id": "readout_okyo_2027-12-31-neptune", "t": "OKYO", "company": "OKYO Pharma Ltd", "d": "2027-12-31",
    "dp": "year", "name": "urcosimod Phase 3 NEPTUNE topline results (neuropathic corneal pain)", "type": "Readout",
    "ta": "Ophthalmology", "cap": "", "st": "Guided", "url": OKYO_URL, "ua": UA,
    "_d": {
        "nct_id": None,
        "indication": "Neuropathic corneal pain (NCP)",
        "market_cap_usd": None,
        "program": "urcosimod (formerly OK-101) ophthalmic solution",
        "trial": "NEPTUNE (Phase 3, NCT07838506)",
        "guided_precision": "year",
        "guided_window": "2027",
        "guided_label": "at the end of 2027",
        "guided_form": "6-K exhibit 99.1 (six-month results)",
        "guided_filed": "2026-12-31",
        "guidance_text": OKYO_Q,
        "source_url": OKYO_URL,
        "source": "company guidance (SEC filing)",
        "readout_described": "topline results",
        "date_quote": OKYO_Q,
        "red_team": (
            f"{DAY}: found by an OMW sweep of SEC filings (8-K and 6-K, Dec 28, 2026 to Jan 1, 2027); quote, program, "
            "timing and date copied from the company's own filing (\u201cLONDON and NEW YORK, NY, December 31, 2026\u201d, "
            "headline \u201cOKYO Pharma Interim Results for the Six Months Ended 30 September 2026\u201d). The same "
            "release says \u201cFull enrolment is expected mid-2027.\u201d and \u201cThe clinical trial has initiated in "
            "the United States.\u201d The Dec 16, 2026 release (6-K exhibit 99.1) said the company remains \u201con track "
            "to deliver topline data by the end of 2027\u201d, expands NEPTUNE as \u201cNeuropathic Eye Pain Treatment "
            "with Urcosimod & Nerve Evaluation\u201d and names NCT07838506. ClinicalTrials.gov NCT07838506 (read "
            f"{DAY}): Phase 3, Recruiting, Neuropathic Corneal Pain, enrollment 111 (estimated), primary completion "
            "2027-05 (estimated); the row follows the company's statement for the topline."),
        "date_history": [{"date": "2027-12-31",
                          "note": f"created {DAY} from the company's own statement (6-K exhibit 99.1 2026-12-31)"}],
        "ta_basis": "indication named in company source: Neuropathic corneal pain (NCP)",
        "listing": ("NASDAQ Capital Market: OKYO (OKYO Pharma 6-K exhibit 99.1, December 31, 2026: \u201clisted on the "
                    "NASDAQ Capital Market (NASDAQ: OKYO)\u201d)"),
        "prior_statement": {"date": "2026-12-16", "url": OKYO_DEC16,
                            "quote": "remain on track to deliver topline data by the end of 2027"},
    },
}

# ---------------------------------------------------------------- 2. OCS
OCS_ID = "readout_ocs_2026-12-31"
OCS_URL = "https://www.sec.gov/Archives/edgar/data/1953530/000119312526516440/ocs-ex99_1.htm"
OCS_HEAD = "Oculis Announces Topline Results from PREDICT-1 Trial of Licaminlimab in Dry Eye Disease"
OCS_RES = {
    "state": "sponsor_release", "date": "2026-12-31", "headline": OCS_HEAD, "url": OCS_URL,
    "quote": "the key secondary endpoint in the overall study population was also not met.",
    "checked": DAY, "reviewed": DAY,
    "basis": ("read by hand 2027-01-01 (Eastern): Oculis 6-K exhibit 99.1, \u201cZUG, Switzerland, December 31, "
              "2026\u201d (no time printed), \u201ctoday announced topline results from its PREDICT-1 genotype-guided "
              "registrational trial in dry eye disease (DED)\u201d; the primary endpoint (change from baseline to Day "
              "29 in TNFR1 genotype-positive patients) and the key secondary endpoint in the overall population were "
              "not met, per the release"),
}
OCS_REP = {
    "id": OCS_ID, "t": "OCS", "drug": "Licaminlimab",
    "reported_date": "2026-12-31",
    "outcome": "primary endpoint not met",
    "summary": ("Oculis reported this readout on 2026-12-31: \u201cOculis Announces Topline Results from PREDICT-1 Trial "
                "of Licaminlimab in Dry Eye Disease\u201d (Oculis release (6-K exhibit 99.1), Zug, Switzerland, "
                "December 31, 2026 (no time printed)). Per the company, PREDICT-1 did not meet its primary endpoint of "
                "change from baseline to Day 29 in TNFR1 genotype-positive patients, and \u201cthe key secondary "
                "endpoint in the overall study population was also not met.\u201d"),
    "source_url": OCS_URL,
    "guided_window": "2027-01",
    "note": "OMW 2027-01-01 mining pass: release found by SEC full-text search (6-K, Dec 31, 2026)",
}

# ---------------------------------------------------------------- 3. ELTX
ELTX_ID = "readout_eltx_2026-11-15"
ELTX_URL = "https://www.sec.gov/Archives/edgar/data/1601485/000160148526000046/a2026-06x15xxeltxxxph2re.htm"
ELTX_HEAD = ("Elicio Therapeutics Reports Results from Phase 2 AMPLIFY-7P Study and Outlines Refined Phase 3 "
             "Development Strategy for ELI-002 7P in Adjuvant Pancreatic Cancer")
ELTX_Q = "The AMPLIFY-7P study did not meet its pre-specified primary DFS endpoint in the intent-to-treat population."
ELTX_OLD_URL = ("https://elicio.com/press_releases/elicio-therapeutics-presents-late-breaking-phase-2-amplify-7p-results-"
                "at-esmo-congress-2026-and-announces-simultaneous-publication-in-nature-medicine/")
ELTX_RES = {
    "state": "sponsor_release", "date": "2026-06-15", "headline": ELTX_HEAD, "url": ELTX_URL, "quote": ELTX_Q,
    "checked": DAY, "reviewed": DAY,
    "basis": ("read by hand 2027-01-01 (Eastern): Elicio 8-K exhibit 99.1, \u201cBOSTON, Mass., June 15, 2026 (GLOBE "
              "NEWSWIRE)\u201d (no time printed; conference call 8:30 AM ET that day), \u201ctoday reported results "
              "from its randomized Phase 2 AMPLIFY-7P study\u201d; names NCT05726864. This is the first sponsor release "
              "of the result; the row had pointed at the Oct 23, 2026 ESMO release (kept as later_release). Elicio's "
              "January 2027 deck (8-K, Dec 31, 2026) still reads \u201cPrimary DFS Endpoint Not Met in ITT "
              "Population\u201d and gives no new AMPLIFY-7P readout timing"),
    "later_release": {
        "date": "2026-10-23", "url": ELTX_OLD_URL,
        "headline": ("Elicio Therapeutics Presents Late-Breaking Phase 2 AMPLIFY-7P Results at ESMO Congress 2026 and "
                     "Announces Simultaneous Publication in Nature Medicine"),
    },
}
ELTX_REP = {
    "id": ELTX_ID, "t": "ELTX", "drug": "ELI-002 7P",
    "reported_date": "2026-06-15",
    "outcome": "primary endpoint not met",
    "summary": ("Elicio reported this readout on 2026-06-15: \u201c" + ELTX_HEAD + "\u201d (Elicio release (8-K exhibit "
                "99.1), Boston, June 15, 2026 (GLOBE NEWSWIRE; no time printed)). Per the company, \u201c" + ELTX_Q +
                "\u201d Full results were presented at ESMO 2026 on October 23, 2026."),
    "source_url": ELTX_URL,
    "guided_window": "2026-04",
    "note": "OMW 2027-01-01 mining pass: first sponsor release of the result (the row had pointed at the Oct 23 release)",
}
ELTX_CORR = {
    "date": DAY,
    "page": "/ticker/ELTX",
    "was": ("The Elicio (ELTX) page said the ELI-002 7P Phase 2 AMPLIFY-7P results were released Oct 23, 2026, linking "
            "the ESMO presentation release."),
    "now": ("It says the results were released June 15, 2026, the day Elicio reported that AMPLIFY-7P did not meet its "
            "primary disease-free survival endpoint, and links that release. The Oct 23, 2026 release presented the "
            "full results at ESMO."),
    "source": ELTX_URL,
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    by = {r["id"]: r for r in rows}
    ch = []

    # 1. OKYO row
    if OKYO_ROW["id"] not in by:
        assert not any(r.get("t") == "OKYO" and "NEPTUNE" in json.dumps(r) for r in rows)
        assert OKYO_ROW["_d"]["guided_label"].replace("at the end of ", "end of ") in OKYO_Q
        rows.append(json.loads(json.dumps(OKYO_ROW)))
        ch.append(f"+ {OKYO_ROW['id']}")

    # 2. OCS: recorded by apply_0101a_sweep.py (the sweep pass found the same Dec 31 release); not repeated here.

    # 3. ELTX resolution date
    r = by[ELTX_ID]
    assert r["t"] == "ELTX" and r["type"] == "Readout"
    dd = r.setdefault("_d", {})
    old = dd.get("resolution") or {}
    if old != ELTX_RES:
        assert old.get("date") in ("2026-10-23", "2026-06-15"), old
        dd["resolution"] = json.loads(json.dumps(ELTX_RES))
        ch.append(f"{ELTX_ID}: resolution 2026-10-23 -> 2026-06-15")

    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)

    # reported manual
    raw = io.open(REPORTED, encoding="utf-8").read()
    rep = json.loads(raw)
    have = {x.get("id") for x in rep["reported"]}
    add = [e for e in (ELTX_REP,) if e["id"] not in have]
    if add:
        rep["reported"].extend(add)
        ch += [f"readout_reported_manual.json: + {e['id']}" for e in add]
        if not DRY:
            io.open(REPORTED, "w", encoding="utf-8", newline="").write(
                json.dumps(rep, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))

    # corrections
    raw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(raw)
    if not any(e.get("page") == ELTX_CORR["page"] and e.get("source") == ELTX_CORR["source"] for e in cor["entries"]):
        cor["entries"].append(dict(ELTX_CORR))
        ch.append("_corrections.json: + /ticker/ELTX")
        if not DRY:
            io.open(CORR, "w", encoding="utf-8", newline="").write(
                json.dumps(cor, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))

    for c in ch:
        print("  " + c)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

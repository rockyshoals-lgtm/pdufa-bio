# -*- coding: utf-8 -*-
"""apply_0102h_forward.py -- company-stated Phase 2/3 data windows pdufa.bio did not list (2027, 2028 and 2029),
found by an OMW forward pass on the Eastern day Jan 2, 2027, plus one documented decision on a passed ASH row.

Every source was read with WebFetch on the Eastern day Jan 2, 2027 (the fetch tool served stored copies of the SEC
exhibits); EDGAR full-text search (efts.sec.gov) was used to find the leads and any newer statement. Quotes are the
companies' own words, copied in full. RULE 1: dates are the companies' calendar words; read ~07:40-09:30 UTC Jan 2,
2027 = 2:40-4:30 AM ET Jan 2 = 11:40 PM Jan 1 to 1:30 AM Jan 2 PT. Every company still trades on Nasdaq (cover
pages and newest filings read; no Form 25 or 15; none is a target in acquisitions.json).

Added (guided, company windows):
1. readout_tars_2029-12-31-northstar (Tarsus Pharmaceuticals, Nasdaq: TARS). Gildeuretinol Phase 3 Northstar,
   Stargardt disease. 8-K exhibit 99.1 (IRVINE, Calif., November 3, 2026):
   https://www.sec.gov/Archives/edgar/data/1819790/000181979026000074/exhibit991tarsus1132026.htm
   "Gildeuretinol: Enrollment continues to progress in the global Phase 3 Northstar trial for the potential
   treatment of Stargardt disease, with topline results expected in 2029." Year 2029 (the site holds 17 rows in
   2029, stored the same way). Gildeuretinol came with Alkeus (closed Sep 4, 2026, acquisitions.json). EDGAR full
   text "gildeuretinol" Nov 4, 2026 to Jan 4, 2027: no hits.
2. readout_hrmy_2027-12-31-tempo (Harmony Biosciences, Nasdaq: HRMY). WAKIX (pitolisant) Phase 3 TEMPO,
   Prader-Willi syndrome. 8-K exhibit 99.1 (PLYMOUTH MEETING, Pa., November 4, 2026), bullet under the heading
   "WAKIX (pitolisant): Phase 3 trial in Prader-Willi syndrome (PWS) (TEMPO)":
   https://www.sec.gov/Archives/edgar/data/1802665/000110465926122377/hrmy-ex99d1.htm
   "Topline data expected in mid-2027 and anticipated PDUFA date in 2028". Stored as year 2027, as the site
   stores every "mid-2027" window (48 rows, e.g. Harmony's own EPX-100 row). The "anticipated PDUFA date in 2028"
   is not an FDA goal date and is not listed. The Dec 16, 2026 Neurelis deck (8-K ex99.2) does not mention TEMPO;
   EDGAR full text "Prader-Willi" "pitolisant" Nov 5, 2026 to Jan 4, 2027: no Harmony filing.
3. readout_entx_2028-12-31-eb613 (Entera Bio, Nasdaq: ENTX). EB613 Phase 3, postmenopausal osteoporosis. 8-K
   exhibit 99.1 (TEL AVIV, Israel, November 6, 2026):
   https://www.sec.gov/Archives/edgar/data/1638097/000117891326005056/exhibit_99-1.htm
   "Entera is preparing to activate the first clinical site for the Phase 3 study in late 2026, with topline
   results anticipated in the second half of 2028." 2028-H2. EDGAR full text "EB613" Nov 7, 2026 to Jan 4, 2027:
   no hits; Entera's Nov 24 8-K (shareholder meeting) lists Nasdaq Capital Market: ENTX.
4. readout_abeo_2028-12-31-abo801 (Abeona Therapeutics, Nasdaq: ABEO). ABO-801 (ex-APT-1011, oral disintegrating
   fluticasone propionate) planned Phase 3, eosinophilic esophagitis. 8-K exhibit 99.1 (CLEVELAND, November 9,
   2026): https://www.sec.gov/Archives/edgar/data/318306/000149315226050606/ex99-1.htm
   "Abeona anticipates initiating the planned Phase 3 study in the second quarter of 2027 and, subject to the
   timing of study initiation and enrollment, currently anticipates topline results by the end of 2028." Year
   2028. EDGAR full text "ABO-801" Nov 10, 2026 to Jan 4, 2027: an S-3 (Nov 18) and a Schedule 13D (Dec 30) only.
5. readout_odtx_2028-12-31-od001-maint (Odyssey Therapeutics, Nasdaq: ODTX). OD-001 Phase 2b monotherapy
   maintenance results, ulcerative colitis. 8-K exhibit 99.2 (corporate presentation, filed October 20, 2026):
   https://www.sec.gov/Archives/edgar/data/1882782/000119312526425684/odtx-ex99_2.htm
   "Phase 2b monotherapy induction results expected in H2 2027 and monotherapy maintenance results expected in
   2028". Year 2028. The induction readout is already listed (readout_odtx_2027-12-31); this is the maintenance
   readout. Odyssey's Nov 4, 2026 release (GlobeNewswire) repeats the induction timing (second half of 2027) and
   gives no maintenance timing; no Odyssey filing Nov 5, 2026 to Jan 4, 2027 other than a Schedule 13G/A.

Decision, no fact changed (task item 3):
6. readout_iron_2026-12-15-bitopertin (Disc Medicine, ASH 2026 LBA-3 oral, Dec 15, 2026). By its own definition
   (readout_described "Topline results and additional analyses (ASH 2026 LBA-3)", date = the session) it is the
   ASH presentation, a separate event from the APOLLO topline release of Oct 19, 2026
   (readout_iron_2026-10-19-apollo). It already carries the standard passed-window resolution (_d.resolution
   state sponsor_release, 2026-12-15, Disc's results release), like the 39 other ASH rows resolved that way, and
   renders as "Sponsor release 2026-12-15". Not a duplicate; nothing published was wrong, so no /corrections entry.
   This script only appends that finding to the row's red_team note.

No /corrections entry: nothing published was wrong (rows 1-5 are new). Rejected leads are in the notes file
(r0102h/forward.md).

Idempotent. Facts only, not investment advice.

    python apply_0102h_forward.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T09:30:00Z"
SWEEP = (f"{DAY}: found by an OMW forward pass (EDGAR full-text search, 8-K and 6-K, Sep 1, 2026 to Jan 4, 2027); "
         "quote, program, timing and date copied from the company's own statement, re-read by a red-team pass; the "
         "ticker still trades (no Form 25 or 15, not a target in acquisitions.json). ")

PRECISION = {"quarter": ("quarter", "quarter"), "half": ("year", "half"), "year": ("year", "year")}


def row(rid, t, company, d, prec, window, label, name, ta, url, form, filed, quote, described, indication,
        program, trial, red, listing, dupkey, source="company guidance (SEC filing)"):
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
        "source": source,
        "readout_described": described,
        "date_quote": quote,
        "red_team": SWEEP + red,
        "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement ({form} {filed})"}],
        "ta_basis": f"indication named in company source: {indication}",
        "listing": listing,
    }
    return dupkey, {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout",
                    "ta": ta, "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


TARS_URL = "https://www.sec.gov/Archives/edgar/data/1819790/000181979026000074/exhibit991tarsus1132026.htm"
HRMY_URL = "https://www.sec.gov/Archives/edgar/data/1802665/000110465926122377/hrmy-ex99d1.htm"
ENTX_URL = "https://www.sec.gov/Archives/edgar/data/1638097/000117891326005056/exhibit_99-1.htm"
ABEO_URL = "https://www.sec.gov/Archives/edgar/data/318306/000149315226050606/ex99-1.htm"
ODTX_URL = "https://www.sec.gov/Archives/edgar/data/1882782/000119312526425684/odtx-ex99_2.htm"

ROWS = [
    row("readout_tars_2029-12-31-northstar", "TARS", "Tarsus Pharmaceuticals, Inc.", "2029-12-31", "year", "2029",
        "in 2029", "gildeuretinol Phase 3 Northstar topline results (Stargardt disease)", "Ophthalmology", TARS_URL,
        "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-03",
        "Gildeuretinol: Enrollment continues to progress in the global Phase 3 Northstar trial for the potential "
        "treatment of Stargardt disease, with topline results expected in 2029.",
        "topline results", "Stargardt disease", "gildeuretinol (once-daily oral)", "Northstar (global Phase 3)",
        "The release (\u201cIRVINE, Calif., November 3, 2026\u201d) says gildeuretinol came with Tarsus's acquisition "
        "of Alkeus Pharmaceuticals (closed Sep 4, 2026, acquisitions.json) and that enrollment is ongoing. EDGAR "
        "full-text search for gildeuretinol, Nov 4, 2026 to Jan 4, 2027: no hits, so no newer timing.",
        "Nasdaq: TARS (Tarsus 8-K exhibit 99.1, November 3, 2026: \u201cNASDAQ: TARS\u201d)", "gildeuretinol"),
    row("readout_hrmy_2027-12-31-tempo", "HRMY", "Harmony Biosciences Holdings, Inc.", "2027-12-31", "year", "2027",
        "mid-2027", "WAKIX (pitolisant) Phase 3 TEMPO topline data (Prader-Willi syndrome)", "CNS", HRMY_URL,
        "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-04",
        "Topline data expected in mid-2027 and anticipated PDUFA date in 2028",
        "topline data", "Prader-Willi syndrome (PWS)", "WAKIX (pitolisant)", "TEMPO (Phase 3)",
        "The quote is a bullet under the release's heading \u201cWAKIX (pitolisant): Phase 3 trial in Prader-Willi "
        "syndrome (PWS) (TEMPO)\u201d (\u201cPLYMOUTH MEETING, Pa., November 4, 2026\u201d); the next bullet says "
        "completion of TEMPO fulfils the last requirement agreed with the FDA for WAKIX pediatric exclusivity. "
        "\u201cMid-2027\u201d is stored as the year 2027, as the site stores every mid-year window. The \u201canticipated "
        "PDUFA date in 2028\u201d is not an FDA goal date and is not listed. Harmony's Dec 16, 2026 Neurelis deck "
        "(8-K exhibit 99.2) does not mention TEMPO; EDGAR full-text search for Prader-Willi with pitolisant, Nov 5, "
        "2026 to Jan 4, 2027: no Harmony filing. Distinct from the pitolisant HD Phase 3 row (narcolepsy, IH).",
        "Nasdaq: HRMY (Harmony 8-K exhibit 99.1, November 4, 2026: \u201cHarmony Biosciences Holdings, Inc. "
        "(Nasdaq: HRMY)\u201d)", "tempo"),
    row("readout_entx_2028-12-31-eb613", "ENTX", "Entera Bio Ltd.", "2028-12-31", "half", "2028-H2",
        "second half of 2028", "EB613 Phase 3 topline results (postmenopausal osteoporosis)", "Musculoskeletal",
        ENTX_URL, "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-06",
        "Entera is preparing to activate the first clinical site for the Phase 3 study in late 2026, with topline "
        "results anticipated in the second half of 2028.",
        "topline results", "postmenopausal osteoporosis", "EB613 (oral PTH(1-34))",
        "EB613 Phase 3 (about 900 postmenopausal women, randomized 2:1)",
        "The release (\u201cTEL AVIV, Israel, November 6, 2026\u201d) says the study \u201cis expected to enroll "
        "approximately 900 postmenopausal women with osteoporosis, randomized 2:1 to EB613 (N ~ 600) or placebo (N ~ "
        "300)\u201d, with a primary endpoint of percent change from baseline in total hip BMD at Month 12 that the FDA "
        "accepted in June 2026 as able to support the NDA. EDGAR full-text search for EB613, Nov 7, 2026 to Jan 4, "
        "2027: no hits. Entera's 8-K of November 24, 2026 (shareholder meeting) lists the Ordinary Shares (ENTX) on "
        "the Nasdaq Capital Market.",
        "Nasdaq: ENTX (Entera 8-K exhibit 99.1, November 6, 2026: \u201cEntera Bio Ltd. (NASDAQ: ENTX)\u201d)", "eb613"),
    row("readout_abeo_2028-12-31-abo801", "ABEO", "Abeona Therapeutics Inc.", "2028-12-31", "year", "2028",
        "by the end of 2028", "ABO-801 Phase 3 topline results (eosinophilic esophagitis)", "Gastroenterology",
        ABEO_URL, "8-K exhibit 99.1 (acquisition of APT-1011)", "2026-11-09",
        "Abeona anticipates initiating the planned Phase 3 study in the second quarter of 2027 and, subject to the "
        "timing of study initiation and enrollment, currently anticipates topline results by the end of 2028.",
        "topline results", "eosinophilic esophagitis (EoE)", "ABO-801 (formerly APT-1011, fluticasone propionate ODT)",
        "planned Phase 3 (start planned Q2 2027)",
        "The release (\u201cCLEVELAND, November 9, 2026\u201d; headline \u201cAbeona Therapeutics\u00ae Acquires Phase "
        "3-Ready APT-1011, Now ABO-801, and Enters Into Agreement for $30 Million Private Placement\u201d) describes "
        "ABO-801 as \u201ca once-daily oral disintegrating tablet formulation of fluticasone propionate being "
        "developed for EoE\u201d. The study has not started (planned Q2 2027), and the company makes the timing "
        "subject to study start and enrollment. EDGAR full-text search for ABO-801, Nov 10, 2026 to Jan 4, 2027: an "
        "S-3 (Nov 18) and a Schedule 13D (Dec 30) only, no new timing.",
        "Nasdaq: ABEO (Abeona 8-K exhibit 99.1, November 9, 2026: \u201cAbeona Therapeutics Inc. (Nasdaq: ABEO)\u201d)",
        "abo-801"),
    row("readout_odtx_2028-12-31-od001-maint", "ODTX", "Odyssey Therapeutics, Inc.", "2028-12-31", "year", "2028",
        "in 2028", "OD-001 Phase 2b monotherapy maintenance results (ulcerative colitis)", "Gastroenterology",
        ODTX_URL, "8-K exhibit 99.2 (corporate presentation)", "2026-10-20",
        "Phase 2b monotherapy induction results expected in H2 2027 and monotherapy maintenance results expected in "
        "2028",
        "monotherapy maintenance results", "ulcerative colitis", "OD-001 (RIPK2 scaffolding inhibitor)",
        "OD-001 Phase 2b monotherapy trial (maintenance period)",
        "The presentation line is on its \u201cMultiple Opportunities\u201d slide. The induction readout of the same "
        "Phase 2b (second half of 2027) is already listed as readout_odtx_2027-12-31; this row is the maintenance "
        "readout only. Odyssey's release of November 4, 2026 (GlobeNewswire, \u201cBOSTON, Nov. 04, 2026\u201d) repeats "
        "the induction timing and gives no maintenance timing, and does not withdraw it; EDGAR full text: no Odyssey "
        "filing Nov 5, 2026 to Jan 4, 2027 other than a Schedule 13G/A.",
        "Nasdaq: ODTX (Odyssey release, November 4, 2026: \u201c(Nasdaq: ODTX)\u201d)", "maintenance"),
]

IRON_ID = "readout_iron_2026-12-15-bitopertin"
IRON_NOTE = (f" {DAY}: checked against readout_iron_2026-10-19-apollo (APOLLO topline, Disc 8-K exhibit 99.1, Oct 19, "
             "2026): this row is the ASH 2026 LBA-3 oral presentation of Dec 15, 2026, a separate event by its own "
             "definition, not a duplicate; it is already resolved by the company's Dec 15 results release "
             "(resolution, sponsor_release). Nothing published was wrong.")


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for key, r in ROWS:
        if r["id"] in ids:
            continue
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and key in json.dumps(x).lower()
                       for x in rows), r["id"]
        blob = json.dumps(r, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, r["id"]
        assert r["d"][:4] in r["_d"]["guidance_text"], r["id"]
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    for x in rows:
        if x["id"] == IRON_ID and "checked against readout_iron_2026-10-19-apollo" not in x["_d"].get("red_team", ""):
            x["_d"]["red_team"] = x["_d"].get("red_team", "") + IRON_NOTE
            ch.append(f"~ {IRON_ID} red_team note (no fact changed)")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    for x in ch:
        print("  " + x)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

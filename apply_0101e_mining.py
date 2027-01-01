# -*- coding: utf-8 -*-
"""apply_0101e_mining.py -- OMW Jan 1, 2027 (ET) mining pass, round 11: four new 2027 readout rows, each on the
company's own words (idempotent).

Read with WebFetch on 2027-01-01 between about 10:30 and 12:30 UTC (5:30 to 7:30 AM ET; this sandbox's clock reads
UTC, the site's builders run Pacific, CLAUDE.md rule 1). Dates below are as each source prints them. Every quote was
copied from the filing named. Facts only; not investment advice. No ticker below had any row on the site before.

1. CRDL  readout_crdl_2027-12-31-maveric  CardiolRx (pharmaceutically produced cannabidiol), pivotal Phase III MAVERIC
         trial (NCT06708299) in recurrent pericarditis, topline results. Cardiol Therapeutics 6-K exhibit 99.2 (MD&A for
         the three and nine months ended September 30, 2026, dated November 12, 2026; accession 0001104659-26-126269):
           "Topline results are anticipated in mid-2027, following completion of expanded enrollment and the required
            patient follow-up."
         The same MD&A: enrollment expanded from about 110 to about 150 patients on the Steering Committee's advice.
         Cardiol 6-K exhibit 99.1, "TORONTO, Dec. 30, 2026 /CNW/" (accession 0001279569-26-001176): "(NASDAQ: CRDL)
         (TSX: CRDL)" and "the ongoing pivotal Phase III MAVERIC trial (NCT06708299)"; no newer timing.
         ClinicalTrials.gov NCT06708299 (read 2027-01-01): Phase 3, Recruiting, Recurrent Pericarditis, sponsor Cardiol
         Therapeutics Inc., primary completion 2027-06-30. "mid-2027" -> year precision keyed to Dec 31, as
         readout_cuvl_2027-12-31-cuv105 ("in the middle of 2027").

2. IMCR  readout_imcr_2027-06-30-tebe-am  KIMMTRAK (tebentafusp), registrational Phase 3 TEBE-AM trial in previously
         treated advanced cutaneous melanoma, topline overall survival. Immunocore 8-K exhibit 99.1, "(OXFORDSHIRE,
         England & RADNOR, PA. & GAITHERSBURG, MD., US, November 6, 2026)" (accession 0001671927-26-000034):
           "The trial is event-driven and topline overall survival data is expected in the second quarter of 2027."
         Same release: "(Nasdaq: IMCR)"; "Phase 3 TEBE-AM trial for previously treated advanced cutaneous melanoma
         completed target enrollment of 540 patients". EDGAR full-text search for TEBE-AM Nov 7, 2026 to Jan 1, 2027:
         no later filing. ClinicalTrials.gov NCT05549297 (TEBE-AM; read 2027-01-01): Phase 3, Recruiting, enrollment 540
         (estimated), primary completion 2028-03 (estimated). The company's quarter sets the row (Q2 2027).

3. ENLV  readout_enlv_2027-06-30-allocetra  Allocetra, Phase IIb trial (NCT07580716) in moderate-to-severe primary
         age-related knee osteoarthritis, six-month topline data. Enlivex 6-K exhibit 99.1, "Nes-Ziona, Israel,
         December 2, 2026" (accession 0001213900-26-125718), headline "Enlivex Completes Enrollment in Phase IIb Trial of
         Allocetra(TM) in Knee Osteoarthritis; 6-Month Topline Data Expected by End of Q2 2027":
           "Completion of enrollment is in line with the Company's expectation that it will report six-month topline data
            from the Phase IIb trial by the end of the second quarter of 2027."
         181 patients randomized. Enlivex 6-K, Dec 22, 2026 (reverse split) keeps "the expected timing of topline
         six-month data from the Phase 2b trial" with no new date. ClinicalTrials.gov NCT07580716 (read 2027-01-01):
         Phase 2, Recruiting, primary completion 2027-02 (3-month WOMAC endpoints). Quarter row (Q2 2027).

4. PRFX  readout_prfx_2027-12-31-ocur2  OcuRing-K (ketorolac intraocular implant, LayerBio, majority-owned by PRF),
         Phase 2 OCUR-2 trial in patients undergoing cataract surgery, topline results. PRF Technologies 6-K exhibit
         99.1, Tel Aviv, December 9, 2026 (accession 0001178913-26-005608):
           "The trial is expected to enroll approximately 80 patients at six sites, with topline results expected in
            mid-2027."
         Same release: "PRF Technologies Ltd. (Nasdaq: PRFX)". The Dec 14 (first patient dosed, accession
         0001178913-26-005692) and Dec 16, 2026 releases repeat mid-2027. The Dec 9 release names a pending Nasdaq
         Hearings Panel on the minimum bid price; the shares are listed on Nasdaq today. No NCT number given.
         "mid-2027" -> year precision keyed to Dec 31.

Checked, no row (r0101e/mining.md): EDGAR full-text 8-K/6-K/10-Q Oct 15, 2026 to Jan 1, 2027 for "PDUFA" with 2027,
"target action date", "action date" with 2027: every 2027 goal date found is already on the site (HUTCHMED/AZN Orpathys
Q2 2027 = pdufa_azn SAFFRON row). No new AdCom: Federal Register FDA notices since Dec 20 are compounding (Feb 17-18)
and WRClear (private); troriluzole Feb 8 is on /adcomm.

    python apply_0101e_mining.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-01"          # the Eastern day these were read (fixed so a rerun writes the same)
UA = "2027-01-01T12:30:00Z"
SWEEP = (f"{DAY}: found by an OMW sweep of SEC filings (EDGAR full text, 8-K and 6-K, Nov 2026 to Jan 1, 2027); "
         "quote, program, timing and date copied from the company's own filing. ")


def row(rid, t, company, d, dp, name, ta, url, window, label, form, filed, quote, described, indication, program,
        trial, red, listing, nct=None, extra=None):
    dd = {
        "nct_id": None,
        "indication": indication,
        "market_cap_usd": None,
        "program": program,
        "trial": trial,
        "guided_precision": dp,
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
    }
    if nct:
        dd["nct_stated"] = nct
    dd.update(extra or {})
    return {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
            "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


CRDL_URL = "https://www.sec.gov/Archives/edgar/data/1702123/000110465926126269/tm2629596d1_ex99-2.htm"
CRDL_DEC30 = "https://www.sec.gov/Archives/edgar/data/1702123/000127956926001176/ex991.htm"
CRDL_Q = ("Topline results are anticipated in mid-2027, following completion of expanded enrollment and the required "
          "patient follow-up.")
IMCR_URL = "https://www.sec.gov/Archives/edgar/data/1671927/000167192726000034/pressrelease-q32026.htm"
IMCR_Q = "The trial is event-driven and topline overall survival data is expected in the second quarter of 2027."
ENLV_URL = "https://www.sec.gov/Archives/edgar/data/1596812/000121390026125718/ea031416501ex99-1.htm"
ENLV_Q = ("Completion of enrollment is in line with the Company\u2019s expectation that it will report six-month topline "
          "data from the Phase IIb trial by the end of the second quarter of 2027.")
PRFX_URL = "https://www.sec.gov/Archives/edgar/data/1801834/000117891326005608/exhibit_99-1.htm"
PRFX_DEC14 = "https://www.sec.gov/Archives/edgar/data/1801834/000117891326005692/exhibit_99-1.htm"
PRFX_Q = ("The trial is expected to enroll approximately 80 patients at six sites, with topline results expected in "
          "mid-2027.")

ROWS = [
    row("readout_crdl_2027-12-31-maveric", "CRDL", "Cardiol Therapeutics Inc.", "2027-12-31", "year",
        "CardiolRx Phase III MAVERIC topline results (recurrent pericarditis)", "Cardiovascular", CRDL_URL,
        "2027", "in mid-2027", "6-K exhibit 99.2 (MD&A, quarter ended September 30, 2026)", "2026-11-12", CRDL_Q,
        "topline results", "Recurrent pericarditis", "CardiolRx (pharmaceutically produced cannabidiol)",
        "MAVERIC (pivotal Phase III, NCT06708299)",
        "The MD&A (dated November 12, 2026) says enrollment was expanded to about 150 patients after a blinded review "
        "showed fewer recurrences than expected, and that topline follows that enrollment and the required follow-up. "
        "Cardiol's 6-K exhibit 99.1 (\u201cTORONTO, Dec. 30, 2026 /CNW/\u201d) calls it \u201cthe ongoing pivotal "
        "Phase III MAVERIC trial (NCT06708299)\u201d and gives no newer timing. ClinicalTrials.gov NCT06708299 (read "
        f"{DAY}): Phase 3, Recruiting, Recurrent Pericarditis, sponsor Cardiol Therapeutics Inc., enrollment 110 "
        "(estimated, not yet updated for the expansion), primary completion 2027-06-30; the row follows the company's "
        "statement (\u201cmid-2027\u201d, shown as the year, as the CUV105 row).",
        "Nasdaq: CRDL (Cardiol 6-K exhibit 99.1, December 30, 2026: \u201c(NASDAQ: CRDL) (TSX: CRDL)\u201d)",
        nct="NCT06708299",
        extra={"newer_statement": {"date": "2026-12-30", "url": CRDL_DEC30,
                                   "quote": "the ongoing pivotal Phase III MAVERIC trial (NCT06708299)"}}),
    row("readout_imcr_2027-06-30-tebe-am", "IMCR", "Immunocore Holdings plc", "2027-06-30", "quarter",
        "KIMMTRAK (tebentafusp) Phase 3 TEBE-AM topline overall survival (advanced cutaneous melanoma)", "Oncology",
        IMCR_URL, "2027-Q2", "in the second quarter of 2027", "8-K exhibit 99.1 (third quarter 2026 results)",
        "2026-11-06", IMCR_Q, "topline overall survival data", "Previously treated advanced cutaneous melanoma",
        "KIMMTRAK (tebentafusp)", "TEBE-AM (registrational Phase 3, NCT05549297)",
        "The release (\u201c(OXFORDSHIRE, England & RADNOR, PA. & GAITHERSBURG, MD., US, November 6, 2026)\u201d) says "
        "the \u201cPhase 3 TEBE-AM trial for previously treated advanced cutaneous melanoma completed target enrollment "
        "of 540 patients\u201d; the primary endpoint is overall survival. EDGAR full-text search for TEBE-AM, Nov 7, "
        f"2026 to Jan 1, 2027: no later filing. ClinicalTrials.gov NCT05549297 (read {DAY}): TEBE-AM, Phase 3, "
        "Recruiting, enrollment 540 (estimated), primary completion 2028-03 (estimated); the row follows the "
        "company's quarter. The release does not print the NCT number; the registry record names TEBE-AM.",
        "Nasdaq: IMCR (Immunocore 8-K exhibit 99.1, November 6, 2026: \u201c(Nasdaq: IMCR)\u201d)",
        extra={"phase_source": {"url": "https://clinicaltrials.gov/study/NCT05549297",
                                "quote": "Tebentafusp Regimen Versus Investigator's Choice in Previously Treated "
                                         "Advanced Melanoma (TEBE-AM)",
                                "note": "Immunocore's registry record for TEBE-AM (phase PHASE3, sponsor Immunocore "
                                        "Ltd); the release itself says Phase 3.",
                                "checked": DAY}}),
    row("readout_enlv_2027-06-30-allocetra", "ENLV", "Enlivex Ltd.", "2027-06-30", "quarter",
        "Allocetra Phase IIb six-month topline data (knee osteoarthritis)", "Musculoskeletal", ENLV_URL,
        "2027-Q2", "by the end of the second quarter of 2027", "6-K exhibit 99.1", "2026-12-02", ENLV_Q,
        "six-month topline data", "Moderate-to-severe primary age-related knee osteoarthritis", "Allocetra",
        "Phase IIb (NCT07580716)",
        "The release (\u201cNes-Ziona, Israel, December 2, 2026\u201d; headline \u201cEnlivex Completes Enrollment in "
        "Phase IIb Trial of Allocetra\u2122 in Knee Osteoarthritis; 6-Month Topline Data Expected by End of Q2 "
        "2027\u201d) reports 181 patients randomized and names NCT07580716. Enlivex's 6-K of Dec 22, 2026 (reverse "
        "split) keeps \u201cthe expected timing of topline six-month data from the Phase 2b trial\u201d with no new "
        f"date. ClinicalTrials.gov NCT07580716 (read {DAY}): Phase 2, Recruiting, sponsor Enlivex Therapeutics Ltd., "
        "primary completion 2027-02 (3-month WOMAC pain and function); the six-month topline follows.",
        "Nasdaq: ENLV (Enlivex 6-K exhibit 99.1, December 2, 2026: \u201c(Nasdaq: ENLV)\u201d)",
        nct="NCT07580716"),
    row("readout_prfx_2027-12-31-ocur2", "PRFX", "PRF Technologies Ltd.", "2027-12-31", "year",
        "OcuRing-K Phase 2 OCUR-2 topline results (cataract surgery)", "Ophthalmology", PRFX_URL,
        "2027", "in mid-2027", "6-K exhibit 99.1", "2026-12-09", PRFX_Q,
        "topline results", "Post-operative pain and inflammation in patients undergoing cataract surgery",
        "OcuRing-K (ketorolac intraocular implant, LayerBio, majority-owned subsidiary)", "OCUR-2 (Phase 2)",
        "The release (Tel Aviv, December 9, 2026) calls OCUR-2 \u201ca multi-center, randomized, "
        "vehicle-controlled Phase 2 clinical trial being conducted in the United States\u201d under an IND cleared in "
        "April 2026, with endpoints on pain, inflammation and safety; it gives no NCT number. The Dec 14, 2026 release "
        "(first patient dosed Dec 11) repeats mid-2027. The Dec 9 release notes a pending Nasdaq Hearings Panel on "
        "the minimum bid price; the shares are listed on the Nasdaq Capital Market. \u201cmid-2027\u201d is shown as "
        "the year, as the CUV105 row.",
        "Nasdaq: PRFX (PRF Technologies 6-K exhibit 99.1, December 9, 2026: \u201cPRF Technologies Ltd. (Nasdaq: "
        "PRFX)\u201d)",
        extra={"newer_statement": {"date": "2026-12-14", "url": PRFX_DEC14,
                                   "quote": "Topline results expected in mid-2027 (first patient dosed release)"}}),
]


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
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and x["d"] >= "2027-01-01" for x in rows), r
        q = r["_d"]["guidance_text"]
        blob = json.dumps(r, ensure_ascii=False)
        assert r["d"][:4] in q and "\u2014" not in blob and "\u2013" not in blob, r["id"]
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    for c in ch:
        print("  " + c)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

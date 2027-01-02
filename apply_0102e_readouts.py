# -*- coding: utf-8 -*-
"""apply_0102e_readouts.py -- ten company-stated 2027 readout timings pdufa.bio did not list (OMW, Jan 1, 2027 ET).

Found by EDGAR full-text search (8-K, 6-K and 10-Q, Oct 1, 2026 to Jan 1, 2027: "topline data" 2027, "topline
results" 2027, "topline" with "first half of 2027" / "second half of 2027" / "end of 2027" / "fourth quarter of
2027" / "early 2027", "mid-2027" data, "interim analysis" 2027), keeping only companies with no 2027 readout row.
Every filing was read with WebFetch on the Eastern day Jan 1, 2027 (the fetch tool served stored copies). Quotes
are the filings' own words, each checked verbatim. ClinicalTrials.gov records (read through the registry
connector the same day) are context only; the window is always the company's.

Added (one row each unless noted):
1. readout_qnrx_2027-06-30-qrx003 (Quoin, Nasdaq QNRX). QRX003 4% lotion, Phase 2/3 CL-QRX003-004, Netherton
   syndrome. 8-K exhibit 99.1 (dateline Nov. 05, 2026, filed 2026-11-06):
   https://www.sec.gov/Archives/edgar/data/1671502/000110465926123960/tm2629259d1_ex99-1.htm
   "Quoin expects to complete recruitment of all 20 participants by the end of 2026 and to report topline data
   in the second quarter of 2027." Q2 2027. Registry NCT05789056 (Phase 2/3, open label, 20 estimated, primary
   completion 2027-06-30, sponsor Quoin) matches the 20-participant study; the release prints no NCT number.
2-3. readout_tlsa_2027-06-30-msa and readout_tlsa_2027-03-31-ad (Tiziana, Nasdaq TLSA). Intranasal foralumab.
   6-K exhibit 99.2 (KOL call deck, November 9, 2026), slide "Intranasal Foralumab Pipeline":
   https://www.sec.gov/Archives/edgar/data/1723069/000121390026117429/ea031145701ex99-2.htm
   "Multiple System Atrophy (MSA) Phase 2 Study Expecting Topline Data Q2 2027" (Q2 2027) and "Alzheimer's
   Disease (Mild) Phase 2 Study Expecting Topline Data Q1 2027" (Q1 2027). Tiziana 6-Ks of Dec 2 and Dec 24, 2026
   name these Phase 2 trials with no newer timing. Registry: MSA NCT06868628 (Phase 2a, sponsor Tiziana, primary
   completion 2027-04-01); AD NCT06489548 (Phase 2, sponsor Brigham and Women's Hospital, Tiziana collaborator).
4. readout_kprx_2027-12-31-abacus2 (Kiora, Nasdaq KPRX). KIO-301 Phase 2 ABACUS-2, retinitis pigmentosa.
   8-K exhibit 99.1 (dateline November 12, 2026):
   https://www.sec.gov/Archives/edgar/data/1372514/000137251426000093/ex991-pressreleaseseptembe.htm
   "Kiora remains on track for topline data by the end of 2027" Year row (by the end of 2027). Registry
   NCT06628947 (Phase II, late-stage RP, 50 and 100 ug, primary completion 2027-08). No later KIO-301 filing.
5. readout_acrs_2027-12-31-alpha (Aclaris, Nasdaq ACRS). Modzatinib (ATI-2138) Phase 2b ALPHA, oral erosive
   lichen planus cohort. 8-K exhibit 99.2 (dateline November 16, 2026):
   https://www.sec.gov/Archives/edgar/data/1557746/000110465926127478/acrs-ex99d2.htm
   "Modzatinib: Top line results from the OLP cohort are expected in the second half of 2027." 2H 2027.
   Registry NCT07935590 (ALPHA, Phase 2, 102 estimated, primary completion 2029-03 for the whole trial).
6. readout_engn_2027-12-31-surfactant (enGene, Nasdaq ENGN). Detalimogene voraplasmid with surfactant bladder
   rinse, Phase 2 LEGEND surfactant cohort. 8-K exhibit 99.2 (investor presentation, November 2026, filed
   2026-11-12): https://www.sec.gov/Archives/edgar/data/1980845/000119312526456703/engn-ex99_2.htm
   "Surfactant Cohort 6-month Data: Mid-2027" Year row (mid-2027, as the CUV105 row). The same 8-K's press
   release (exhibit 99.3) says enGene "expects to provide an update on the detalimogene plus surfactant bladder
   rinse cohort mid- 2027". Registry NCT04752722 includes the surfactant substudy.
7-8. readout_smmt_2027-06-30-os-interim and readout_smmt_2027-06-30-nsq-pfs (Summit, Nasdaq SMMT). Ivonescimab
   Phase 3 HARMONi-3. 8-K exhibit 99.1 (dateline November 4, 2026, filed 2026-11-04):
   https://www.sec.gov/Archives/edgar/data/1599298/000159929826000088/a2026_prx1105xq32026earn.htm
   "An interim analysis for OS independent of PFS is planned for the first half of 2027." and "For the
   non-squamous cohort, the number of events needed to conduct the PFS analysis is expected to be reached in the
   first half of 2027." 1H 2027 each. The Nov 30, 2026 squamous-cohort release (already on the site as a reported
   row) gives no newer timing for either. Registry NCT05899608.
9. readout_radx_2027-03-31-rad101 (Radiopharm Theranostics, Nasdaq RADX). RAD101 Phase 2b imaging study,
   suspected recurrent brain metastases. 6-K exhibit 99.1 (16 November 2026):
   https://www.sec.gov/Archives/edgar/data/1949257/000121390026120153/ea031238201ex99-1.htm
   "Final analyses including specificity and complete diagnostic performance on follow-up planned to be reported
   in Q1 2027" Q1 2027. Registry NCT06777433 (Phase 2b).
10. readout_tnxp_2027-12-31-oasis (Tonix, Nasdaq TNXP). TNX-102 SL, OASIS study (acute stress reaction;
   investigator-initiated at the University of North Carolina, DoD funded). 10-Q for the quarter ended
   September 30, 2026 (filed 2026-11-09):
   https://www.sec.gov/Archives/edgar/data/1430306/000199937126024873/tnxp-10q_093026.htm
   "Topline data from the OASIS study is expected to be reported mid-2027." Year row (mid-2027). Registry
   NCT06636786 (Phase 2, sponsor University of North Carolina, Chapel Hill; Tonix a collaborator).

Rejected in the same pass are listed in the notes file (r0102e/readouts.md), e.g. Cabaletta RESET-Myositis and
ImageneBio ADAPTIVE: both stated 2027 toplines, then FDA clinical holds (8-Ks Dec 23 and Dec 9, 2026).

Nothing published changes, so no _corrections.json entry. Idempotent. Facts only, not investment advice.
RULE 1: dates are the companies' own calendar words; the read day is the Eastern day, Jan 1, 2027.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-01"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T04:30:00Z"
SWEEP = (f"{DAY}: found by an OMW sweep of SEC filings (EDGAR full text, 8-K, 6-K and 10-Q, Oct 1, 2026 to Jan 1, "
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


QNRX_URL = "https://www.sec.gov/Archives/edgar/data/1671502/000110465926123960/tm2629259d1_ex99-1.htm"
TLSA_URL = "https://www.sec.gov/Archives/edgar/data/1723069/000121390026117429/ea031145701ex99-2.htm"
TLSA_DEC2 = "https://www.sec.gov/Archives/edgar/data/1723069/000121390026125731/ea031411701ex99-1.htm"
KPRX_URL = "https://www.sec.gov/Archives/edgar/data/1372514/000137251426000093/ex991-pressreleaseseptembe.htm"
ACRS_URL = "https://www.sec.gov/Archives/edgar/data/1557746/000110465926127478/acrs-ex99d2.htm"
ENGN_URL = "https://www.sec.gov/Archives/edgar/data/1980845/000119312526456703/engn-ex99_2.htm"
ENGN_PR = "https://www.sec.gov/Archives/edgar/data/1980845/000119312526456703/engn-ex99_3.htm"
SMMT_URL = "https://www.sec.gov/Archives/edgar/data/1599298/000159929826000088/a2026_prx1105xq32026earn.htm"
RADX_URL = "https://www.sec.gov/Archives/edgar/data/1949257/000121390026120153/ea031238201ex99-1.htm"
TNXP_URL = "https://www.sec.gov/Archives/edgar/data/1430306/000199937126024873/tnxp-10q_093026.htm"

SMMT_LISTING = ("Nasdaq: SMMT (Summit 8-K exhibit 99.1, November 4, 2026: \u201cSummit Therapeutics Inc. (NASDAQ: "
                "SMMT)\u201d)")
SMMT_REG = {"nct": "NCT05899608", "title": "HARMONi-3", "phase": "PHASE3", "sponsor": "Summit Therapeutics",
            "status": "ACTIVE_NOT_RECRUITING", "pcd": "2028-12-31"}
SMMT_RED = ("The Q3 release (\u201cMiami, Florida, November 4, 2026\u201d) says both HARMONi-3 cohorts completed "
            "enrollment. Summit's Nov 30, 2026 release on the squamous cohort's PFS (on the site as a reported row) "
            "reports an interim OS trend and says \u201cOS will continue to be followed for additional prespecified "
            "analysis\u201d with no timing; EDGAR full-text search for HARMONi-3, Dec 1, 2026 to Jan 1, 2027: no other "
            "filing. ")

ROWS = [
    row("readout_qnrx_2027-06-30-qrx003", "QNRX", "Quoin Pharmaceuticals Ltd.", "2027-06-30", "quarter", "2027-Q2",
        "in the second quarter of 2027",
        "QRX003 (4% lotion) Phase 2/3 CL-QRX003-004 topline data (Netherton syndrome)", "Dermatology", QNRX_URL,
        "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-06",
        "Quoin expects to complete recruitment of all 20 participants by the end of 2026 and to report topline data "
        "in the second quarter of 2027.",
        "topline data", "Netherton syndrome", "QRX003 (4% lotion)", "CL-QRX003-004 (Phase 2/3)",
        "The release (\u201cASHBURN, Va., Nov. 05, 2026 (GLOBE NEWSWIRE)\u201d) calls CL-QRX003-004 \u201cits ongoing "
        "Phase 2/3 study of QRX003 4% lotion in patients with Netherton Syndrome\u201d and reports interim results "
        "from the first six participants. EDGAR full-text search for QRX003, Nov 7, 2026 to Jan 1, 2027: no later "
        f"Quoin filing. ClinicalTrials.gov NCT05789056 (read {DAY}): Phase 2/3, open label, Recruiting, enrollment "
        "20 (estimated), primary completion 2027-06-30, sponsor Quoin; it matches the 20-participant study, but "
        "the release prints no NCT number, so none is stated on the row.",
        "Nasdaq: QNRX (Quoin 8-K exhibit 99.1, November 5, 2026: \u201cQuoin Pharmaceuticals Ltd. (NASDAQ: "
        "QNRX)\u201d)",
        {"nct": "NCT05789056", "phase": "PHASE2/PHASE3", "sponsor": "Quoin Pharmaceuticals", "status": "RECRUITING",
         "pcd": "2027-06-30"}),
    row("readout_tlsa_2027-06-30-msa", "TLSA", "Tiziana Life Sciences, Ltd.", "2027-06-30", "quarter", "2027-Q2",
        "Q2 2027", "intranasal foralumab Phase 2 topline data (multiple system atrophy)", "CNS", TLSA_URL,
        "6-K exhibit 99.2 (KOL call presentation, November 9, 2026)", "2026-11-09",
        "Multiple System Atrophy (MSA) Phase 2 Study Expecting Topline Data Q2 2027",
        "topline data", "Multiple system atrophy (MSA)", "intranasal foralumab (anti-CD3 monoclonal antibody)",
        "Phase 2 MSA study",
        "The line is on the deck's \u201cIntranasal Foralumab Pipeline\u201d slide (cover: \u201cKOL Call November "
        "9th 2026 Nasdaq: TLSA\u201d). Tiziana's 6-K of Dec 2, 2026 says intranasal foralumab \u201cis also "
        "currently being studied in additional Phase 2 trials in Alzheimer's disease (AD), multiple system atrophy "
        "(MSA), and amyotrophic lateral sclerosis (ALS)\u201d with no timing; its two 6-Ks of Dec 24, 2026 give none. "
        f"ClinicalTrials.gov NCT06868628 (read {DAY}): Phase 2a, Recruiting, sponsor Tiziana, enrollment 5 "
        "(estimated), primary completion 2027-04-01; the deck names no NCT number.",
        "Nasdaq: TLSA (Tiziana 6-K exhibit 99.1, December 2, 2026: \u201cTiziana Life Sciences, Ltd. (Nasdaq: "
        "TLSA)\u201d)",
        {"nct": "NCT06868628", "phase": "PHASE2", "sponsor": "Tiziana Life Sciences LTD", "status": "RECRUITING",
         "pcd": "2027-04-01"},
        extra={"newer_statement": {"date": "2026-12-02", "url": TLSA_DEC2,
                                   "quote": "is also currently being studied in additional Phase 2 trials in "
                                            "Alzheimer's disease (AD), multiple system atrophy (MSA)"}}),
    row("readout_tlsa_2027-03-31-ad", "TLSA", "Tiziana Life Sciences, Ltd.", "2027-03-31", "quarter", "2027-Q1",
        "Q1 2027", "intranasal foralumab Phase 2 topline data (mild Alzheimer's disease)", "CNS", TLSA_URL,
        "6-K exhibit 99.2 (KOL call presentation, November 9, 2026)", "2026-11-09",
        "Alzheimer's Disease (Mild) Phase 2 Study Expecting Topline Data Q1 2027",
        "topline data", "Mild Alzheimer's disease", "intranasal foralumab (anti-CD3 monoclonal antibody)",
        "Phase 2 Alzheimer's disease study",
        "The line is on the deck's \u201cIntranasal Foralumab Pipeline\u201d slide, next to the MSA line. Tiziana's "
        "6-Ks of Dec 2 and Dec 24, 2026 give no newer timing. ClinicalTrials.gov NCT06489548 (read "
        f"{DAY}): Phase 2, Recruiting, sponsor Brigham and Women's Hospital with Tiziana as collaborator, enrollment "
        "16 (estimated), primary completion 2026-06 (estimated, record verified 2026-02); the row follows the "
        "company's later quarter, and the deck names no NCT number.",
        "Nasdaq: TLSA (Tiziana 6-K exhibit 99.1, December 2, 2026: \u201cTiziana Life Sciences, Ltd. (Nasdaq: "
        "TLSA)\u201d)",
        {"nct": "NCT06489548", "phase": "PHASE2", "sponsor": "Brigham and Women's Hospital", "status": "RECRUITING",
         "pcd": "2026-06"}),
    row("readout_kprx_2027-12-31-abacus2", "KPRX", "Kiora Pharmaceuticals, Inc.", "2027-12-31", "year", "2027",
        "by the end of 2027", "KIO-301 Phase 2 ABACUS-2 topline data (retinitis pigmentosa)", "Ophthalmology",
        KPRX_URL, "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-12",
        "Kiora remains on track for topline data by the end of 2027",
        "topline data", "Vision loss due to advanced retinitis pigmentosa", "KIO-301",
        "ABACUS-2 (Phase 2)",
        "The release (San Diego, November 12, 2026) says ABACUS-2 \u201cis enrolling "
        "patients in the 100 mg cohort\u201d and calls it \u201cthe ABACUS-2 Phase 2 trial\u201d; Th\u00e9a Open "
        "Innovation reimburses the trial's R&D costs under its collaboration. EDGAR full-text search for KIO-301, "
        f"Nov 13, 2026 to Jan 1, 2027: no filing. ClinicalTrials.gov NCT06628947 (read {DAY}): Phase 2, randomized, "
        "50 and 100 ug KIO-301 in late-stage retinitis pigmentosa, sponsor Kiora, enrollment 36 (estimated), "
        "primary completion 2027-08; the record's title does not say ABACUS-2 and the release names no NCT number.",
        "Nasdaq: KPRX (Kiora 8-K exhibit 99.1, November 12, 2026: \u201cNASDAQ: KPRX\u201d)",
        {"nct": "NCT06628947", "phase": "PHASE2", "sponsor": "Kiora Pharmaceuticals, Inc.", "status": "RECRUITING",
         "pcd": "2027-08"}),
    row("readout_acrs_2027-12-31-alpha", "ACRS", "Aclaris Therapeutics, Inc.", "2027-12-31", "half", "2027-H2",
        "in the second half of 2027",
        "modzatinib (ATI-2138) Phase 2b ALPHA topline results (oral erosive lichen planus cohort)", "Dermatology",
        ACRS_URL, "8-K exhibit 99.2", "2026-11-16",
        "Modzatinib: Top line results from the OLP cohort are expected in the second half of 2027.",
        "top line results from the oral erosive lichen planus cohort", "Oral erosive lichen planus",
        "modzatinib (ATI-2138, ITK/JAK3 inhibitor)", "ALPHA (Phase 2b, NCT07935590)",
        "The release (\u201cWAYNE, Pa., November 16, 2026\u201d; headline \u201cAclaris Therapeutics Initiates Phase "
        "2b Trial of Modzatinib (ATI-2138) in Lichen Planus (LP)\u201d) describes a randomized, double-blind, "
        "placebo-controlled Phase 2b study in about 100 participants with three cohorts (oral erosive LP, "
        "cutaneous LP, lichen planopilaris); the release prints the trial name with a styled first letter "
        "(\u201cA LPHA\u201d). Aclaris's deck of Oct 27, 2026 (8-K exhibit 99.2) had \u201cOral/Mucosal (Topline data "
        f"2027)\u201d. ClinicalTrials.gov NCT07935590 (read {DAY}): \u201c(ALPHA)\u201d, Phase 2, Recruiting, sponsor "
        "Aclaris, enrollment 102 (estimated), start 2026-11, primary completion 2029-03 for the whole trial; the "
        "OLP cohort's topline is the company's separate statement.",
        "Nasdaq: ACRS (Aclaris 8-K exhibit 99.2, November 16, 2026: \u201c(NASDAQ: ACRS)\u201d)",
        {"nct": "NCT07935590", "phase": "PHASE2", "sponsor": "Aclaris Therapeutics, Inc.", "status": "RECRUITING",
         "pcd": "2029-03"}),
    row("readout_engn_2027-12-31-surfactant", "ENGN", "enGene Therapeutics Inc.", "2027-12-31", "year", "2027",
        "mid-2027",
        "detalimogene voraplasmid + surfactant bladder rinse Phase 2 LEGEND surfactant cohort 6-month data (NMIBC)",
        "Oncology", ENGN_URL, "8-K exhibit 99.2 (investor presentation, November 2026)", "2026-11-12",
        "Surfactant Cohort 6-month Data: Mid-2027",
        "6-month data from the surfactant cohort", "BCG-unresponsive non-muscle invasive bladder cancer with "
        "carcinoma in situ", "detalimogene voraplasmid with a surfactant bladder rinse",
        "LEGEND (Phase 2), surfactant bladder rinse cohort",
        "The deck (\u201cLEGEND Pivotal Cohort Interim Data Update\u201d, furnished under Item 7.01 of an 8-K dated "
        "November 11, 2026) lists the line under near-term planned catalysts and also shows \u201cDetalimogene + "
        "Surfactant Data Mid 2027\u201d. The same 8-K's press release (exhibit 99.3, \u201cNasdaq: ENGN\u201d) "
        "calls LEGEND an ongoing Phase 2 study whose pivotal Cohort 1 supports the planned BLA, and says enGene "
        "\u201cexpects to provide an update on the detalimogene plus surfactant bladder rinse cohort mid- 2027\u201d. "
        f"The surfactant cohort is not the pivotal cohort. EDGAR full-text search for detalimogene, Nov 13, 2026 to "
        f"Jan 1, 2027: no filing. ClinicalTrials.gov NCT04752722 (read {DAY}): Phase 1/2, includes \u201cSurfactant "
        "Bladder Pre-Rinse and EG-70 (Substudy)\u201d, primary completion 2028-04-30. \u201cMid-2027\u201d is shown "
        "as the year, as the CUV105 row.",
        "Nasdaq: ENGN (enGene 8-K, November 12, 2026, Section 12(b): common shares, trading symbol ENGN, The Nasdaq "
        "Stock Market LLC)",
        {"nct": "NCT04752722", "phase": "PHASE1/PHASE2", "sponsor": "enGene, Inc.", "status": "RECRUITING",
         "pcd": "2028-04-30"},
        extra={"newer_statement": {"date": "2026-11-11", "url": ENGN_PR,
                                   "quote": "expects to provide an update on the detalimogene plus surfactant "
                                            "bladder rinse cohort mid- 2027"}}),
    row("readout_smmt_2027-06-30-os-interim", "SMMT", "Summit Therapeutics Inc.", "2027-06-30", "half", "2027-H1",
        "first half of 2027",
        "ivonescimab Phase 3 HARMONi-3 overall survival interim analysis (independent of PFS)", "Oncology", SMMT_URL,
        "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-04",
        "An interim analysis for OS independent of PFS is planned for the first half of 2027.",
        "interim analysis for overall survival", "First-line metastatic non-small cell lung cancer (NSCLC)",
        "ivonescimab (PD-1/VEGF bispecific antibody) plus chemotherapy", "HARMONi-3 (Phase 3, NCT05899608)",
        SMMT_RED + "The release plans the analysis; it does not say when results will be announced. "
        f"ClinicalTrials.gov NCT05899608 (read {DAY}): HARMONi-3, Phase 3, Active, not recruiting, enrollment 1600, "
        "primary completion 2028-12-31.",
        SMMT_LISTING, SMMT_REG),
    row("readout_smmt_2027-06-30-nsq-pfs", "SMMT", "Summit Therapeutics Inc.", "2027-06-30", "half", "2027-H1",
        "first half of 2027",
        "ivonescimab Phase 3 HARMONi-3 (non-squamous cohort) PFS analysis", "Oncology", SMMT_URL,
        "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-04",
        "For the non-squamous cohort, the number of events needed to conduct the PFS analysis is expected to be "
        "reached in the first half of 2027.",
        "PFS analysis (events needed expected to be reached)",
        "First-line metastatic non-squamous non-small cell lung cancer (NSCLC)",
        "ivonescimab (PD-1/VEGF bispecific antibody) plus chemotherapy",
        "HARMONi-3 (Phase 3, NCT05899608), non-squamous cohort",
        SMMT_RED + "The window is when the events for the analysis are expected, as Summit words it, not a date "
        "for results. The squamous and non-squamous cohorts are separately powered, with independent analyses "
        f"(Nov 30 release). ClinicalTrials.gov NCT05899608 (read {DAY}): primary completion 2028-12-31.",
        SMMT_LISTING, SMMT_REG),
    row("readout_radx_2027-03-31-rad101", "RADX", "Radiopharm Theranostics Limited", "2027-03-31", "quarter",
        "2027-Q1", "in Q1 2027",
        "RAD101 (18F-RAD101) Phase 2b imaging study final analyses (suspected recurrent brain metastases)",
        "Oncology", RADX_URL, "6-K exhibit 99.1", "2026-11-16",
        "Final analyses including specificity and complete diagnostic performance on follow-up planned to be "
        "reported in Q1 2027",
        "final analyses (specificity and complete diagnostic performance)",
        "Suspected recurrent brain metastases following radiotherapy", "RAD101 (18F-RAD101, PET imaging agent)",
        "Phase 2b imaging study (NCT06777433)",
        "The release (Sydney, 16 November 2026; headline \u201cRadiopharm Theranostics "
        "Presents Interim Analysis from Phase 2b Imaging Study of RAD101 ...\u201d) reports the interim analysis (32 "
        "participants; concordance with MRI 93.5% for all-lesion detection). Radiopharm's AGM deck (6-K exhibit "
        "99.2, November 25, 2026) lists \u201cRAD101 full sensitivity / specificity read-out\u201d on a timeline whose "
        f"quarter cannot be read from the text; no newer wording. ClinicalTrials.gov NCT06777433 (read {DAY}): Phase "
        "2b, Active, not recruiting, sponsor Radiopharm Theranostics, primary completion 2026-04-23; the release "
        "names no NCT number.",
        "Nasdaq: RADX (Radiopharm 6-K exhibit 99.1, 16 November 2026: \u201c(ASX:RAD, Nasdaq: RADX\u201d)",
        {"nct": "NCT06777433", "phase": "PHASE2", "sponsor": "Radiopharm Theranostics, Ltd",
         "status": "ACTIVE_NOT_RECRUITING", "pcd": "2026-04-23"}),
    row("readout_tnxp_2027-12-31-oasis", "TNXP", "Tonix Pharmaceuticals Holding Corp.", "2027-12-31", "year", "2027",
        "mid-2027",
        "TNX-102 SL Phase 2 OASIS topline data (acute stress reaction, investigator-initiated)", "CNS", TNXP_URL,
        "10-Q (quarter ended September 30, 2026)", "2026-11-09",
        "Topline data from the OASIS study is expected to be reported mid-2027.",
        "topline data", "Acute stress disorder / acute stress reaction (ASD/ASR)",
        "TNX-102 SL (cyclobenzaprine HCl sublingual)", "OASIS (Phase 2, NCT06636786; investigator-initiated)",
        "The 10-Q (Note 1) says \u201cTNX-102 SL is being developed to treat ASD/ASR under an investigator-initiated "
        "investigational new drug (\u201cIND\u201d) application\u201d at the University of North Carolina, funded by "
        "the U.S. Department of Defense. EDGAR full-text search for OASIS with TNX-102, Nov 10, 2026 to Jan 1, 2027: "
        f"no filing. ClinicalTrials.gov NCT06636786 (read {DAY}): OASIS, Phase 2, Recruiting, sponsor University "
        "of North Carolina, Chapel Hill (collaborators U.S. Department of Defense and Tonix), enrollment 180 "
        "(estimated), primary completion 2026-11 (estimated); the 10-Q names no NCT number and no phase for OASIS, "
        "so the phase comes from the registry (phase_source). \u201cmid-2027\u201d is shown as the year, as the "
        "CUV105 row.",
        "Nasdaq: TNXP (Tonix 10-Q cover: trading symbol \u201cTNXP\u201d, \u201cThe NASDAQ Global Select "
        "Market\u201d)",
        {"nct": "NCT06636786", "phase": "PHASE2", "sponsor": "University of North Carolina, Chapel Hill",
         "status": "RECRUITING", "pcd": "2026-11"},
        extra={"phase_source": {"url": "https://clinicaltrials.gov/study/NCT06636786",
                                "quote": "(Optimizing Acute Stress Reaction Interventions With TNX-102 SL - OASIS)",
                                "note": "Registry record for OASIS (phase PHASE2, sponsor University of North "
                                        "Carolina, Chapel Hill; Tonix a collaborator).",
                                "checked": DAY}}),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    mine = {r["id"] for r in ROWS}
    ch = []
    for r in ROWS:
        if r["id"] in ids:
            continue
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and x["d"] >= "2027-01-01"
                       and x["id"] not in mine for x in rows), r["id"]
        q = r["_d"]["guidance_text"]
        blob = json.dumps(r, ensure_ascii=False)
        assert r["d"][:4] in q and "\u2014" not in blob and "\u2013" not in blob, r["id"]
        assert "\x08" not in blob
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

# -*- coding: utf-8 -*-
"""apply_1230d_sweep.py -- OMW Dec 30, 2026 afternoon accuracy sweep (idempotent). Makes no row change.

Every source below was opened with WebFetch on 2026-12-30 between about 18:00 and 19:20 UTC (1:00 to 2:20 PM ET).
RULE 1: dates are calendar days as the sources print them; checks are stamped with the Eastern day (Dec 30), as
record_date_check.py does. Facts only; not investment advice. No PDUFA or readout row changes date or wording, so
there is no _corrections.json entry.

1. New filings since the morning sweeps. EDGAR full-text search (forms 8-K and 6-K, Dec 29 to Dec 31, 2026) on
   "PDUFA", "target action date", "Complete Response Letter" (0 hits), "topline", "FDA approval", "Food and Drug
   Administration", "Phase 3", "Phase 2", "clinical" and "forward-looking statements", plus name searches for every
   sponsor of a row in item 2 (Dec 28 to Dec 31). Filings that name a company with an open row:
     Cogent 8-K Dec 30 (already handled in PR 1023, not redone);
     Rafael Holdings 8-K EX-99.1 Dec 30, 2026 (rights offering release),
       https://www.sec.gov/Archives/edgar/data/1713863/000121390026133830/ea031692601ex99-1.htm :
       "In December 2026, the FDA accepted the NDA for filing, granted the application Priority Review" and "assigned
       a Prescription Drug User Fee Act goal date of June 28, 2027." Row pdufa_rfl_2027-06-28 unchanged; check recorded.
     Jasper 8-K Dec 30, 2026 (Items 5.07 and 8.01, preferred stock conversion effective Jan 4, 2027): no mention of
       vensobafusp alfa or data timing.
     IGC 8-K Dec 28, 2026 (Item 1.01 services agreement): no mention of CALMA or IGC-AD1.
     60 Degrees 8-K Dec 28, 2026 (EX-99.1 and 99.2, offering releases of Dec 21 and Dec 23): no babesiosis timing.
     Oncolytics 8-Ks Dec 28 and Dec 29 (certificate of change; SITC Spring posters): no new REO 033 or GOBLET timing
       (the Dec 29 one was already read this morning).
   Wires: BioSpace's press-release list for Dec 29 and 30 and Business Wire's pharmaceutical newsroom for Dec 30 hold
   nothing that touches an open row.

2. Rows whose date falls from Dec 30, 2026 to Jan 15, 2027, plus the open January 2027 month rows, re-read today at
   each row's check source (quotes in each check's note): 25 open PDUFA and Guided rows, all CONFIRMED (item list in
   CHECKS). The ten year-end readouts already recorded RESOLVED this morning (ALZN, BIOA, CGEM, MRNA, MNOV, TARA, VRTX,
   INCY ruxolitinib cream, DTIL, NVS) and the Decided PDUFA rows are not re-recorded.
   Read, no ledger entry (rows outside the ledger's scope): the five ClinicalTrials.gov Estimated rows dated Jan 15,
   2027 (ClinicalTrials.gov API, primary completion dates unchanged: NCT04756726 2027-01-31, NCT03152318 2027-01,
   NCT06328738 2027-01, NCT06636071 2027-01, NCT04957485 2027-01-01) and the J.P. Morgan Healthcare Conference row
   (organiser page: "The 45th Annual Healthcare Conference will take place on January 11-14, 2027 in San Francisco,
   California.").

3. argenx: EDGAR full-text search finds no argenx SE 6-K from Dec 20 to Dec 31, 2026 (newest 6-K naming efgartigimod
   is Dec 2, the EMPASSION topline release). argenx's newsroom (https://www.argenx.com/newsroom, read 14:10 UTC)
   lists Dec 16 (Unnatural Products acquisition closed) as its newest release; nothing on any PDUFA date. argenx rows
   unchanged.

4. FDA decisions Dec 29 and 30: FDA's Novel Drug Approvals 2026 page (content current as of 12/21/2026) ends at
   Lohypto (Dec 18); FDA press announcements end Dec 18; openFDA drugsfda (last_updated 2026-12-28) shows nothing
   dated after Dec 22 that matches an open row. Genentech's press releases (newest Dec 15) show no MOGAD action. No
   decision on an open row.

Leads, no row (not open rows on the site):
  Biofrontera (BFRI) 8-K EX-99.1 Dec 30, 2026: Ameluz sNDA for AK on the extremities "has a PDUFA target action date
    of August 5, 2027." https://www.sec.gov/Archives/edgar/data/1858685/000149315226058715/ex99-1.htm
  Anavex (AVXL) 8-K EX-99.1 Dec 29, 2026 (fiscal Q4 results): DDI study "Topline results are expected in the first
    calendar quarter of 2027." https://www.sec.gov/Archives/edgar/data/1314052/000173112226001574/e8146_ex99-1.htm
  Sol-Gel (SLGL) 6-K EX-99.1 Dec 30, 2026: plans to submit an NDA for SGT-610 "in the second quarter of 2027."
  Evolus (EOLS) Evolysse Sculpt FDA approval announced Dec 29, 2026 (device; for the device audit).

    python apply_1230d_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

RE = "Re-read 2026-12-30 (UTC, afternoon). "
NOSEC = " No 8-K or 6-K from Dec 28 to Dec 31, 2026 names it."

CHECKS = [
    ("readout_cmpx_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398382/0/en/compass-therapeutics-reports-2026-third-quarter-financial-results-and-provides-corporate-update.html",
     RE + "Compass Q3 release Nov 9, 2026, CTX-10726 section: \"An update on the study is expected later this year.\"" + NOSEC),
    ("readout_rgnx_2026-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/regenxbio-reports-third-quarter-2026-financial-results-and-operational-highlights-302930190.html",
     RE + "REGENXBIO Q3 release: \"Topline data from pivotal subretinal wet AMD studies, ATMOSPHERE and ASCENT, expected in Q4 2026\"." + NOSEC),
    ("readout_gpcr_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398932/0/en/structure-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights.html",
     RE + "Structure Q3 release Nov 9, 2026: \"Additional aleniglipron data expected in the fourth quarter of 2026 include topline results from three supplementary clinical trials\"." + NOSEC),
    ("readout_sndx_2026-12-31-revumenib", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3393699/0/en/syndax-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     RE + "Syndax Q3 release Nov 2, 2026: \"expects to publish safety and efficacy data from R/R NUP98r acute leukemia patients treated with revumenib\" in the fourth quarter of 2026." + NOSEC),
    ("readout_bhvn_2026-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/biohaven-reports-recent-business-developments-and-third-quarter-2026-financial-results-302924206.html",
     RE + "Biohaven Q3 release: \"The study is fully enrolled and randomized, dosing is ongoing, and topline data remains on track for the second half of 2026.\"" + NOSEC),
    ("readout_oncy_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/14/3380838/0/en/oncolytics-biotech-provides-update-on-goblet-study-clinical-data-and-final-pancan-grant-payment.html",
     RE + "Oncolytics Oct 14, 2026: \"Oncolytics expects to report final results from Cohort 4 in the fourth quarter of 2026.\" Oncolytics' 8-Ks of Dec 28 (certificate of change) and Dec 29, 2026 (SITC Spring posters) give no new Cohort 4 timing."),
    ("readout_alms_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3402170/0/en/alumis-reports-third-quarter-2026-financial-results-and-highlights-recent-business-updates.html",
     RE + "Alumis Q3 release Nov 12, 2026, envudeucitinib in plaque psoriasis: \"Long-term data: Phase 2, two-year safety data (4Q 2026).\"" + NOSEC),
    ("readout_crsp_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3393703/0/en/crispr-therapeutics-provides-business-update-and-reports-third-quarter-2026-financial-results.html",
     RE + "CRISPR Therapeutics Q3 release Nov 2, 2026: CTX611 \"with an update expected in the second half of 2026.\"" + NOSEC),
    ("readout_wve_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1631574/000119312526432690/d120442dex991.htm",
     RE + "Wave Q3 release (8-K EX-99.1, Oct 27, 2026): \"Wave expects to share data from the 600 mg (monthly) multidose cohort in the fourth quarter of 2026.\"" + NOSEC),
    ("readout_nams_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395208/0/en/newamsterdam-pharma-provides-corporate-update-and-reports-third-quarter-financial-results.html",
     RE + "NewAmsterdam Q3 release Nov 4, 2026: \"top-line data from our Phase 3 RUBENS trial expected around year-end\"." + NOSEC),
    ("readout_incy_2026-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     RE + "Incyte Q3 release Oct 29, 2026: \"Topline data from the Phase 2 proof-of-concept trial for povorcitinib in patients with asthma\" \"anticipated by year-end 2026.\"" + NOSEC),
    ("readout_bmy_2026-12-31-delocamten", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/14272/000001427226000022/q32026resultspresentatio.htm",
     RE + "BMS Q3 2026 results presentation, under \"Key next wave early-stage data 2026\": \"Delocamten (MYK-224) HFpEF (AURORA)\"." + NOSEC),
    ("pdufa_rhhby_2027-01-10", "CONFIRMED", "https://www.gene.com/media/press-releases/15124/2026-09-09/us-fda-grants-priority-review-for-genent",
     RE + "Genentech Sep 9, 2026: \"The FDA is expected to make a decision on approval in MOGAD by January 10, 2027.\" Genentech's press releases (newest Dec 15, 2026) show no MOGAD action."),
    ("pdufa_svra_2026-11-22", "CONFIRMED", "https://www.businesswire.com/news/home/20261120300122/en/Savara-Informed-That-FDA-Will-Not-Take-Action-on-the-Molgramostim-BLA-for-Autoimmune-Pulmonary-Alveolar-Proteinosis-Autoimmune-PAP-by-the-PDUFA-Date/",
     RE + "Savara Nov 20, 2026: the FDA \"has communicated that it will not meet the Prescription Drug User Fee Act (PDUFA) target action date\"; \"The review of the BLA is ongoing and no revised action date has been provided by the agency.\"" + NOSEC),
    ("readout_oncy_2026-12-31-pelareorep", "CONFIRMED", "https://ir.oncolyticsbiotech.com/press_releases/oncolytics-biotechr-provides-corporate-update-and-outlines-2027-strategic-priorities-and-clinical-milestones/",
     RE + "Oncolytics Dec 10, 2026: \"Report initial randomized clinical observations from REO 033 in January 2027.\" The Dec 28 and Dec 29, 2026 8-Ks give no new REO 033 timing."),
    ("readout_tngx_2027-01-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398261/0/en/tango-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-highlights.html",
     RE + "Tango Q3 release Nov 9, 2026: \"Disclose vopimetostat lung cancer monotherapy data in January 2027\"." + NOSEC),
    ("readout_tngx_2027-01-31-tng456", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398261/0/en/tango-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-highlights.html",
     RE + "Tango Q3 release Nov 9, 2026: \"Disclose TNG456 data in lung cancer, glioblastoma and other cancers in January 2027\"." + NOSEC),
    ("readout_jspr_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1788028/000121390026127455/ea031473601ex99-1.htm",
     RE + "Jasper 8-K EX-99.1 Dec 8, 2026: \"Interim 13-week Phase 2 proof-of-concept data of vensobafusp alfa (KP104) in IgAN patients expected in early January 2027.\" Jasper's 8-K filed Dec 30, 2026 (special meeting results; preferred stock conversion effective January 4, 2027) does not mention it."),
    ("readout_tecx_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1681087/000119312526449965/tecx-ex99_1.htm",
     RE + "Tectonic Q3 release (8-K EX-99.1): APEX \"Topline results are expected by the end of January 2027.\"" + NOSEC),
    ("readout_bcax_2027-01-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398297/0/en/bicara-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     RE + "Bicara Q3 release Nov 9, 2026: data \"from Phase 1b expansion cohort evaluating ficerafusp alfa both as monotherapy and in combination with pembrolizumab\" in 3L+ mCRC, in January 2027." + NOSEC),
    ("readout_ocs_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/08/3417199/0/en/r-d-day-highlights-advances-in-precision-dry-eye-treatment-and-eye-to-brain-neuroprotection.html",
     RE + "Oculis Dec 8, 2026: PREDICT-1 \"topline results are expected by the beginning of January 2027\"." + NOSEC),
    ("readout_pepg_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1835597/000119312526454469/pepg-ex99_1.htm",
     RE + "PepGen 8-K EX-99.1: \"Interim 10 mg/kg OLE safety and 5 mg/kg OLE clinical data are expected in January 2027.\"" + NOSEC),
    ("readout_prqr_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1612940/000110465926136111/tm2631525d2_ex99-1.htm",
     RE + "ProQR 6-K EX-99.1 (Dec 10, 2026 presentation): AX-0811 \"First two Phase 1 cohorts fully enrolled; data expected early January 2027.\"" + NOSEC),
    ("readout_sxtp_2027-01-31-babesiosis", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1946563/000121390026132206/ea0316355-424b4_60degrees.htm",
     RE + "60 Degrees prospectus dated Dec 21, 2026 (424B4): \"The study remains blinded, with unblinding and primary and secondary endpoint results expected in January 2027.\" The 8-K filed Dec 28, 2026 (offering releases of Dec 21 and Dec 23) gives no new timing."),
    ("readout_igc_2027-01-31-calma", "CONFIRMED", "https://www.accessnewswire.com/newsroom/en/biotechnology/igc-pharma-completes-dosing-in-phase-2-calma-trial-of-igc-ad1-for-agitation-in-alzhei-1253231",
     RE + "IGC Nov 18, 2026: the Company \"anticipates reporting topline results during the December 2026/January 2027 timeframe.\" IGC's 8-K filed Dec 28, 2026 (Item 1.01 services agreement) does not mention CALMA or IGC-AD1."),
    ("pdufa_rfl_2027-06-28", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1713863/000121390026133830/ea031692601ex99-1.htm",
     RE + "Rafael Holdings 8-K EX-99.1 Dec 30, 2026 (rights offering release): \"In December 2026, the FDA accepted the NDA for filing, granted the application Priority Review\" and \"assigned a Prescription Drug User Fee Act goal date of June 28, 2027.\" Same date as the Dec 28 release."),
]


def jtext(p):
    return io.open(os.path.join(HERE, p), encoding="utf-8").read()


def main():
    src = jtext(os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs"))
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, verdict, url, note in CHECKS:
        if rid not in ids:
            missing.append(rid)
            continue
        cur = dc["checks"].get(rid) or {}
        if cur.get("source") == url and cur.get("verdict") == verdict and cur.get("note") == note \
                and cur.get("sig") == current_sig(rid):
            continue
        prev = dict(cur)
        e = dc_record(dc, rid, verdict, url, note)
        if prev:
            pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
            if pr:
                e["prior"] = pr
        nd += 1
    if nd:
        dc_save(dc)
    print(f"_date_checks.json: {nd} check(s)")
    if missing:
        print("rows not in the dataset (skipped): " + ", ".join(missing))


if __name__ == "__main__":
    main()

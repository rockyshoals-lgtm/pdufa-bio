# -*- coding: utf-8 -*-
"""apply_1228d_sweep.py -- OMW Dec 28, 2026 accuracy sweep: date checks for the open rows /verified listed with no
check on file, re-checks of every open PDUFA goal from Dec 28, 2026 to Jan 31, 2027, and one /verified correction
(idempotent).

Every source below was opened with WebFetch on 2026-12-28 (UTC, the morning of Dec 28 Eastern) before anything was
written. RULE 1: dates are calendar days as the sources print them; the checks are stamped with the Eastern day, as
record_date_check.py does. Facts only; not investment advice. No row in the dataset changes: every source still
states the date, precision and wording the row carries.

1. 43 open PDUFA or readout rows with no check on file (build_verification_ledger.collect() on fb8ad0a7, rows whose
   "checked" was empty). Each was re-read at the row's own source; every one is CONFIRMED (0 fixed, 0 held). The quote
   read is in each check's note (the page publishes the verdict, day and link, never the note). For the rows due by
   early 2027 the sponsor's SEC filings since the source (EDGAR full-text search) and its newest releases were also
   read; nothing newer changes a date:
     IGC CALMA: IGC's Dec 23, 2026 8-K (convertible notes) says the proceeds are to "close out its Phase 2 CALMA trial"
       and gives no new timing.
     SXTP babesiosis: 60 Degrees' prospectus dated Dec 21, 2026 (424B4 filed Dec 23) restates it: "The study remains
       blinded, with unblinding and primary and secondary endpoint results expected in January 2027." That newer
       filing is the check's source.
     TGTX, MLTX P-OLARIS, OLMA OPERA-01, LRMR, REGN odronextamab, AZN tozorakimab: no SEC filing since the source names
       the drug or trial with a new date.

2. Open PDUFA rows with a goal date from Dec 28, 2026 to Jan 31, 2027 (six rows). Each was re-read at the document
   that states the date, and the sponsor's newest releases and SEC filings since Dec 20 were read for an approval,
   CRL, extension or new date. None found; all six CONFIRMED. The check's source stays the document that states the
   date (a newer release that does not mention the drug is named in the note only, never as the source, the lesson of
   item 3).
     COGT Dec 30, 2026: Nov 5 8-K EX-99.1 "PDUFA date of December 30, 2026"; the Dec 7 release (expects the date to be
       extended, no new date) is the newest on the drug; Dec 15, 16 and 22 releases give no new date.
     RHHBY Jan 10, 2027: Genentech Sep 9, 2026 "by January 10, 2027"; Genentech's newest releases (to Dec 15) have no
       MOGAD action. The Oct 15, 2026 Enspryng approval was thyroid eye disease, a separate application.
     DYN Jan 21, 2027: Dyne Q3 release Nov 5, 2026 (8-K EX-99.1) "PDUFA target action date of January 21, 2027";
       Dyne's newest release is Dec 16 (inducement grants).
     INSM Jan 28, 2027: Insmed Q3 release Oct 29, 2026; Drugs@FDA NDA 207356 shows no new efficacy supplement action;
       Insmed's Dec 28, 2026 DEFM14A (Sanofi merger) gives no new date.
     PRAX Jan 29, 2027: Praxis 8-K Dec 21, 2026 "The FDA target action date remains January 29, 2027."
     PHAR Jan 30, 2027: Pharming 6-K Sep 25, 2026; Drugs@FDA NDA 217759 shows no action after S-006 (Sep 11, 2026);
       Pharming's Dec 23 release (RUCONEST supply) does not mention Joenja.

3. /verified correction. From Dec 28, 2026 04:38 UTC (11:38 PM ET Dec 27) until the rebuild that started 10:53 UTC and deployed about 11:30 UTC (about 6:30 AM ET
   Dec 28), /verified showed the checks of five Dianthus rows (CAPTIVATE Part A, CAPTIVATE Part B, EMERGE and the two
   DNTH212 rows) citing Dianthus's Dec 8, 2026 call notice, which does not mention those trials. They now cite
   Dianthus's Dec 9, 2026 release (8-K EX-99.1) for CAPTIVATE and EMERGE and its Nov 4, 2026 Q3 release for DNTH212
   (apply_1228c_row_fixes.py item 3). One _corrections.json entry, dated 2026-12-28.

    python apply_1228d_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

AZN_APPX = "https://www.astrazeneca.com/content/dam/az/PDF/2026/9mq3/9M-and-Q3-2026-results-clinical-trials-appendix.pdf"
MLTX_DEC15 = "https://ir.moonlaketx.com/news-releases/news-release-details/moonlake-announces-pdufa-goal-date-its-biologics-license"
ADRX_Q3 = ("https://www.globenewswire.com/news-release/2026/11/12/3402192/0/en/adarx-reports-third-quarter-2026-financial-"
           "results-and-provides-business-updates.html")
CNSY_Q3 = ("https://www.globenewswire.com/news-release/2026/11/13/3403001/0/en/cerenome-reports-third-quarter-2026-financial-"
           "results-and-business-highlights-featuring-reyobiq-respect-lm-data-and-cnside-commercial-and-reimbursement-"
           "progress.html")
CTY_ASH = ("https://www.globenewswire.com/news-release/2026/12/12/3420327/0/en/city-therapeutics-presents-phase-1-data-for-"
           "city-fxi-and-nonclinical-data-for-city-tfr2-at-ash.html")
CTY_Q3 = ("https://www.globenewswire.com/news-release/2026/11/23/3408223/0/en/city-therapeutics-reports-third-quarter-2026-"
          "financial-results-and-business-highlights.html")
ELOX_Q3 = ("https://www.prnewswire.com/news-releases/eloxx-pharmaceuticals-reports-third-quarter-2026-financial-results-"
           "and-provides-business-update-302939970.html")
DNTH_DEC9 = "https://www.sec.gov/Archives/edgar/data/1690585/000169058526000051/dnth-ex99_1.htm"

M = "Re-read 2026-12-28 (UTC). "
CHECKS = [
    # ---- item 1: never-checked rows
    ("readout_nbtx_2027-01-23-asco-gi", "https://www.sec.gov/Archives/edgar/data/0001760854/000117184326008149/exh_991.htm",
     M + "Nanobiotix 6-K EX-99.1, Dec 17, 2026: updated data from the completed capecitabine cohort \"to be presented at "
     "the 2027 ASCO Gastrointestinal Cancers Symposium.\""),
    ("readout_igc_2027-01-31-calma", "https://www.accessnewswire.com/newsroom/en/biotechnology/igc-pharma-completes-dosing-"
     "in-phase-2-calma-trial-of-igc-ad1-for-agitation-in-alzhei-1253231",
     M + "IGC release Nov 18, 2026: \"The Company anticipates reporting topline results during the December 2026/January "
     "2027 timeframe\". IGC's Dec 23, 2026 8-K (notes) gives no new timing."),
    ("readout_sxtp_2027-01-31-babesiosis",
     "https://www.sec.gov/Archives/edgar/data/1946563/000121390026132206/ea0316355-424b4_60degrees.htm",
     M + "60 Degrees prospectus dated Dec 21, 2026 (424B4): \"The study remains blinded, with unblinding and primary and "
     "secondary endpoint results expected in January 2027.\" Same month as the Oct 6, 2026 release."),
    ("pdufa_regn_2027-02-28", "https://investor.regeneron.com/news-releases/news-release-details/regeneron-reports-third-"
     "quarter-2026-financial-and-operating",
     M + "Regeneron Q3 release Oct 30, 2026: the odronextamab BLA resubmission in R/R DLBCL \"has a target action date in "
     "February 2027.\" No SEC filing since Dec 18 names odronextamab."),
    ("pdufa_azn_2027-03-31_tozorakimab", "https://www.astrazeneca.com/media-centre/press-releases/2026/tozorakimab-"
     "demonstrated-statistically-significant-highly-clinically-meaningful-reduction-copd-exacerbations-oberon-titania-"
     "phase-iii-trials.html",
     M + "AstraZeneca 8 September 2026: \"The Prescription Drug User Fee Act date is anticipated during the first quarter "
     "of 2027\"."),
    ("pdufa_crmd_2027-03-31_rezzayo", "https://www.sec.gov/Archives/edgar/data/0001410098/000121390026110477/ea030895701ex99-1.htm",
     M + "CorMedix 8-K EX-99.1 Oct 19, 2026: Priority Review \"with a Prescription Drug User Fee Act (PDUFA) target action "
     "date in Q1 2027.\""),
    ("readout_gmab_2027-03-31-liger-hn2", "https://genmab.gcs-web.com/static-files/0ef844b2-a6f4-4a82-94c0-d6e8e560bc0d",
     M + "Genmab 2026 R&D Update deck, Dec 16, 2026: \"Phase 3 LiGeR-HN2 topline results expected Q1 2027\"."),
    ("readout_labt_2027-03-31-nu3", "https://www.prnewswire.com/news-releases/lakewood-amedex-biotherapeutics-announces-first-"
     "patient-dosed-in-phase-2a-clinical-trial-of-nu-3-for-infected-diabetic-foot-ulcers-302888387.html",
     M + "Lakewood-Amedex release Sep 24, 2026: \"Topline data from the Phase 2a study are expected in the first quarter "
     "of 2027.\""),
    ("readout_lrmr_2027-03-31-nomlabofusp-ole", "https://www.globenewswire.com/news-release/2026/11/16/3403379/0/en/larimar-"
     "therapeutics-reports-third-quarter-2026-financial-and-business-update.html",
     M + "Larimar Q3 release Nov 16, 2026: \"Open Label Study Safety Update: Q1 2027\". No SEC filing since names "
     "nomlabofusp."),
    ("readout_mltx_2027-03-31-izar2-wk16", MLTX_DEC15,
     M + "MoonLake release Dec 15, 2026: \"IZAR-2: Expected to announce Week 16 topline results in Q1 2027\"."),
    ("readout_olma_2026-06-15", "https://www.globenewswire.com/news-release/2026/11/10/3399295/0/en/olema-oncology-reports-"
     "third-quarter-2026-financial-and-operating-results.html",
     M + "Olema Q3 release Nov 10, 2026: \"On track to announce top-line data from the pivotal Phase 3 OPERA-01 trial in "
     "the first quarter of 2027\". No SEC filing since names OPERA-01."),
    ("pdufa_tak_2027-03-31_zasocitinib", "https://www.takeda.com/newsroom/newsreleases/2026/fda-priority-review-zasocitinib-psoriasis/",
     M + "Takeda Sep 14, 2026: \"The Prescription Drug User Fee Act (PDUFA) target action date is in the first quarter of "
     "calendar year 2027\"."),
    ("pdufa_teva_2027-03-31_ecopipam", "https://www.globenewswire.com/news-release/2026/08/19/3347619/0/en/index.html",
     M + "Teva Aug 19, 2026: accepted the NDA \"with a targeted action (PDUFA) date late in the first quarter of 2027.\""),
    ("readout_tgtx_2027-03-31-subq-briumvi",
     "https://www.sec.gov/Archives/edgar/data/1001316/000162828026071870/q3-26earningsprxexx991.htm",
     M + "TG Therapeutics Q3 release Nov 9, 2026: \"Top-line Phase 3 data are expected by year-end 2026 or early 2027.\" "
     "No SEC filing since names subcutaneous BRIUMVI."),
    ("pdufa_uthr_2027-04-26", "https://ir.unither.com/~/media/Files/U/United-Therapeutics-IR/documents/events-and-"
     "presentations/q3-2026-investor-presentation.pdf",
     M + "United Therapeutics Q3 deck Nov 4, 2026: \"April 26, 2027 PDUFA Date Set\"."),
    ("pdufa_abbv_trenibote_resub", "https://www.prnewswire.com/news-releases/abbvie-announces-resubmission-of-"
     "trenibotulinumtoxine-trenibote-biologics-license-application-to-us-food-and-drug-administration-302972982.html",
     M + "AbbVie Dec 22, 2026: \"The FDA will review the resubmission and determine the appropriate review classification "
     "and timeline.\" No PDUFA date; row stays a sort key."),
    ("pdufa_azn_2027-06-30_efzimfotase", "https://www.astrazeneca.com/media-centre/press-releases/2026/efzimfotase-alfa-"
     "granted-priority-review-us-as-treatment-for-patients-with-hypophosphatasia-aged-2-years-and-older.html",
     M + "AstraZeneca 18 September 2026: the PDUFA date \"is anticipated during the first half of 2027.\""),
    ("readout_azn_2027-06-30-balanced-hf", AZN_APPX,
     M + "AstraZeneca 9M/Q3 2026 clinical trials appendix: BalanceD-HF, Phase III, \"Data anticipated: H1 2027\"."),
    ("readout_azn_2027-06-30-baxduo-baltic", AZN_APPX,
     M + "AstraZeneca 9M/Q3 2026 clinical trials appendix: BaxDuo-Baltic, Phase II, \"Data anticipated: H1 2027\"."),
    ("pdufa_camrf_cam2029_resub", "https://www.camurus.com/media/press-releases/2026/camurus-resubmits-nda-to-the-fda-for-"
     "cam2029-in-acromegaly-in-the-us/",
     M + "Camurus 23 December 2026: \"The FDA will assign a new PDUFA target action date on acceptance of the "
     "resubmission.\" No date yet; row stays a sort key."),
    ("pdufa_iron_bitopertin_resub", "https://www.globenewswire.com/news-release/2026/12/23/3427141/0/en/disc-medicine-"
     "announces-resubmission-of-new-drug-application-to-fda-for-bitopertin-in-erythropoietic-protoporphyria-and-x-linked-"
     "protoporphyria.html",
     M + "Disc Dec 23, 2026: \"Disc anticipates an FDA decision by mid-2027, assuming a standard six-month review "
     "period.\" No PDUFA date yet; row stays a sort key."),
    ("readout_mltx_2027-06-30-izar1-wk52", MLTX_DEC15,
     M + "MoonLake release Dec 15, 2026: \"IZAR-1: Expected to announce Week 52 topline results in Q2 2027\"."),
    ("readout_adrx_2027-12-31-agazisiran-c3g", ADRX_Q3, M + "ADARx Q3 release Nov 12, 2026: \"C3G - 2H 2027\"."),
    ("readout_adrx_2027-12-31-agazisiran-igan-1yr", ADRX_Q3,
     M + "ADARx Q3 release Nov 12, 2026: \"2H 2027 (1-year eGFR stabilization data)\"."),
    ("readout_adrx_2027-12-31-agazisiran-igan-9mo", ADRX_Q3,
     M + "ADARx Q3 release Nov 12, 2026: \"IgAN - mid-2027 (9-month UPCR reduction data)\"."),
    ("readout_adrx_2027-12-31-agazisiran-pnh", ADRX_Q3, M + "ADARx Q3 release Nov 12, 2026: \"PNH - 2H 2027\"."),
    ("readout_adrx_2027-12-31-stop-hae", "https://www.globenewswire.com/news-release/2026/12/21/3425011/0/en/adarx-completes-"
     "enrollment-in-phase-3-clinical-trial-for-onvuzosiran-in-hereditary-angioedema.html",
     M + "ADARx Dec 21, 2026: \"Topline data from the STOP-HAE trial are anticipated in the second half of 2027.\""),
    ("readout_cnsy_2027-12-31-respect-gbm", CNSY_Q3,
     M + "Cerenome Q3 release Nov 13, 2026: \"Cerenome expects topline data in mid-2027 following additional patient "
     "follow-up\"."),
    ("readout_cnsy_2027-12-31-respect-lm", CNSY_Q3,
     M + "Cerenome Q3 release Nov 13, 2026: \"Continue dose escalation in LM Multi-dose study and follow patients in "
     "ReSPECT-GBM for the anticipated mid-2027 topline readouts from both trials.\""),
    ("readout_cty_2027-12-31-cityfxi-mad", CTY_ASH,
     M + "City Therapeutics Dec 12, 2026: \"data from the MAD portion of the study in late 2027.\""),
    ("readout_cty_2027-12-31-cityfxi-sad", CTY_ASH,
     M + "City Therapeutics Dec 12, 2026: \"City expects to report additional data from the SAD cohorts of the Phase 1 "
     "trial in mid-2027\"."),
    ("readout_cty_2027-12-31-cityrbp4", CTY_Q3,
     M + "City Therapeutics Q3 release Nov 23, 2026: \"Report initial data from Phase 1 trial in mid-2027.\""),
    ("readout_cty_2027-12-31-citytfr2", CTY_Q3,
     M + "City Therapeutics Q3 release Nov 23, 2026: \"initiate a Phase 1/2 trial in early 2027, with data expected in "
     "late 2027.\""),
    ("readout_elox_2027-12-31-exact-16wk", ELOX_Q3,
     M + "Eloxx Q3 release Nov 16, 2026: \"The Company expects to report topline data from the 16-week placebo-controlled "
     "portion in mid-2027\"."),
    ("readout_elox_2027-12-31-exact-32wk", ELOX_Q3,
     M + "Eloxx Q3 release Nov 16, 2026: \"and final 32-week data by the end of 2027.\""),
    ("readout_icu_2027-12-31-neutralize-aki", "https://globenewswire.com/news-release/2026/12/21/3425122/0/en/seastar-medical-"
     "achieves-80-enrollment-in-neutralize-aki-pivotal-trial-for-acute-kidney-injury-aki.html",
     M + "SeaStar Medical Dec 21, 2026: \"complete enrollment by mid-year 2027 with topline results from the pivotal trial "
     "by year-end 2027.\""),
    ("readout_ird_2027-12-31-opgx-lca5", "https://www.globenewswire.com/news-release/2026/12/17/3423388/0/en/opus-genetics-"
     "announces-first-participant-dosed-in-registrational-phase-3-trial-of-opgx-lca5-for-lca5-associated-inherited-"
     "retinal-disease.html",
     M + "Opus Genetics Dec 17, 2026: \"The Company remains on track to report topline six-month efficacy data by the end "
     "of 2027.\""),
    ("readout_ixhl_2027-12-31-dreamzz", "https://www.globenewswire.com/news-release/2026/12/16/3422540/0/en/incannex-"
     "healthcare-reports-significant-clinical-and-corporate-progress-in-2026-and-outlines-priorities-for-2027.html",
     M + "Incannex Dec 16, 2026: \"The study remains on track to deliver topline results in mid-2027.\""),
    ("readout_lxeo_2027-12-31-sunrise-fa2", "https://www.sec.gov/Archives/edgar/data/1907108/000119312526462015/lxeo-ex99_3.htm",
     M + "Lexeo corporate overview, November 2026 (8-K EX-99.3): \"Expect topline data in the second half of 2027 and a "
     "potential BLA filing in the first half of 2028\"."),
    ("readout_mltx_2027-12-31-izar2-wk52", MLTX_DEC15,
     M + "MoonLake release Dec 15, 2026: \"IZAR-2: Expected to announce Week 52 topline results in Q4 2027\"."),
    ("readout_mltx_2027-12-31-polaris", MLTX_DEC15,
     M + "MoonLake release Dec 15, 2026: \"Expected to announce results from the P-OLARIS trial in early 2027\". No SEC "
     "filing since names P-OLARIS."),
    ("readout_mltx_2027-12-31-vela-ole", MLTX_DEC15,
     M + "MoonLake release Dec 15, 2026: \"Expected presentation of 1-year VELA open-label extension (OLE) data in H2 "
     "2027\"."),
    ("pdufa_tlx_zircaix_resub", "https://www.globenewswire.com/news-release/2026/12/15/3422193/0/en/telix-files-tlx250-px-"
     "zircaix-bla-with-u-s-fda.html",
     M + "Telix Dec 15, 2026 (16:54 ET): \"U.S. regulatory decision in 2027, subject to FDA acceptance and review\". No "
     "PDUFA date; row stays a sort key."),
    # ---- item 2: PDUFA goals Dec 28, 2026 to Jan 31, 2027
    ("pdufa_cogt_2026-12-30", "https://www.sec.gov/Archives/edgar/data/1622229/000119312526449926/cogt-ex99_1.htm",
     M + "Cogent Nov 5, 2026 8-K EX-99.1: \"PDUFA date of December 30, 2026\". Newest on the drug is the Dec 7 release "
     "(expects the date to be extended, no new date); releases of Dec 15, 16 and 22 and SEC filings since Dec 18 give no "
     "new date. Row keeps the caveat."),
    ("pdufa_rhhby_2027-01-10", "https://www.gene.com/media/press-releases/15124/2026-09-09/us-fda-grants-priority-review-for-genent",
     M + "Genentech Sep 9, 2026: \"The FDA is expected to make a decision on approval in MOGAD by January 10, 2027.\" "
     "Genentech's releases to Dec 15 have no MOGAD action (the Oct 15 Enspryng approval was thyroid eye disease)."),
    ("pdufa_dyn_2027-01-21", "https://www.sec.gov/Archives/edgar/data/0001818794/000181879426000013/dyn-ex99_1.htm",
     M + "Dyne Q3 release Nov 5, 2026 (8-K EX-99.1): \"PDUFA target action date of January 21, 2027.\" Dyne's newest "
     "release is Dec 16 (inducement grants); no SEC filing since Dec 18 names z-rostudirsen."),
    ("pdufa_insm_2027-01-28", "https://www.prnewswire.com/news-releases/insmed-reports-third-quarter-2026-financial-results-"
     "and-provides-business-update-302922707.html",
     M + "Insmed Q3 release Oct 29, 2026: \"set a target action date of January 28, 2027, under the Prescription Drug User "
     "Fee Act (PDUFA).\" Drugs@FDA NDA 207356 has no new efficacy action; the Dec 28 DEFM14A (Sanofi merger) gives no "
     "new date."),
    ("pdufa_prax_2027-01-29", "https://www.sec.gov/Archives/edgar/data/1689548/000168954826000101/prax-20261221.htm",
     M + "Praxis 8-K Dec 21, 2026: \"The FDA target action date remains January 29, 2027.\" No SEC filing since names "
     "ulixacaltamide."),
    ("pdufa_phar_2027-01-30", "https://www.sec.gov/Archives/edgar/data/1828316/000182831626000041/pharmingannouncesusfdaacce.htm",
     M + "Pharming 6-K Sep 25, 2026: \"PDUFA) target action date of January 30, 2027.\" Drugs@FDA NDA 217759 shows no "
     "action after S-006 (Sep 11, 2026); Pharming's Dec 23 release does not mention Joenja."),
]

CORR = [{
    "date": "2026-12-28",
    "page": "/verified",
    "was": ("From 11:38 PM ET on December 27 to about 6:30 AM ET on December 28, 2026, the checks of five Dianthus rows "
            "(CAPTIVATE Part A, CAPTIVATE Part B, EMERGE and the two DNTH212 rows) linked Dianthus's December 8, 2026 "
            "conference call notice as their source. That notice does not mention those trials."),
    "now": ("The CAPTIVATE and EMERGE checks link Dianthus's December 9, 2026 release (8-K exhibit 99.1), which states "
            "their timing. The two DNTH212 checks link its November 4, 2026 third-quarter release, which states theirs."),
    "source": DNTH_DEC9,
}]


def jtext(p):
    return io.open(os.path.join(HERE, p), encoding="utf-8").read()


def jsave_like(p, raw, d):
    out = json.dumps(d, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else "")
    if out != raw:
        io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(out)
        return True
    return False


def main():
    changes = []
    src = jtext(os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs"))
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, url, note in CHECKS:
        if rid not in ids:
            missing.append(rid)
            continue
        cur = dc["checks"].get(rid) or {}
        if cur.get("source") == url and cur.get("verdict") == "CONFIRMED" and cur.get("note") == note \
                and cur.get("sig") == current_sig(rid):
            continue
        prev = dict(cur)
        e = dc_record(dc, rid, "CONFIRMED", url, note)
        if prev:
            pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
            if pr:
                e["prior"] = pr
        nd += 1
    if nd:
        dc_save(dc)
        changes.append(f"_date_checks.json: {nd} check(s)")
    if missing:
        changes.append("rows not in the dataset (skipped): " + ", ".join(missing))

    raw = jtext("_corrections.json")
    cor = json.loads(raw)
    added = 0
    for e in CORR:
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
            cor["entries"].append(e)
            added += 1
    if jsave_like("_corrections.json", raw, cor):
        changes.append(f"_corrections.json: {added} entr{'y' if added == 1 else 'ies'}")

    print(f"{len(changes)} change(s)")
    for c in changes:
        print("  " + c)


if __name__ == "__main__":
    main()

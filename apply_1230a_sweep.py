# -*- coding: utf-8 -*-
"""apply_1230a_sweep.py -- OMW Dec 30, 2026 accuracy sweep (idempotent).

Every source below was opened with WebFetch on 2026-12-30 (UTC; the small hours of Dec 30 Eastern) before anything
was written. RULE 1: dates are calendar days as the sources print them; the checks are stamped with the Eastern day,
as record_date_check.py does. Facts only; not investment advice. No PDUFA or readout row changes date or wording.

Scope: every open PDUFA goal and company-guided readout row whose date or window falls from Dec 30, 2026 to Feb 28,
2027 (61 rows), plus the open rows whose last check was older than Dec 20, 2026 or missing (342 more), nearest first.
For each sponsor, EDGAR full-text search (8-K and 6-K, Nov 18 to Dec 30, 2026) was run on the drug names and codes,
and every newer filing that names a row's drug was opened.

1. _date_checks.json: 242 checks (232 CONFIRMED, 10 RESOLVED; 0 fixed, 0 held). The quote read is in each
   check's note. The 61 rows in the Dec 30 to Feb 28 window are all re-checked; of the older rows, those due by
   mid-2027 plus a few later ones whose sponsors filed since. 161 open rows (windows from mid-2027 on) were not
   reached in this run and keep their earlier checks.
   Nothing found moves a date: Cogent (bezuclastinib, Dec 30) has stated no new date or decision (no filing naming
   the drug Dec 20 to Dec 30; Dec 7 release expects an extension); argenx has stated nothing new (Feb 2027 pediatric
   gMG row unchanged). The ten year-end readouts already reported (BIOA, CGEM, MNOV, TARA, MRNA, NVS, VRTX, ALZN,
   DTIL, INCY ruxolitinib cream) are recorded RESOLVED at the release each row's resolution cites.
   Leads read on the way, no row change: Century (CNTY-813) and CalciMedica (CMZ-103) narrowed 2027 to H2 2027 and
   mid-2027; Viatris's deck also lists cenerimod "Targeting Phase 3 readout in H1 2027" (no row on the site).

2. /verified check sources. Eighteen open rows' latest checks linked a document that does not state the row's date
   or window (or states a different one). Their checks now link the document that does (item 1), and one
   _corrections.json entry (date 2026-12-30) records it:
     BMS delocamten AURORA (was BMS's Dec 14 LIBREXIA release; now the Q3 2026 results presentation);
     Verastem AVMAPKI FAKZYNJA co-pack goal date and five VS-7375 / RAMP 301 readouts (was the Dec 15 ASCO GI
       release; now the Q3 presentation and Q3 release,
       https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/ );
     CytomX Varseta-M plus bevacizumab and CX-801 (was the Dec 15 ASCO GI release; now the Q3 release);
     Gilead once-weekly oral Yeztugo goal date (was the Dec 14 islatravir/lenacapavir release; now Gilead's
       acceptance release);
     Atossa EVANGELINE (was the SABCS abstracts release; now the Q3 release);
     Jasper updated IgAN data, Q1 2027 (was the Dec 8 release; now the Q3 release);
     Moleculin MIRACLE Part A and 2nd line efficacy (was the ASH 2026 abstract; now the Q3 release);
     Oruka ORCA-SURGE Week 16 (was the Dec 11 call notice; now the Q3 release);
     Oncolytics GOBLET Cohort 5 (was the Dec 10 release, verdict HELD; now the Oct 14 release, CONFIRMED);
     Praxis EMERALD (was the Q3 release, which said Q4 2026; now the Dec 15 8-K, "first quarter of 2027");
     Zai Lab zoci epNEC (was the ESMO data release, which says 2027; now the Q3 8-K exhibit, "first half of 2027").

3. Earnings: status.HOWL in _earnings_manual.json goes from kind "note" (stockholders approved the merger) to kind
   "ended". Werewolf Therapeutics' Form 8-K filed Dec 29, 2026,
   https://www.sec.gov/Archives/edgar/data/1785530/000119312526513492/d215333d8k.htm , Item 2.01: "Werewolf, Merger
   Sub and Ambros consummated the transactions contemplated by the Merger Agreement"; Explanatory Note: "Werewolf
   changed its name to "Ambros Therapeutics, Inc.""; Item 2.01: "commenced trading on The Nasdaq Global Select Market
   under the ticker symbol "AMBX" on December 29, 2026." The Dec 28, 2026 release (EX-99.1) "announced the completion
   of its previously announced merger". AMBX is not a tracked earnings ticker, so the entry carries no "see". One
   _corrections.json entry (date 2026-12-30). The neridronate readout row stays filed under HOWL (pipeline ticker).

Lead (no change): AATD is Serapha Bio, Inc. (formerly Boundless Bio, BOLD), not Adial. Its 8-K (date of report Dec
18, filed Dec 22, 2026), https://www.sec.gov/Archives/edgar/data/1782303/000119312526507016/d103009d8k.htm , lists
AATD on The Nasdaq Capital Market and says the stock "commenced trading on a post-Nasdaq Reverse Split and post-Merger
basis on December 22, 2026." The row names Serapha Bio, Inc. (AATD) correctly; first check recorded in item 1.

    python apply_1230a_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

HOWL_8K = "https://www.sec.gov/Archives/edgar/data/1785530/000119312526513492/d215333d8k.htm"
VSTM_Q3 = ("https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-"
           "Financial-Results-and-Highlights-Recent-Business-Updates/")

HOWL = {
    "kind": "ended",
    "date": "2026-12-28",
    "line": ("Werewolf Therapeutics completed its merger with Ambros Therapeutics on December 28, 2026 and changed its "
             "name to Ambros Therapeutics, Inc.; the combined company's stock began trading on the Nasdaq Global Select "
             "Market under the ticker AMBX on December 29, 2026. No further results are expected under HOWL."),
    "url": HOWL_8K,
    "link_text": "Form 8-K",
    "read_by_hand": ("2026-12-30: Werewolf Therapeutics Form 8-K filed December 29, 2026, Item 2.01: \"Werewolf, Merger "
                     "Sub and Ambros consummated the transactions contemplated by the Merger Agreement\" / \"commenced "
                     "trading on The Nasdaq Global Select Market under the ticker symbol \"AMBX\" on December 29, 2026.\" "
                     "Explanatory Note: \"Werewolf changed its name to \"Ambros Therapeutics, Inc.\"\" Exhibit 99.1, "
                     "release dated December 28, 2026: \"today announced the completion of its previously announced "
                     "merger with Werewolf Therapeutics, Inc.\""),
}

CORR = [
    {"date": "2026-12-30", "page": "/earnings/HOWL",
     "was": ("The HOWL earnings page said Werewolf Therapeutics' stockholders had approved its merger with Ambros "
             "Therapeutics and that the merger was expected to close on or about December 28, 2026."),
     "now": ("It states, from Werewolf's Form 8-K filed December 29, 2026, that the merger closed on December 28, 2026, "
             "that the company is now Ambros Therapeutics, Inc., and that its stock began trading on Nasdaq as AMBX on "
             "December 29, 2026. HOWL leaves the lists of report days."),
     "source": HOWL_8K},
    {"date": "2026-12-30", "page": "/verified",
     "was": ("Until December 30, 2026, /verified linked, as the latest check of eighteen open rows, a document that does "
             "not state that row's date or window: BMS delocamten AURORA; Verastem's AVMAPKI FAKZYNJA co-pack goal date "
             "and five VS-7375 and RAMP 301 readouts; CytomX Varseta-M plus bevacizumab and CX-801; Gilead's "
             "once-weekly oral Yeztugo goal date; Atossa EVANGELINE; Jasper's updated IgAN data; Moleculin MIRACLE Part "
             "A and second-line efficacy; Oruka ORCA-SURGE Week 16; and Oncolytics GOBLET Cohort 5. The checks of "
             "Praxis EMERALD and Zai Lab's zoci epNEC readout linked documents that give another window (fourth "
             "quarter of 2026, and 2027) than the row (first quarter of 2027, and first half of 2027)."),
     "now": ("Each of those checks links the company document that states the row's date or window, re-read on "
             "December 30, 2026; for Verastem, its third-quarter 2026 release and results presentation. No date "
             "changed."),
     "source": VSTM_Q3},
]

CHECKS = [
    ("readout_mnov_2026-12-31", "RESOLVED", "https://www.globenewswire.com/news-release/2026/12/23/3426619/7767/en/index.html",
     "MediciNova Dec 23, 2026 06:00 ET: \"MediciNova Announces Topline Results from the COMBAT-ALS Phase 2b/3 Clinical Trial of MN-166 (ibudilast)\". Reported inside the 2026 window; the row's resolution cites this release."),
    ("readout_cgem_2026-12-31", "RESOLVED", "https://www.globenewswire.com/news-release/2026/12/22/3425857/0/en/cullinan-therapeutics-showcases-deep-and-durable-clinical-responses-across-three-autoimmune-diseases-with-cd19-t-cell-engager-cln-978.html",
     "Cullinan Dec 22, 2026: \"Cullinan Therapeutics Showcases Deep and Durable Clinical Responses Across Three Autoimmune Diseases\" with CLN-978. Reported inside the December 2026 window; the row's resolution cites this release."),
    ("readout_vrtx_2026-12-31", "RESOLVED", "https://www.businesswire.com/news/home/20261221109635/en/Vertex-Provides-Update-on-Phase-12-GALILEO-Study-of-VX-670-in-Myotonic-Dystrophy-Type-1",
     "Vertex Dec 21, 2026: \"Vertex Provides Update on Phase 1/2 GALILEO Study of VX-670 in Myotonic Dystrophy Type 1\". Reported inside the 2026 window; the row's resolution cites this release."),
    ("readout_alzn_2026-08-31", "RESOLVED", "https://www.prnewswire.com/news-releases/alzamend-neuro-announces-full-data-from-massachusetts-general-hospital-brain-imaging-study-al001-bioequivalent-to-lithium-carbonate-in-the-blood-with-favorable-trends-in-brain-lithium-delivery-302972775.html",
     "Alzamend Dec 21, 2026 08:26 ET: \"Alzamend Neuro Announces Full Data from Massachusetts General Hospital Brain Imaging Study\". Reported inside the December 2026 window; the row's resolution cites this release."),
    ("readout_dtil_2026-12-31", "RESOLVED", "https://www.sec.gov/Archives/edgar/data/1357874/000162828026070542/ex993dmddsmbsafetyreview11.htm",
     "Precision BioSciences Nov 5, 2026 (8-K EX-99.3): \"No serious adverse events or adverse events of special interest were reported in the first patient through week eight.\" The row's resolution cites this release."),
    ("readout_mrna_2026-12-31", "RESOLVED", "https://www.globenewswire.com/news-release/2026/12/24/3427316/0/en/moderna-and-recordati-announce-positive-results-from-pivotal-study-of-mrna-3927-in-propionic-acidemia.html",
     "Moderna and Recordati Dec 24, 2026: \"Moderna and Recordati Announce Positive Results from Pivotal Study of mRNA-3927 in Propionic Acidemia\". Reported inside the 2026 window; the row's resolution cites this release."),
    ("readout_nvs_2026-12-31", "RESOLVED", "https://www.novartis.com/news/media-releases/novartis-provides-update-phase-iii-vayhit1-study-ianalumab-first-line-immune-thrombocytopenia",
     "Novartis Dec 21, 2026: \"The results numerically favored ianalumab but did not reach statistical significance.\" Reported inside the 2026 window; the row's resolution cites this release."),
    ("readout_incy_2026-12-31-ruxolitini", "RESOLVED", "https://www.businesswire.com/news/home/20261221740139/en/Incyte-Reports-Topline-Results-from-Phase-3-TRuE-HS-Program-Evaluating-Ruxolitinib-Cream-Opzelura-in-Patients-with-Hidradenitis-Suppurativa",
     "Incyte Dec 21, 2026: \"Incyte Reports Topline Results from Phase 3 TRuE-HS Program\". Reported inside the Q4 2026 window; the row's resolution cites this release."),
    ("readout_tara_2026-12-31", "RESOLVED", "https://www.globenewswire.com/news-release/2026/12/22/3426456/0/en/index.html",
     "Protara Dec 22, 2026 16:15 ET: \"All evaluable patients met the primary endpoint of increases in plasma choline levels at Week 8\". The row's resolution cites this release."),
    ("readout_bioa_2026-12-31", "RESOLVED", "https://www.sec.gov/Archives/edgar/data/1709941/000119312526506168/bioa-ex99_1.htm",
     "BioAge Dec 22, 2026 (8-K EX-99.1): \"BioAge Reports Positive Topline Phase 2 QUELL-CV Results for BGE-102\". Reported inside the Q4 2026 window; the row's resolution cites the same release."),
    ("readout_aatd_2027-12-31-serp01", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1782303/000119312526507016/d103009dex991.htm",
     "Re-read 2026-12-30 (UTC). Serapha Bio 8-K EX-99.1 (Dec 18, 2026): \"Serapha expects to dose the first patients in early 2027 and to disclose additional clinical data from SERP-01 by mid-2027.\" The 8-K (date of report Dec 18, filed Dec 22) cover lists trading symbol AATD on The Nasdaq Capital Market and says the stock \"commenced trading on a post-Nasdaq Reverse Split and post-Merger basis on December 22, 2026.\" Row names Serapha Bio, Inc. (AATD), formerly Boundless Bio (BOLD)."),
    ("pdufa_cogt_2026-12-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1622229/000119312526449926/cogt-ex99_1.htm",
     "Re-read 2026-12-30 (UTC, before the open Eastern). Cogent Nov 5, 2026 8-K EX-99.1: \"PDUFA date of December 30, 2026\". No Cogent or FDA statement of a new date or a decision found: EDGAR full-text search shows no filing naming bezuclastinib from Dec 20 to Dec 30, and the newest coverage (Dec 8-10) restates the Dec 7 release (extension expected, no revised date). Row keeps the caveat."),
    ("pdufa_cogt_2027-06-29", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1622229/000119312526449926/cogt-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Cogent Nov 5, 2026 8-K EX-99.1 still carries the AdvSM goal date; no SEC filing from Nov 18 to Dec 30 names bezuclastinib."),
    ("readout_incy_2026-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Incyte Q3 release Oct 29, 2026: povorcitinib asthma Phase 2 topline \"anticipated by year-end 2026\". No SEC filing from Nov 18 to Dec 30 names povorcitinib; no result found."),
    ("readout_incy_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Incyte Q3 release Oct 29, 2026: axatilimab plus ruxolitinib Phase 2 data \"expected to be presented at a medical meeting in the first quarter of 2027\". No SEC filing from Nov 18 to Dec 30 names axatilimab with a new date."),
    ("readout_incy_2028-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Incyte Q3 release Oct 29, 2026: DAWN-303 \"topline data anticipated in 2028\". No SEC filing since names INCB161734."),
    ("readout_incy_2029-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Incyte Q3 release Oct 29, 2026: NEXERA-303 \"topline data anticipated in 2029\". No SEC filing since names INCA33890."),
    ("readout_incy_2029-12-31-latarcibar", "CONFIRMED", "https://www.businesswire.com/news/home/20261029846124/en/Incyte-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Incyte Q3 release Oct 29, 2026: \"Topline data from the VIVID-6 study are anticipated in early 2029\". No SEC filing since names latarcibart."),
    ("readout_oncy_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/14/3380838/0/en/oncolytics-biotech-provides-update-on-goblet-study-clinical-data-and-final-pancan-grant-payment.html",
     "Re-read 2026-12-30 (UTC). Oncolytics Oct 14, 2026: \"Oncolytics expects to report final results from Cohort 4 in the fourth quarter of 2026.\" Oncolytics' Dec 29, 2026 8-K (SITC Spring posters, including pelareorep plus atezolizumab in squamous cell anal cancer on Feb 25, 2027) gives no new timing for the Cohort 4 final results."),
    ("readout_sndx_2026-12-31-revumenib", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3393699/0/en/syndax-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). Syndax Q3 release Nov 2, 2026: expects to publish revumenib safety and efficacy data in R/R NUP98r acute leukemia \"in the fourth quarter of 2026.\" No SEC filing from Nov 18 to Dec 30 names revumenib."),
    ("readout_sndx_2028-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3393699/0/en/syndax-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). Syndax Q3 release Nov 2, 2026: \"The Company expects topline data from the Phase 3 trial of axatilimab in combination with corticosteroids in early 2028.\" No SEC filing since gives a new date."),
    ("readout_crsp_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3393703/0/en/crispr-therapeutics-provides-business-update-and-reports-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). CRISPR Therapeutics Q3 release Nov 2, 2026: CTX611 \"with an update expected in the second half of 2026\". No SEC filing from Nov 18 to Dec 30 names CTX611."),
    ("readout_nams_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395208/0/en/newamsterdam-pharma-provides-corporate-update-and-reports-third-quarter-financial-results.html",
     "Re-read 2026-12-30 (UTC). NewAmsterdam Q3 release Nov 4, 2026: \"top-line data from our Phase 3 RUBENS trial expected around year-end\". No SEC filing from Nov 18 to Dec 30 names obicetrapib; no result found."),
    ("readout_cmpx_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398382/0/en/compass-therapeutics-reports-2026-third-quarter-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). Compass Q3 release Nov 9, 2026, CTX-10726 section: \"An update on the study is expected later this year.\" No SEC filing from Nov 18 to Dec 30 names CTX-10726."),
    ("readout_wve_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1631574/000119312526432690/d120442dex991.htm",
     "Re-read 2026-12-30 (UTC) at the SEC copy of Wave's Q3 release (8-K EX-99.1, Oct 27, 2026; the row's ir.wavelifesciences.com page refuses automated readers): \"Wave expects to share data from the 600 mg (monthly) multidose cohort in the fourth quarter of 2026.\" No SEC filing from Nov 18 to Dec 30 names WVE-006."),
    ("readout_bmy_2026-12-31-delocamten", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/14272/000001427226000022/q32026resultspresentatio.htm",
     "Re-read 2026-12-30 (UTC). BMS Q3 2026 results presentation, slide \"Significant data expected in 2026...and beyond\", under \"Key next wave early-stage data 2026\": \"Delocamten (MYK-224) HFpEF (AURORA)\". No SEC filing from Nov 18 to Dec 30 names delocamten."),
    ("readout_gpcr_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398932/0/en/structure-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights.html",
     "Re-read 2026-12-30 (UTC). Structure Q3 release Nov 9, 2026: \"Additional aleniglipron data expected in the fourth quarter of 2026 include topline results from three supplementary clinical\" studies (body composition, type 2 diabetes, SWITCH). No SEC filing from Nov 18 to Dec 30 names aleniglipron."),
    ("readout_gpcr_2028-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398932/0/en/structure-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights.html",
     "Re-read 2026-12-30 (UTC). Structure Q3 release Nov 9, 2026, ACCOMPLISH-1 and ACCOMPLISH-2: \"Topline data are expected in the second half of 2028.\" No SEC filing since gives a new date."),
    ("readout_alms_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3402170/0/en/alumis-reports-third-quarter-2026-financial-results-and-highlights-recent-business-updates.html",
     "Re-read 2026-12-30 (UTC). Alumis Q3 release Nov 12, 2026, under envudeucitinib in plaque psoriasis: \"Long-term data: Phase 2, two-year safety data (4Q 2026)\". Alumis' Dec 9, 2026 8-K winds down the long-term extension of the Phase 2b LUMUS trial in SLE, a different trial, and gives no new timing for the psoriasis two-year data."),
    ("readout_bhvn_2026-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/biohaven-reports-recent-business-developments-and-third-quarter-2026-financial-results-302924206.html",
     "Re-read 2026-12-30 (UTC). Biohaven Q3 release: RISE 3 \"topline data remains on track for the second half of 2026.\" Biohaven's Dec 3, 2026 8-K (SK license closing) gives no new RISE 3 timing; no other SEC filing from Nov 18 to Dec 30 names opakalim."),
    ("readout_bhvn_2027-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/biohaven-reports-recent-business-developments-and-third-quarter-2026-financial-results-302924206.html",
     "Re-read 2026-12-30 (UTC). Biohaven Q3 release: taldefgrobep alfa obesity trial, \"we now anticipate topline data from the monotherapy and combination therapy portions of the trial in 2H 2027.\" No SEC filing since gives a new date."),
    ("readout_rgnx_2026-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/regenxbio-reports-third-quarter-2026-financial-results-and-operational-highlights-302930190.html",
     "Re-read 2026-12-30 (UTC). REGENXBIO Q3 release: \"Topline data from pivotal subretinal wet AMD studies, ATMOSPHERE and ASCENT, expected in Q4 2026\". REGENXBIO's Dec 14, 2026 8-K (board appointment) gives no new timing."),
    ("pdufa_rhhby_2027-01-10", "CONFIRMED", "https://www.gene.com/media/press-releases/15124/2026-09-09/us-fda-grants-priority-review-for-genent",
     "Re-read 2026-12-30 (UTC). Genentech Sep 9, 2026: \"The FDA is expected to make a decision on approval in MOGAD by January 10, 2027.\" No SEC filing from Nov 18 to Dec 30 names Enspryng; no MOGAD action found."),
    ("pdufa_dyn_2027-01-21", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001818794/000181879426000013/dyn-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Dyne Q3 release Nov 5, 2026 (8-K EX-99.1): \"with a Prescription Drug User Fee Act (PDUFA) target action date of January 21, 2027\". No SEC filing from Nov 18 to Dec 30 names z-rostudirsen."),
    ("readout_vstm_2027-01-22", "CONFIRMED", "https://investor.verastem.com/news-releases/news-release-details/verastem-oncology-present-updated-data-2027-asco-gi-symposium",
     "Re-read 2026-12-30 (UTC). Verastem Dec 15, 2026: TARGET-D 101 late-breaking abstract LBA537 \"January 22, 2027, 4:45-5:30 p.m. PT\"."),
    ("readout_vstm_2027-01-22-avutometin", "CONFIRMED", "https://investor.verastem.com/news-releases/news-release-details/verastem-oncology-present-updated-data-2027-asco-gi-symposium",
     "Re-read 2026-12-30 (UTC). Verastem Dec 15, 2026: RAMP 205 poster (Abstract 818) \"January 22, 2027, 12:00-1:30 p.m. and 5:30-6:30 p.m. PT\"."),
    ("pdufa_vstm_2027-02-07", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1526119/000110465926123386/tm2628982d2_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Verastem Q3 2026 results presentation (8-K EX-99.1, Nov 5, 2026): \"FDA decision on NDA for AVMAPKI FAKZYNJA CO - PACK Blister Pack by February 7, 2027.\" Verastem's Q3 release says the same. No SEC filing from Nov 18 to Dec 30 names AVMAPKI with a new date."),
    ("readout_vstm_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Verastem Q3 release Nov 5, 2026: \"Plan to report mature data from the TARGET-D 101 mCRC cohort\" in Q1 2027. The Dec 15 ASCO GI release gives no new timing for it."),
    ("readout_vstm_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Verastem Q3 release Nov 5, 2026: \"Plan to report initial Phase 2 data from TARGET-D 201 in 2L PDAC in Q2 2027.\""),
    ("readout_vstm_2027-06-30-vs7375", "CONFIRMED", "https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Verastem Q3 release Nov 5, 2026: \"Expect to report initial data from the 1L mPDAC combination with gemcitabine/Nab-paclitaxel in early Q2 2027.\""),
    ("readout_vstm_2027-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Verastem Q3 release Nov 5, 2026: \"expect to report initial data from TARGET-D 202 in 2L NSCLC and TARGET-D 203 in 2L CRC in 2H 2027.\""),
    ("readout_vstm_2027-12-31-avutometin", "CONFIRMED", "https://www.businesswire.com/news/home/20261105389426/en/Verastem-Oncology-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Business-Updates/",
     "Re-read 2026-12-30 (UTC). Verastem Q3 release Nov 5, 2026: \"Report a topline readout of the primary endpoint in the RAMP 301 trial\" in mid-2027."),
    ("readout_ctmx_2027-01-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/15/3421937/37704/en/cytomx-therapeutics-to-present-interim-phase-1-data-for-varsetatug-masetecan-varseta-m-in-metastatic-colorectal-cancer-at-the-2027-asco-gastrointestinal",
     "Re-read 2026-12-30 (UTC). CytomX Dec 15, 2026: Varseta-M oral (Abstract 22) \"Saturday, January 23, 2027, 9:30 - 10:15 a.m. PT\"."),
    ("readout_ctmx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3397134/37704/en/cytomx-therapeutics-announces-q3-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). CytomX Q3 release Nov 5, 2026, Varseta-M plus bevacizumab: \"Initial clinical data is anticipated in 1H 2027.\" The Dec 15 release gives no new timing."),
    ("readout_ctmx_2027-06-30-cx801", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3397134/37704/en/cytomx-therapeutics-announces-q3-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). CytomX Q3 release Nov 5, 2026: \"Initial clinical data for CX-801 in combination with KEYTRUDA in advanced melanoma is expected in the first half of 2027.\""),
    ("readout_nbtx_2027-01-23-asco-gi", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001760854/000117184326008149/exh_991.htm",
     "Re-read 2026-12-30 (UTC). Nanobiotix 6-K EX-99.1, Dec 17, 2026: updated capecitabine cohort data \"including safety and early efficacy signals to be presented at the 2027 ASCO Gastrointestinal Cancers Symposium.\" No SEC filing after it names NBTXR3."),
    ("pdufa_insm_2027-01-28", "CONFIRMED", "https://www.prnewswire.com/news-releases/insmed-reports-third-quarter-2026-financial-results-and-provides-business-update-302922707.html",
     "Re-read 2026-12-30 (UTC). Insmed Q3 release Oct 29, 2026: the FDA \"set a target action date of January 28, 2027, under the Prescription Drug User Fee Act (PDUFA).\" No SEC filing after Nov 24 names ARIKAYCE."),
    ("pdufa_prax_2027-01-29", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1689548/000168954826000101/prax-20261221.htm",
     "Re-read 2026-12-30 (UTC). Praxis 8-K Dec 21, 2026: \"The FDA target action date remains January 29, 2027.\" No SEC filing after it names ulixacaltamide."),
    ("pdufa_phar_2027-01-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1828316/000182831626000041/pharmingannouncesusfdaacce.htm",
     "Re-read 2026-12-30 (UTC). Pharming 6-K Sep 25, 2026: \"assigned a Prescription Drug User Fee Act (PDUFA) target action date of January 30, 2027.\" Pharming's Dec 2, 2026 6-K names Joenja without a new date; nothing later."),
    ("readout_oncy_2026-12-31-pelareorep", "CONFIRMED", "https://ir.oncolyticsbiotech.com/press_releases/oncolytics-biotechr-provides-corporate-update-and-outlines-2027-strategic-priorities-and-clinical-milestones/",
     "Re-read 2026-12-30 (UTC). Oncolytics Dec 10, 2026: \"Report initial randomized clinical observations from REO 033 in January 2027.\" The Dec 29, 2026 8-K (SITC Spring posters) gives no new REO 033 timing."),
    ("readout_oncy_2027-02-28", "CONFIRMED", "https://ir.oncolyticsbiotech.com/press_releases/oncolytics-biotechr-provides-corporate-update-and-outlines-2027-strategic-priorities-and-clinical-milestones/",
     "Re-read 2026-12-30 (UTC). Oncolytics Dec 10, 2026: \"Report an expanded randomized clinical dataset in mid-February 2027, accompanied by an investor webinar.\""),
    ("readout_oncy_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/14/3380838/0/en/oncolytics-biotech-provides-update-on-goblet-study-clinical-data-and-final-pancan-grant-payment.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Oncolytics Oct 14, 2026: \"Initial results from Cohort 5 are expected in the first half of 2027\", with the caveat that the timeline could be extended. Oncolytics' Dec 10 and Dec 29, 2026 releases do not mention Cohort 5, so they neither restate nor withdraw it."),
    ("readout_igc_2027-01-31-calma", "CONFIRMED", "https://www.accessnewswire.com/newsroom/en/biotechnology/igc-pharma-completes-dosing-in-phase-2-calma-trial-of-igc-ad1-for-agitation-in-alzhei-1253231",
     "Re-read 2026-12-30 (UTC). IGC Nov 18, 2026: \"The Company anticipates reporting topline results during the December 2026/January 2027 timeframe\". IGC's Dec 3 and Dec 4, 2026 8-Ks give no new timing; no result found."),
    ("readout_tngx_2027-01-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398261/0/en/tango-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-highlights.html",
     "Re-read 2026-12-30 (UTC). Tango Q3 release Nov 9, 2026: \"Disclose vopimetostat lung cancer monotherapy data in January 2027\". No SEC filing from Nov 18 to Dec 30 names vopimetostat."),
    ("readout_tngx_2027-01-31-tng456", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398261/0/en/tango-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-highlights.html",
     "Re-read 2026-12-30 (UTC). Tango Q3 release Nov 9, 2026: \"Disclose TNG456 data in lung cancer, glioblastoma and other cancers in January 2027\". No SEC filing from Nov 18 to Dec 30 names TNG456."),
    ("readout_bcax_2027-01-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398297/0/en/bicara-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). Bicara Q3 release Nov 9, 2026: present data from the Phase 1b expansion cohort of ficerafusp alfa in 3L+ mCRC \"in January 2027.\" Bicara's 8-K filed Dec 23, 2026 (WuXi Biologics supply agreement) gives no data timing."),
    ("readout_bcax_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398297/0/en/bicara-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). Bicara Q3 release Nov 9, 2026: \"Expect topline results from an interim analysis of the FORTIFI-HN01 pivotal trial in 1L R/M HPV-negative HNSCC in mid-2027.\" The Dec 23, 2026 8-K gives no new timing."),
    ("readout_ocs_2026-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/08/3417199/0/en/r-d-day-highlights-advances-in-precision-dry-eye-treatment-and-eye-to-brain-neuroprotection.html",
     "Re-read 2026-12-30 (UTC). Oculis Dec 8, 2026: PREDICT-1 \"topline results are expected by the beginning of January 2027\". No SEC filing after Dec 8 names licaminlimab; no result found."),
    ("readout_prqr_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1612940/000110465926136111/tm2631525d2_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). ProQR 6-K EX-99.1 (Dec 10, 2026 presentation): AX-0811 \"First two Phase 1 cohorts fully enrolled; data expected early January 2027\". Same timing as the row's Nov 2026 source (\"initial AX-0811 Phase 1 target engagement data expected in early January 2027\")."),
    ("readout_prqr_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1612940/000110465926136111/tm2631525d2_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). ProQR 6-K EX-99.1 (Dec 10, 2026 presentation): AX-0422 \"anticipated initial clinical data readout in the first half of 2027\". Same as the row's Nov 2026 source (\"initial data expected in the first half of 2027\")."),
    ("readout_tecx_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1681087/000119312526449965/tecx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Tectonic Q3 release (8-K EX-99.1): APEX \"Topline results are expected by the end of January 2027.\" No SEC filing from Nov 18 to Dec 30 names TX45."),
    ("readout_tecx_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1681087/000119312526449965/tecx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Tectonic Q3 release: ALPINE \"Interim topline results are expected in the second half of 2027.\""),
    ("readout_tecx_2027-12-31-tx2100", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1681087/000119312526449965/tecx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Tectonic Q3 release: TERRA \"Interim topline results are expected by year-end 2027.\""),
    ("readout_jspr_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1788028/000121390026127455/ea031473601ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Jasper 8-K EX-99.1 Dec 8, 2026: \"Interim 13-week Phase 2 proof-of-concept data of vensobafusp alfa (KP104) in IgAN patients expected in early January 2027\". Jasper's Dec 16, 2026 8-K (Nasdaq listing, S-3) does not mention it."),
    ("readout_jspr_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/16/3403434/0/en/jasper-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Jasper Q3 release Nov 16, 2026: interim IgAN data and \"updated data in the first quarter of 2027\". The Dec 8 release moves only the interim data (to early January 2027) and does not withdraw the Q1 2027 update; the Dec 16 8-K does not mention it."),
    ("readout_pepg_2027-01-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1835597/000119312526454469/pepg-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). PepGen 8-K EX-99.1: \"Interim 10 mg/kg OLE safety and 5 mg/kg OLE clinical data are expected in January 2027.\" No SEC filing after Nov 23 names PGN-EDODM1."),
    ("readout_pepg_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1835597/000119312526454469/pepg-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). PepGen 8-K EX-99.1: FREEDOM2-DM1 12.5 mg/kg cohort \"results are expected in the first half of 2027.\""),
    ("readout_sxtp_2027-01-31-babesiosis", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1946563/000121390026132206/ea0316355-424b4_60degrees.htm",
     "Re-read 2026-12-30 (UTC). 60 Degrees prospectus dated Dec 21, 2026 (424B4): \"The study remains blinded, with unblinding and primary and secondary endpoint results expected in January 2027.\" The 8-K filed Dec 28, 2026 (offering pricing release, Dec 21) gives no new timing."),
    ("pdufa_agio_2026-11-01", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/30/3392151/31990/en/agios-announces-new-pdufa-goal-date-of-february-1-2027-for-mitapivat-sickle-cell-disease-snda-company-is-launch-ready-and-in-labeling-discussions-with-fda.html",
     "Re-read 2026-12-30 (UTC). Agios Oct 30, 2026: the PDUFA goal date for the sickle cell sNDA \"is now February 1, 2027.\" No SEC filing from Nov 18 to Dec 30 names mitapivat."),
    ("pdufa_gild_2027-02-02", "CONFIRMED", "https://www.gilead.com/news/news-details/2026/u-s--fda-accepts-gileads-application-for-investigational-once-weekly-oral-yeztugo-potentially-the-first-long-acting-pill-for-hiv-prevention",
     "Re-read 2026-12-30 (UTC) at the row's own source: \"The FDA has assigned a Prescription Drug User Fee Act (PDUFA) action date of February 2, 2027.\" Gilead and Merck's Dec 14, 2026 release concerns once-weekly islatravir/lenacapavir (PDUFA July 25, 2027), a separate application."),
    ("pdufa_bbio_2027-02-04", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1743881/000114036126039334/ef20083591_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). BridgeBio 8-K EX-99.1: \"The FDA has assigned a Prescription Drug User Fee Act (PDUFA) target action date of February 4, 2027\". BridgeBio's Nov 23, 2026 8-K concerns another application; no later filing names infigratinib."),
    ("pdufa_rhhby_2027-02-09_sunmo", "CONFIRMED", "https://www.gene.com/media/press-releases/15117/2026-06-17/fda-accepts-supplemental-biologics-licen",
     "Re-read 2026-12-30 (UTC). Genentech Jun 17, 2026: \"The FDA is expected to make a decision on approval by February 9, 2027.\" No SEC filing from Nov 18 to Dec 30 names Lunsumio."),
    ("pdufa_arqt_2027-02-23", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1787306/000178730626000049/pressreleaseex991q22026.htm",
     "Re-read 2026-12-30 (UTC) at the row's own source (Arcutis Q2 2026 release, 8-K EX-99.1): infant sNDA for ZORYVE cream 0.05% \"with a Prescription Drug User Fee Act (PDUFA) target action date of February 23, 2027.\" Arcutis' Dec 8 and Dec 22, 2026 8-Ks (the Dec 22 one a patent suit against Padagis) give no new date."),
    ("pdufa_sgioy_2027-02-23", "CONFIRMED", "https://www.shionogi.com/global/en/news/2026/07/20260717.html",
     "Re-read 2026-12-30 (UTC). Shionogi Jul 17, 2026: \"The FDA has set an action date of February 23, 2027 under the Prescription Drug User Fee Act (PDUFA).\" No SEC filing from Nov 18 to Dec 30 names Fetroja."),
    ("pdufa_cgem_2027-02-27", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1789972/000119312526210290/cgem-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Cullinan 8-K EX-99.1: \"The Prescription Drug User Fee Act (PDUFA) target action date is February 27, 2027.\" No SEC filing from Nov 18 to Dec 30 names zipalertinib."),
    ("pdufa_apmd_2027-02-28", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1745648/000119312526385355/apmd-ex99_1.htm",
     "Re-read 2026-12-30 (UTC) at the row's own source (Apnimed 8-K EX-99.1): \"The FDA has assigned a Prescription Drug User Fee Act (\"PDUFA\") target action date of February 28, 2027.\" Apnimed's Nov 23, 2026 8-K gives no new date."),
    ("pdufa_srpt_2027-02-28", "CONFIRMED", "https://www.businesswire.com/news/home/20260630779541/en/Sarepta-Announces-FDA-Acceptance-of-sNDAs-for-AMONDYS-45-and-VYONDYS-53",
     "Re-read 2026-12-30 (UTC). Sarepta Jun 30, 2026: \"The FDA has assigned a Prescription Drug User Fee Act (PDUFA) target action data of February 28, 2027.\" (sic). No SEC filing from Nov 18 to Dec 30 names AMONDYS with a new date."),
    ("pdufa_vrtx_2026-11-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261125185870/en/Vertex-Announces-Extension-of-PDUFA-Target-Action-Date-by-up-to-Three-Months-as-FDA-Completes-Review-of-the-Biologics-License-Application-for-Povetacicept-in-IgA-Nephropathy",
     "Re-read 2026-12-30 (UTC). Vertex Nov 25, 2026: \"the revised target action date for the FDA decision is no later than February 28, 2027.\" No SEC filing after it names povetacicept."),
    ("pdufa_argx_2027-02-28", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/22/3386023/0/en/argenx-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). argenx Q3 release Oct 22, 2026: pediatric gMG sBLA \"accepted for priority review by the FDA with a PDUFA target action date in February 2027\". argenx's Dec 2, 2026 6-K gives no new date; no argenx statement of a new date found (the Dec 29 news page recycled a January 2023 headline)."),
    ("readout_argx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/22/3386023/0/en/argenx-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). argenx Q3 release: \"Topline results from Phase 3 ADVANCE-NEXT study in primary ITP expected in first half of 2027\"."),
    ("readout_argx_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/22/3386023/0/en/argenx-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). argenx Q3 release: \"Topline results from Phase 3 EMVIGORATE and EMNERGIZE studies in CIDP anticipated in the second half of 2027\". The Dec 2, 2026 6-K gives no new timing."),
    ("readout_coag_2027-02-28", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399342/0/en/hemab-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). Hemab Q3 release Nov 10, 2026: \"Expects to present data from the ongoing VELORA Pioneer Phase 1/2 trial of HMB-002\" at the EAHAD Congress in February 2027. No SEC filing from Nov 18 to Dec 30 names HMB-002."),
    ("readout_coag_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399342/0/en/hemab-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). Hemab Q3 release: HMB-003 \"expects initial clinical data from the ongoing Phase 1 trial in mid-2027.\""),
    ("readout_alny_2027-02-28-aln2232", "CONFIRMED", "https://www.businesswire.com/news/home/20261029142833/en/Alnylam-Pharmaceuticals-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Period-Progress/",
     "Re-read 2026-12-30 (UTC). Alnylam Q3 release Oct 29, 2026: ALN-2232 Phase 1 data \"in conjunction with its fourth quarter and full year 2026 earnings call in February 2027.\" No SEC filing from Nov 18 to Dec 30 names ALN-2232."),
    ("pdufa_bmrn_2027-02-28", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1048477/000104847726000021/earningsrelease-2nov26ex991.htm",
     "Re-read 2026-12-30 (UTC). BioMarin Q3 release (8-K EX-99.1): VOXZOGO full approval in achondroplasia, \"a PDUFA target action date of February 28, 2027\". No SEC filing from Nov 18 to Dec 30 names VOXZOGO."),
    ("pdufa_bmrn_2027-05-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1048477/000104847726000021/earningsrelease-2nov26ex991.htm",
     "Re-read 2026-12-30 (UTC). BioMarin Q3 release: the FDA \"has set a PDUFA target action date of May 30, 2027 for its supplemental NDA\" for VOXZOGO in hypochondroplasia."),
    ("pdufa_pvla_2027-02-28", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1583648/000119312526496727/pvla-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Palvella 8-K EX-99.1 Dec 15, 2026: QTORIN rapamycin in microcystic lymphatic malformations, \"PDUFA target action date of February 28, 2027.\" No later filing names QTORIN."),
    ("pdufa_regn_2027-02-28", "CONFIRMED", "https://investor.regeneron.com/news-releases/news-release-details/regeneron-reports-third-quarter-2026-financial-and-operating",
     "Re-read 2026-12-30 (UTC). Regeneron Q3 release Oct 30, 2026: the odronextamab BLA resubmission \"has a target action date in February 2027.\" No SEC filing from Nov 18 to Dec 30 names Ordspono or odronextamab."),
    ("pdufa_svra_2026-11-22", "CONFIRMED", "https://www.businesswire.com/news/home/20261120300122/en/Savara-Informed-That-FDA-Will-Not-Take-Action-on-the-Molgramostim-BLA-for-Autoimmune-Pulmonary-Alveolar-Proteinosis-Autoimmune-PAP-by-the-PDUFA-Date/",
     "Re-read 2026-12-30 (UTC). Savara Nov 20, 2026: the FDA \"will not meet the Prescription Drug User Fee Act (PDUFA) target action date of November 22, 2026\"; \"no revised action date has been provided by the agency.\" No SEC filing from Nov 18 to Dec 30 names MOLBREEVI or molgramostim with a new date or a decision."),
    ("readout_dtil_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1357874/000162828026069115/q32026earningsrelease_final.htm",
     "Re-read 2026-12-30 (UTC). Precision BioSciences Q3 release: \"efficacy data at distinct timepoints expected to follow in H1 and H2 2027\". No SEC filing from Nov 18 to Dec 30 names PBGENE-DMD with new timing."),
    ("readout_dtil_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1357874/000162828026069115/q32026earningsrelease_final.htm",
     "Re-read 2026-12-30 (UTC). Precision BioSciences Q3 release: \"efficacy data at distinct timepoints expected to follow in H1 and H2 2027\"."),
    ("pdufa_exel_2026-12-03", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/939767/000093976726000114/exel20260930exhibit991.htm",
     "Re-read 2026-12-30 (UTC). Exelixis Q3 release (8-K EX-99.1): \"The updated PDUFA target action date is March 3, 2027.\" No SEC filing from Nov 18 to Dec 30 names zanzalintinib."),
    ("readout_exel_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/939767/000093976726000114/exel20260930exhibit991.htm",
     "Re-read 2026-12-30 (UTC). Exelixis Q3 release (8-K EX-99.1): \"Exelixis announced it expects topline results from the phase 3 STELLAR-304 pivotal trial in the first quarter of 2027.\" No SEC filing since names zanzalintinib."),
    ("pdufa_ntla_2027-03-10", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1652130/000119312526385194/ntla-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Intellia 8-K EX-99.1: \"granted the BLA Priority Review with a PDUFA target action date of March 10, 2027.\" No SEC filing from Nov 18 to Dec 30 names lonvoguran ziclumeran."),
    ("pdufa_cort_2026-12-17", "CONFIRMED", "https://ir.corcept.com/news-releases/news-release-details/corcept-receives-extension-fda-review-period-its-new-drug",
     "Re-read 2026-12-30 (UTC). Corcept: the FDA \"has extended the Prescription Drug User Fee Act (PDUFA) target action date\" for relacorilant \"by 90 days, to March 17, 2027.\""),
    ("readout_bivi_2027-03-20", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399434/0/en/biovie-invited-to-present-data-on-bezisterim-in-parkinson-s-disease-at-the-ad-pd2027-international-conference-on-alzheimer-s-parkinson-s-diseases.html",
     "Re-read 2026-12-30 (UTC). BioVie Nov 10, 2026: two presentations in the \"session being held on Saturday, March 20\" (AD/PD 2027), 9:10-9:25 a.m. and 9:25-9:40 a.m. BioVie's Dec 8, 2026 8-K (share repurchase) does not mention them."),
    ("pdufa_uncy_2027-03-25", "CONFIRMED", "https://ir.unicycive.com/news/detail/130/unicycive-therapeutics-announces-third-quarter-2026",
     "Re-read 2026-12-30 (UTC). Unicycive Q3 release Nov 16, 2026: the FDA \"set a PDUFA target action date of March 25, 2027\". No SEC filing from Nov 18 to Dec 30 names oxylanthanum carbonate."),
    ("pdufa_eton_2027-03-29", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001710340/000171034026000006/eton-2026q332026xexx991.htm",
     "Re-read 2026-12-30 (UTC). Eton Q3 release (8-K EX-99.1): \"An NDA with a March 29, 2027, PDUFA date is currently under FDA review\". The release names the product: \"Entered into an exclusive license and supply agreement for LIBERVANT.\" Aquestive's Dec 23, 2026 deck (licensor) gives no Libervant goal date; no Eton filing since gives a new date."),
    ("readout_nmra_2027-03-31", "CONFIRMED", "https://globenewswire.com/news-release/2026/12/10/3419049/0/en/neumora-therapeutics-announces-30-million-private-placement-financing-and-prioritization-of-nmra-215.html",
     "Re-read 2026-12-30 (UTC). Neumora Dec 10, 2026: \"Neumora expects to report data from the SAD in the first quarter of 2027.\" No later SEC filing names NMRA-215."),
    ("readout_ibio_2027-03-31", "CONFIRMED", "https://ir.ibioinc.com/news-events/press-releases/detail/268/ibio-reports-q1-fiscal-year-2027-financial-results-and-provides-corporate-update",
     "Re-read 2026-12-30 (UTC). iBio fiscal Q1 2027 release: \"iBio anticipates interim Phase 1 data of the SAD study in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names IBIO-600."),
    ("readout_nsrx_2027-03-31", "CONFIRMED", "https://ir.nasuspharma.com/press_releases/nasus-pharma-presents-data-at-acaai-2026-demonstrating-ns002-reached-the-therapeutic-epinephrine-threshold-faster-than-an-autoinjector-after-repeat-dosing-and-under-severe-nasal-congestion/",
     "Re-read 2026-12-30 (UTC). Nasus Pharma ACAAI 2026 release: \"confident in the program as we prepare to initiate the NS002 pivotal study before the end of 2026\" and \"a topline data readout in the first quarter of 2027\". No SEC filing from Nov 18 to Dec 30 names NS002."),
    ("readout_orka_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398930/0/en/oruka-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Oruka Q3 release Nov 9, 2026, ORCA-SURGE: \"the Company remains on track to report Week 16 data in the first quarter of 2027.\" Oruka's Dec 11 call notice and Dec 14, 2026 8-K (EVERLAST-A Week 52) do not mention ORKA-002, so they neither restate nor withdraw it. (The earlier check cited the Dec 11 call notice, which does not carry this sentence.)"),
    ("readout_orka_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/907654/000121390026129117/ea031535101ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Oruka 8-K EX-99.1, Dec 14, 2026 (EVERLAST-A Week 52 results), Next Steps: the company \"plans to share EVERLAST-B 52-week data\" in the second half of 2027. Same as the row."),
    ("readout_mbrx_2026-09-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/16/3403393/0/en/moleculin-biotech-reports-third-quarter-2026-financial-results-as-pivotal-miracle-trial-advances-toward-key-q1-2027-data-readout.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Moleculin Q3 release Nov 16, 2026: \"The Company remains on track to report comprehensive Part A data in the first quarter of 2027.\" Moleculin's Dec 14, 2026 8-K (interim MIRACLE data) says \"The second interim analysis is expected in early 2027\" and gives no new date for the full Part A readout."),
    ("readout_mbrx_2028-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/16/3403393/0/en/moleculin-biotech-reports-third-quarter-2026-financial-results-as-pivotal-miracle-trial-advances-toward-key-q1-2027-data-readout.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Moleculin Q3 release Nov 16, 2026, milestone \"2H 2028\": \"Primary efficacy data for MIRACLE 2nd line subjects\". The Dec 14 8-K gives no 2028 timing."),
    ("readout_pfe_2027-03-31", "CONFIRMED", "https://s206.q4cdn.com/795948973/files/doc_financials/2026/q3/Q3-2026-Earnings-Conference-Call-Prepared-Remarks-FINAL.pdf",
     "Re-read 2026-12-30 (UTC). Pfizer Q3 2026 prepared remarks: \"These include a readout from MEVPRO-1, which based on the current event rate is now expected in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names mevrometostat."),
    ("readout_mirm_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261103832135/en/Mirum-Pharmaceuticals-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Update/",
     "Re-read 2026-12-30 (UTC). Mirum Q3 release: \"Volixibat VANTAGE Phase 2b study in primary biliary cholangitis (PBC) topline data expected in Q1 2027.\" No SEC filing from Nov 18 to Dec 30 names volixibat."),
    ("readout_mirm_2027-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261103832135/en/Mirum-Pharmaceuticals-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Update/",
     "Re-read 2026-12-30 (UTC). Mirum Q3 release: \"MRM-3379 BLOOM Phase 2 in fragile X syndrome (FXS) topline data expected in 2027.\""),
    ("readout_vir_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261108631000/en/Vir-Biotechnology-Announces-Primary-Endpoint-Met-in-Pivotal-Phase-3-ECLIPSE-1-Trial-for-Elebsiran-and-Tobevibart-in-Chronic-Hepatitis-Delta/",
     "Re-read 2026-12-30 (UTC). Vir Nov 8, 2026: ECLIPSE 2 and ECLIPSE 3 \"with data expected in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names elebsiran."),
    ("readout_vir_2027-03-31-elebsiran", "CONFIRMED", "https://www.businesswire.com/news/home/20261108631000/en/Vir-Biotechnology-Announces-Primary-Endpoint-Met-in-Pivotal-Phase-3-ECLIPSE-1-Trial-for-Elebsiran-and-Tobevibart-in-Chronic-Hepatitis-Delta/",
     "Re-read 2026-12-30 (UTC). Vir Nov 8, 2026: ECLIPSE 2 and ECLIPSE 3 \"with data expected in the first quarter of 2027.\""),
    ("readout_tlsi_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261110152164/en/TriSalus-Life-Sciences-Reports-Third-Quarter-2026-Results/",
     "Re-read 2026-12-30 (UTC). TriSalus Q3 release: \"remains on track to deliver the first multi-center U.S. data on thyroid artery embolization in the first quarter of 2027.\""),
    ("readout_enta_2026-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261116633822/en/Enanta-Pharmaceuticals-Reports-Financial-Results-for-its-Fiscal-Fourth-Quarter-and-Year-Ended-September-30-2026/",
     "Re-read 2026-12-30 (UTC). Enanta FY release Nov 16, 2026: EDP-978 \"Enanta now expects to report topline data from the trial in the first quarter of 2027.\" No SEC filing since names EDP-978."),
    ("readout_enta_2027-03-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261116633822/en/Enanta-Pharmaceuticals-Reports-Financial-Results-for-its-Fiscal-Fourth-Quarter-and-Year-Ended-September-30-2026/",
     "Re-read 2026-12-30 (UTC). Enanta FY release: \"Topline data from LOTUS are expected in the first quarter of 2027.\" No SEC filing since names zelicapavir."),
    ("readout_enta_2027-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261116633822/en/Enanta-Pharmaceuticals-Reports-Financial-Results-for-its-Fiscal-Fourth-Quarter-and-Year-Ended-September-30-2026/",
     "Re-read 2026-12-30 (UTC). Enanta FY release: \"Topline data from the Phase 2b portion of RESOLVE are expected in 2027.\""),
    ("readout_arqt_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395758/0/en/arcutis-announces-third-quarter-2026-financial-results-and-provides-business-update.html",
     "Re-read 2026-12-30 (UTC). Arcutis Q3 release: Phase 2 proof-of-concept studies of ZORYVE foam 0.3% \"for the treatment of hidradenitis suppurativa,\" and \"expects to report results, as well as a decision on program advancement, in the first quarter of 2027.\" Arcutis' Dec 8, 2026 8-K reports the separate pediatric vitiligo study; the Dec 22 8-K is a patent suit."),
    ("readout_dsgn_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395772/0/en/design-therapeutics-announces-third-quarter-2026-financial-results-and-recent-business-updates.html",
     "Re-read 2026-12-30 (UTC). Design Q3 release: DT-216P2 \"data following 12 weeks of treatment expected in the first quarter of 2027\". No SEC filing from Nov 18 to Dec 30 names DT-216P2."),
    ("readout_dsgn_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395772/0/en/design-therapeutics-announces-third-quarter-2026-financial-results-and-recent-business-updates.html",
     "Re-read 2026-12-30 (UTC). Design Q3 release, DT-818: \"Design anticipates reporting data from this trial in 2027.\""),
    ("readout_dsgn_2027-12-31-dt168", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395772/0/en/design-therapeutics-announces-third-quarter-2026-financial-results-and-recent-business-updates.html",
     "Re-read 2026-12-30 (UTC). Design Q3 release, DT-168 Phase 2 biomarker trial: \"with data expected in 2027\"."),
    ("readout_sldb_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395847/0/en/solid-biosciences-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Solid Q3 release: SGT-212 \"Solid expects to report initial data in the first quarter of 2027, subject to participant enrollment.\" No SEC filing from Nov 18 to Dec 30 names SGT-212."),
    ("readout_sldb_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/04/3395847/0/en/solid-biosciences-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Solid Q3 release: SGT-501 \"with initial safety data anticipated in the first half of 2027, subject to participant enrollment.\""),
    ("readout_crvs_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396993/0/en/corvus-pharmaceuticals-provides-business-update-and-reports-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Corvus Q3 release: China Phase 1b/2 cohort 1 \"results from this cohort are anticipated in March 2027\". Corvus' Dec 14, 2026 8-K (ALPS data) gives no new timing."),
    ("readout_crvs_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396993/0/en/corvus-pharmaceuticals-provides-business-update-and-reports-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Corvus Q3 release: Phase 1b hidradenitis suppurativa trial \"Initial data from the trial is anticipated in the 1H 2027.\" The Dec 14 8-K gives no new timing."),
    ("readout_prax_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1689548/000168954826000099/prax-20261215.htm",
     "Re-read 2026-12-30 (UTC) at the filing that states the row's window. Praxis 8-K (event Dec 15, signed Dec 16, 2026): EMERALD \"is now expected to be unblinded for readout in the first quarter of 2027.\" (The Q3 release had said Q4 2026; the row already carries Q1 2027.)"),
    ("readout_sepn_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398924/0/en/septerna-highlights-business-progress-and-reports-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Septerna Q3 release: \"SAD / MAD Data Expected in Q1 2027\" for SEP-479. No SEC filing from Nov 18 to Dec 30 names SEP-479."),
    ("readout_ovid_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399333/0/en/ovid-therapeutics-reports-business-updates-and-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Ovid Q3 release, OV329 PPR study: \"Ovid anticipates reading out topline data in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names OV329."),
    ("readout_ovid_2027-03-31-ov4071", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399333/0/en/ovid-therapeutics-reports-business-updates-and-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Ovid Q3 release: \"Phase 1 study of OV4071; topline results expected in the first quarter of 2027\"."),
    ("readout_ovid_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399333/0/en/ovid-therapeutics-reports-business-updates-and-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Ovid Q3 release: \"OV329 is advancing in a global, Phase 2 focal epilepsy study expected to read out in H2 2027\"."),
    ("readout_msle_2026-09-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401379/0/en/satellos-reports-third-quarter-2026-financial-results-and-highlights-company-progress.html",
     "Re-read 2026-12-30 (UTC). Satellos Q3 release: \"Topline data from BASECAMP's 12-week placebo-controlled period are expected in the first quarter of 2027.\" Satellos' Dec 15, 2026 8-K (Hercules loan agreement) names BASECAMP only in a covenant definition, with no timing."),
    ("readout_anvs_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/13/3402540/0/en/annovis-provides-corporate-updates-and-reports-third-quarter-2026-financial-results.html",
     "Re-read 2026-12-30 (UTC). Annovis Q3 release: last patient, last visit \"scheduled for December 31, 2026\" \"with database lock on February 8, 2027, and data readout in March 2027\". Annovis' Nov 27, 2026 8-K (NYSE notice) does not mention DUET-AD."),
    ("readout_canf_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1536196/000121390026129105/ea031537701ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Can-Fite 6-K EX-99.1, Dec 14, 2026: the pivotal Phase III psoriasis study, 247 patients enrolled for the interim analysis, with \"interim efficacy and safety data expected in the first quarter of 2027.\" Same as the Nov 18 release; the Dec 21, 2026 6-K (Eurasian patent) gives no new timing."),
    ("readout_vrca_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/03/3414678/0/en/verrica-pharmaceuticals-announces-completion-of-enrollment-in-cove-3-the-second-of-two-pivotal-phase-3-trials-of-ycanth-for-the-treatment-o",
     "Re-read 2026-12-30 (UTC). Verrica Dec 3, 2026: \"COVE-2 and COVE-3 topline data expected in Q1 2027 and mid-2027, respectively\". No later SEC filing names YCANTH."),
    ("readout_vrca_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/03/3414678/0/en/verrica-pharmaceuticals-announces-completion-of-enrollment-in-cove-3-the-second-of-two-pivotal-phase-3-trials-of-ycanth-for-the-treatment-o",
     "Re-read 2026-12-30 (UTC). Verrica Dec 3, 2026: \"COVE-2 and COVE-3 topline data expected in Q1 2027 and mid-2027, respectively\"."),
    ("readout_veru_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/08/3417757/11676/en/veru-reports-fiscal-year-2026-financial-results-and-clinical-program-progress.html",
     "Re-read 2026-12-30 (UTC). Veru FY release Dec 8, 2026: \"reporting the results of a 32 week interim analysis which is expected in Q1 calendar year 2027\". No later SEC filing names enobosarm."),
    ("readout_veru_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/08/3417757/11676/en/veru-reports-fiscal-year-2026-financial-results-and-clinical-program-progress.html",
     "Re-read 2026-12-30 (UTC). Veru FY release Dec 8, 2026: \"Final topline clinical data is expected in the fourth quarter of calendar year 2027.\""),
    ("readout_crvo_2027-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418718/0/en/cervomed-announces-2027-strategic-priorities-and-anticipated-milestones.html",
     "Re-read 2026-12-30 (UTC). CervoMed Dec 9, 2026: \"oral presentation at the Alzheimer's & Parkinson's Diseases Conference in Barcelona, Spain in March 2027\". CervoMed's Dec 10, 2026 8-K gives no new timing."),
    ("readout_crvo_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418718/0/en/cervomed-announces-2027-strategic-priorities-and-anticipated-milestones.html",
     "Re-read 2026-12-30 (UTC). CervoMed Dec 9, 2026: nfvPPA topline \"is expected to be reported in the second quarter of 2027\"."),
    ("readout_crvo_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418718/0/en/cervomed-announces-2027-strategic-priorities-and-anticipated-milestones.html",
     "Re-read 2026-12-30 (UTC). CervoMed Dec 9, 2026: \"initial data from the neflamapimod arm of the trial is anticipated in the fourth quarter of 2027\"."),
    ("readout_mtva_2027-03-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/metavia-announces-completion-of-last-patient-visit-in-extended-24-week-phase-1-part-3a-study-of-da-1726-302941712.html",
     "Re-read 2026-12-30 (UTC). MetaVia release: \"Full Data from Parts 3A and 3B Expected in First Quarter of 2027\". MetaVia's Dec 16, 2026 8-K (MASH-TAG 2027 oral presentation of the previously reported Part 3B interim analysis) and Dec 17 8-K (private placement) give no new timing for the full data."),
    ("readout_spry_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001671858/000119312526449748/spry-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). ARS Pharmaceuticals 8-K EX-99.1: \"Interim data from the Phase 2b trial are expected in the first quarter of 2027, with full data later in 2027\". No SEC filing from Nov 18 to Dec 30 names ARS-2."),
    ("readout_spry_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001671858/000119312526449748/spry-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). ARS Pharmaceuticals 8-K EX-99.1: \"Interim data from the Phase 2b trial are expected in the first quarter of 2027, with full data later in 2027\"."),
    ("readout_ttrx_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0002023016/000121390026117180/ea031139901ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Turn Therapeutics 8-K EX-99.1: \"Turn Therapeutics expects to report topline results from the Phase 2b trial in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names GX-03."),
    ("readout_cbio_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1253689/000162828026073409/pressrelease-livefile.htm",
     "Re-read 2026-12-30 (UTC). Crescent Q3 release (8-K): \"Crescent is on track to report initial monotherapy data from ASCEND in the first quarter of 2027\". No SEC filing from Nov 18 to Dec 30 names CR-001."),
    ("readout_cbio_2027-03-31-cr003", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1253689/000162828026073409/pressrelease-livefile.htm",
     "Re-read 2026-12-30 (UTC). Crescent Q3 release: CR-003 \"proof-of-concept data are expected in the first quarter of 2027\"."),
    ("readout_cbio_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1253689/000162828026073409/pressrelease-livefile.htm",
     "Re-read 2026-12-30 (UTC). Crescent Q3 release: \"Crescent anticipates reporting initial data from APOLLO in the second half of 2027\"."),
    ("readout_tvrd_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1346830/000110465926126507/tvrd-ex99d1.htm",
     "Re-read 2026-12-30 (UTC). Tvardi 8-K EX-99.1: \"The Company expects to report topline data early in the first quarter of 2027 to allow for complete cohort evaluation.\" No later SEC filing names TTI-101 with new timing."),
    ("readout_vygr_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1640266/000119312526467226/d184454dex991.htm",
     "Re-read 2026-12-30 (UTC). Voyager 8-K EX-99.1 (Nov 2026): VY1706 \"initial acute safety data in the first quarter of 2027\". Voyager's 8-K signed Dec 10, 2026 (VY7523 discontinued, VY1706 prioritized) gives no new VY1706 timing."),
    ("readout_trda_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1689375/000168937526000063/entradatherapeuticsq32026e.htm",
     "Re-read 2026-12-30 (UTC). Entrada Q3 release (8-K): \"Company on track to report ELEVATE-44-201 Cohort 2 data in Q1 2027\". No SEC filing from Nov 18 to Dec 30 names ENTR-601-44."),
    ("readout_trda_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1689375/000168937526000063/entradatherapeuticsq32026e.htm",
     "Re-read 2026-12-30 (UTC). Entrada Q3 release, ELEVATE-45-201: \"Company on track to report data in H1 2027\"."),
    ("readout_hcwb_2027-03-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1828673/000149315226052053/ex99-1.htm",
     "Re-read 2026-12-30 (UTC). HCW Biologics 8-K EX-99.1: \"the Phase 1 readout and determination of the Recommended Phase 2 Dose are expected in the first quarter of 2027.\" No SEC filing from Nov 18 to Dec 30 names HCW9302."),
    ("readout_hcwb_2027-03-31-hcw9302", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1828673/000149315226052053/ex99-1.htm",
     "Re-read 2026-12-30 (UTC). HCW Biologics 8-K EX-99.1: the company \"intends to present the full results of the Phase 1 clinical trial in an invited oral presentation at the 9th Treg-Directed Therapies Summit in March 2027 in Boston, Massachusetts.\""),
    ("pdufa_phvs_2027-04-23", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1830487/000119312526384472/phvs-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Pharvaris 6-K EX-99.1 slide: \"U.S. NDA and EU MAA Accepted FDA PDUFA goal April 23, 2027.\" No SEC filing from Nov 18 to Dec 30 names deucrictibant."),
    ("pdufa_imnm_2027-04-28", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1472012/000119312526344577/imnm-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Immunome 8-K EX-99.1: \"assigned a PDUFA target action date of April 28, 2027\". No SEC filing from Nov 18 to Dec 30 names varegacestat."),
    ("pdufa_axsm_2027-05-01", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1579428/000119312526442628/axsm-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Axsome 8-K EX-99.1: \"The PDUFA target action date is May 1, 2027.\" No SEC filing from Nov 18 to Dec 30 names AXS-12."),
    ("pdufa_qure_2027-05-01", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1590560/000110465926120915/tm2628699d1_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). uniQure 8-K EX-99.1: \"with a Prescription Drug User Fee Act (PDUFA) target action date of May 1, 2027.\" No SEC filing from Nov 18 to Dec 30 names the drug with a new date."),
    ("pdufa_bbio_2027-05-08", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1743881/000114036126029291/ef20078442_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). BridgeBio 8-K EX-99.1: \"The FDA has assigned a Prescription Drug User Fee Act (PDUFA) target action date of May 8, 2027\". BridgeBio's Nov 23, 2026 8-K concerns another application."),
    ("pdufa_idya_2027-05-30", "CONFIRMED", "https://www.prnewswire.com/news-releases/ideaya-biosciences-announces-fda-acceptance-of-new-drug-application-for-darovasertib-in-combination-with-crizotinib-for-patients-with-metastatic-uveal-melanoma-302952133.html",
     "Re-read 2026-12-30 (UTC). IDEAYA: \"The FDA granted priority review and has assigned a Prescription Drug User Fee Act (PDUFA) target action date of May 30, 2027.\" No SEC filing from Nov 18 to Dec 30 names darovasertib."),
    ("readout_idya_2027-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/ideaya-biosciences-reports-financial-results-for-the-third-quarter-2026-and-provides-a-business-update-302926978.html",
     "Re-read 2026-12-30 (UTC). IDEAYA Q3 release: \"IDEAYA plans to provide initial clinical data from its ongoing Phase 1 dose escalation trial in 2027\". No SEC filing since names IDE034."),
    ("pdufa_rfl_2027-06-28", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/28/3427660/0/en/rafael-holdings-announces-fda-acceptance-for-filing-and-granted-priority-review-of-new-drug-application-for-remibetadex-for-the-treatment-of-niemann-pick-disease-type-c.html",
     "First check, 2026-12-30 (UTC). Rafael Holdings Dec 28, 2026: \"FDA assigned a Prescription Drug User Fee Act (PDUFA) goal date of June 28, 2027.\" Same as Rafael's 8-K EX-99.1 filed Dec 28."),
    ("readout_drts_2027-06-30-impact", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1871321/000121390026132831/ea031664701ex99-1.htm",
     "First check, 2026-12-30 (UTC). Alpha Tau 6-K EX-99.1: \"Initial data from IMPACT, the Company's 48-patient multicenter pilot study\" of Alpha DaRT with first-line chemotherapy, \"expected in the first half of 2027.\""),
    ("readout_vtrs_2027-06-30", "CONFIRMED", "https://investor.viatris.com/static-files/c3d9702b-a84e-47fb-8c01-6a4ad4cafe90",
     "Re-read 2026-12-30 (UTC). Viatris presentation, slide 10, selatogrel: \"Targeting Phase 3 readout in H1 2027\". No SEC filing from Nov 18 to Dec 30 names selatogrel."),
    ("readout_vtrs_2027-06-30-mr130a01", "CONFIRMED", "https://investor.viatris.com/static-files/c3d9702b-a84e-47fb-8c01-6a4ad4cafe90",
     "Re-read 2026-12-30 (UTC). Viatris presentation, slide 9, norelgestromin weekly patch (MR-130A-01): \"Targeting Phase 3 readout in H1 2027\"."),
    ("readout_arct_2027-06-30", "CONFIRMED", "https://ir.arcturusrx.com/news-releases/news-release-details/arcturus-therapeutics-announces-third-quarter-2026-financial",
     "Re-read 2026-12-30 (UTC). Arcturus Q3 release: \"Phase 2 full data from Cohort 4 are planned for presentation in Q2 2027.\" No SEC filing from Nov 18 to Dec 30 names ARCT-032."),
    ("readout_arct_2027-12-31", "CONFIRMED", "https://ir.arcturusrx.com/news-releases/news-release-details/arcturus-therapeutics-announces-third-quarter-2026-financial",
     "Re-read 2026-12-30 (UTC). Arcturus Q3 release, ARCT-2601: \"top-line data expected in H2 2027.\""),
    ("readout_stro_2027-06-30", "CONFIRMED", "https://ir.sutrobio.com/press-releases/detail/239/sutro-biopharma-reports-third-quarter-2026-financial-results-and-business-highlights",
     "Re-read 2026-12-30 (UTC). Sutro Q3 release: \"next STRIVE-01 study update and initiate expansion cohorts in select indications in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names STRO-004."),
    ("readout_stro_2027-12-31", "CONFIRMED", "https://ir.sutrobio.com/press-releases/detail/239/sutro-biopharma-reports-third-quarter-2026-financial-results-and-business-highlights",
     "Re-read 2026-12-30 (UTC). Sutro Q3 release: \"The Company anticipates an initial Phase 1 data update in the second half of 2027.\""),
    ("readout_scnlf_2027-06-30", "CONFIRMED", "https://scancell.co.uk/wp-content/uploads/2026/11/19_Nov_2026-Scancell-Provides-Corporate-and-Clinical-Update-FINAL.pdf",
     "Re-read 2026-12-30 (UTC). Scancell Nov 19, 2026: \"More mature PFS data and interim overall survival (OS) data from SCOPE expected in H1 2027.\""),
    ("readout_sptx_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261102054810/en/Seaport-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Corporate-and-Clinical-Progress/",
     "Re-read 2026-12-30 (UTC). Seaport Q3 release: \"Topline data from the BUOY-1 trial are expected in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names GlyphAllo."),
    ("readout_sptx_2028-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261102054810/en/Seaport-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Corporate-and-Clinical-Progress/",
     "Re-read 2026-12-30 (UTC). Seaport Q3 release, GlyphAgo Phase 2a: \"Topline data from this trial are expected in early 2028.\""),
    ("readout_sptx_2028-12-31-glyphago", "CONFIRMED", "https://www.businesswire.com/news/home/20261102054810/en/Seaport-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Corporate-and-Clinical-Progress/",
     "Re-read 2026-12-30 (UTC). Seaport Q3 release, GlyphAgo Phase 2/3: \"Topline data from this trial are expected by year-end 2028.\""),
    ("readout_janx_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261105303093/en/Janux-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Business-Highlights/",
     "Re-read 2026-12-30 (UTC). Janux Q3 release: \"Additional clinical data from the Phase 1b study of JANX007 are expected to be presented at a medical congress\" in the first half of 2027. No SEC filing from Nov 18 to Dec 30 names JANX007."),
    ("readout_zlab_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm",
     "Re-read 2026-12-30 (UTC) at the row's own source. Zai Lab Q3 release (8-K EX-99.1, Nov 5, 2026), 2L+ epNEC: \"with topline data expected in the first half of 2027.\" (Zai Lab's same-day ESMO data release says \"with topline data expected in 2027\"; the row follows the 8-K, as its Dec 25 date history records.)"),
    ("readout_mane_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261110316485/en/Veradermics-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Corporate-and-Clinical-Progress/",
     "Re-read 2026-12-30 (UTC). Veradermics Q3 release, Study 306: \"The Company expects to report topline data in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names VDPHL01."),
    ("readout_anro_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261110590023/en/Alto-Neuroscience-Reports-Third-Quarter-2026-Financial-Results-and-Recent-Business-Highlights/",
     "Re-read 2026-12-30 (UTC). Alto Q3 release: \"Topline data are expected in 1H 2027 for ALTO-300 and mid-2027 for ALTO-100.\" No SEC filing from Nov 18 to Dec 30 names either drug."),
    ("readout_anro_2027-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261110590023/en/Alto-Neuroscience-Reports-Third-Quarter-2026-Financial-Results-and-Recent-Business-Highlights/",
     "Re-read 2026-12-30 (UTC). Alto Q3 release: \"Topline data are expected in 1H 2027 for ALTO-300 and mid-2027 for ALTO-100.\""),
    ("readout_anro_2027-12-31-alto207", "CONFIRMED", "https://www.businesswire.com/news/home/20261110590023/en/Alto-Neuroscience-Reports-Third-Quarter-2026-Financial-Results-and-Recent-Business-Highlights/",
     "Re-read 2026-12-30 (UTC). Alto Q3 release, PACE-1 (ALTO-207): \"Topline data are expected in 2H 2027.\""),
    ("readout_obx_2027-06-30", "CONFIRMED", "https://www.businesswire.com/news/home/20261112501893/en/Obsidian-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Business-Updates",
     "Re-read 2026-12-30 (UTC). Obsidian Q3 release: \"NSCLC Phase 1 data are expected in the first half of 2027\"."),
    ("readout_obx_2027-12-31", "CONFIRMED", "https://www.businesswire.com/news/home/20261112501893/en/Obsidian-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Business-Updates",
     "Re-read 2026-12-30 (UTC). Obsidian Q3 release, Agni-01: \"with topline data expected by year-end 2027.\""),
    ("readout_vor_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/30/3392178/0/en/vor-bio-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). Vor Bio Q3 release, UPSTREAM MG: \"Topline data anticipated in 1H 2027\". No SEC filing from Nov 18 to Dec 30 names telitacicept."),
    ("readout_krys_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3392990/0/en/krystal-biotech-announces-third-quarter-2026-financial-and-operating-results.html",
     "Re-read 2026-12-30 (UTC). Krystal Q3 release, KB407: \"interim study results now anticipated in the first half of 2027.\" Krystal's Dec 2026 KB111 deck (8-K, Dec 16) gives no new KB407 data timing."),
    ("readout_krys_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3392990/0/en/krystal-biotech-announces-third-quarter-2026-financial-and-operating-results.html",
     "Re-read 2026-12-30 (UTC). Krystal Q3 release, KB803: the company \"now expects the last patient visit in February 2027\", with top-line results shortly after. The Dec 16, 2026 deck lists \"2027 registrational study readouts\" for KB803 and KB801."),
    ("readout_krys_2027-12-31-kb801", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/02/3392990/0/en/krystal-biotech-announces-third-quarter-2026-financial-and-operating-results.html",
     "Re-read 2026-12-30 (UTC). Krystal Q3 release, KB801: \"report top-line results in 2027\". The Dec 16, 2026 deck lists \"2027 registrational study readouts\"."),
    ("readout_clym_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396239/0/en/climb-bio-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Climb Bio Q3 release: \"Anticipate initial NAVIGATE-2 data in the first half of 2027\". Climb Bio's Dec 21, 2026 8-K (board appointment) gives no new timing."),
    ("readout_clym_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396239/0/en/climb-bio-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Climb Bio Q3 release, PrisMN: \"additional data from all cohorts, including longer-term follow-up, expected in 2027\"."),
    ("readout_clym_2027-12-31-budoprutug", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396239/0/en/climb-bio-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Climb Bio Q3 release: \"Anticipate additional data from both ongoing studies in 2027\"."),
    ("readout_clym_2027-12-31-budoprutug-2", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3396239/0/en/climb-bio-reports-third-quarter-2026-financial-results-and-provides-business-updates.html",
     "Re-read 2026-12-30 (UTC). Climb Bio Q3 release: \"Anticipate initial SC data in 2027\"."),
    ("readout_lbrx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3397076/0/en/lb-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). LB Pharmaceuticals Q3 release, NOVA-2: \"topline data expected in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names LB-102."),
    ("readout_lbrx_2028-03-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3397076/0/en/lb-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). LB Pharmaceuticals Q3 release, ILLUMINATE-1: \"topline data expected in the first quarter of 2028\"."),
    ("readout_lbrx_2029-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/05/3397076/0/en/lb-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
     "Re-read 2026-12-30 (UTC). LB Pharmaceuticals Q3 release, adjunctive MDD: \"topline data expected in the first half of 2029\"."),
    ("readout_zntl_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398958/0/en/zentalis-pharmaceuticals-reports-third-quarter-2026-financial-results-and-business-updates.html",
     "Re-read 2026-12-30 (UTC). Zentalis Q3 release, DENALI Part 2: \"Zentalis expects to provide a topline readout in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names azenosertib."),
    ("readout_chrs_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/09/3398986/33333/en/coherus-oncology-reports-third-quarter-2026-financial-results-and-announces-strategic-prioritization-plan.html",
     "Re-read 2026-12-30 (UTC). Coherus Q3 release: casdozokitug/toripalimab/bevacizumab in 1L uHCC, \"the first data readout is expected in 1H 2027\". Coherus' Dec 2, 2026 8-K (Intas/Accord settlement) gives no new timing."),
    ("readout_imtx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399294/0/en/immatics-announces-third-quarter-2026-financial-results-and-business-update.html",
     "Re-read 2026-12-30 (UTC). Immatics Q3 release: \"The Company expects to disclose topline data from the final PFS analysis in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names anzu-cel."),
    ("readout_imtx_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/10/3399294/0/en/immatics-announces-third-quarter-2026-financial-results-and-business-update.html",
     "Re-read 2026-12-30 (UTC). Immatics Q3 release: \"in lung cancer with first data expected in 2027\". No SEC filing since names IMA402."),
    ("readout_eikn_2027-06-30-eik1005", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html",
     "Re-read 2026-12-30 (UTC). Eikon Q3 release: EIK1005 plus pembrolizumab, additional results \"in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names EIK1005."),
    ("readout_eikn_2027-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html",
     "Re-read 2026-12-30 (UTC). Eikon Q3 release: TeLuRide-008 interim analysis for dose selection \"is anticipated in the second half of 2027\"."),
    ("readout_eikn_2027-12-31-eik1003", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html",
     "Re-read 2026-12-30 (UTC). Eikon Q3 release: initial results from Cohort 1D \"in the second half of 2027\"."),
    ("readout_eikn_2027-12-31-eik1004", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html",
     "Re-read 2026-12-30 (UTC). Eikon Q3 release: EIK1004 with docetaxel, \"expects to report initial results from that combination arm in the second half of 2027\"."),
    ("readout_eikn_2027-12-31-eik1005", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html",
     "Re-read 2026-12-30 (UTC). Eikon Q3 release: EIK1005 plus pembrolizumab additional results \"in the first half of 2027\"; row window 2027."),
    ("readout_prok_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3402235/0/en/prokidney-reports-third-quarter-2026-financial-results-and-business-highlights.html",
     "Re-read 2026-12-30 (UTC) per the row's source: ProKidney Q3 release \"On track to deliver pivotal Phase 3 PROACT 1 surrogate endpoint (eGFR slope) topline results in Q2 2027\". ProKidney's Dec 9, 2026 offering release (8-K filed Dec 11) gives no new timing."),
    ("readout_prok_2029-12-31", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/11/12/3402235/0/en/prokidney-reports-third-quarter-2026-financial-results-and-business-highlights.html",
     "Re-read 2026-12-30 (UTC) per the row's source: ProKidney Q3 release \"the confirmatory endpoint (composite time-to-event) topline readout is expected in 2H 2029\". The Dec 9, 2026 offering release gives no new timing."),
    ("readout_hrow_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/07/3416185/0/en/harrow-announces-completion-of-enrollment-in-clinical-study-of-triesence-in-cataract-surgery.html",
     "Re-read 2026-12-30 (UTC). Harrow Dec 7, 2026: \"the Company remains on track to report topline data in the first half of 2027\"."),
    ("readout_bbtx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418120/0/en/bambusa-therapeutics-reports-third-quarter-2026-financial-results-and-business-updates.html",
     "Re-read 2026-12-30 (UTC). Bambusa Q3 release Dec 9, 2026: \"Report 12-week PoC bio-naive AD data in the first half of 2027\"."),
    ("readout_bbtx_2027-06-30-bbt001", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418120/0/en/bambusa-therapeutics-reports-third-quarter-2026-financial-results-and-business-updates.html",
     "Re-read 2026-12-30 (UTC). Bambusa Q3 release: \"Report 14-week PoC chronic spontaneous urticaria (\"CSU\") data in the first half of 2027\"."),
    ("readout_bbtx_2027-06-30-bbt002", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418120/0/en/bambusa-therapeutics-reports-third-quarter-2026-financial-results-and-business-updates.html",
     "Re-read 2026-12-30 (UTC). Bambusa Q3 release: \"Report 4-week PoC chronic obstructive pulmonary disease (\"COPD\") data in the first half of 2027\"."),
    ("readout_bbtx_2027-06-30-bbt002-2", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418120/0/en/bambusa-therapeutics-reports-third-quarter-2026-financial-results-and-business-updates.html",
     "Re-read 2026-12-30 (UTC). Bambusa Q3 release: \"Report 12-week PoC chronic rhinosinusitis with nasal polyps (\"CRSwNP\") data in the first half of 2027\"."),
    ("readout_algs_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/12/09/3418712/0/en/aligos-therapeutics-announces-strategic-prioritization-of-its-clinical-hbv-portfolio-including-pevifoscorvir-sodium-and-alg-1706",
     "Re-read 2026-12-30 (UTC). Aligos Dec 9, 2026, ALG-170675: \"Topline data are expected in Q2 2027 with the study funded and sponsored by Amoytop in China\"."),
    ("readout_ipha_2027-06-30", "CONFIRMED", "https://www.innate-pharma.com/media/all-press-releases/innate-pharma-reports-third-quarter-2026-business-and-financial-update",
     "Re-read 2026-12-30 (UTC). Innate Pharma Q3 update: \"AstraZeneca has updated the expected timing for the PACIFIC-9 Phase 3 trial high-level data readout to the first half of 2027\". Innate's Nov 26, 2026 6-K (2027 financial calendar) does not mention PACIFIC-9."),
    ("readout_vnda_2027-06-30", "CONFIRMED", "https://www.prnewswire.com/news-releases/vanda-pharmaceuticals-reports-third-quarter-2026-financial-results-302922677.html",
     "Re-read 2026-12-30 (UTC). Vanda Q3 release: the Phase III study of BYSANTI as add-on treatment for major depressive disorder \"is ongoing, with results expected in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names BYSANTI."),
    ("readout_whwk_2026-09-30", "CONFIRMED", "https://www.prnewswire.com/news-releases/whitehawk-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights-302932756.html",
     "Re-read 2026-12-30 (UTC). Whitehawk Q3 release: \"On track to report initial Phase 1 data from HWK-007 and HWK-016 in 1H'27.\" No SEC filing from Nov 18 to Dec 30 names HWK-007."),
    ("readout_whwk_2027-06-30", "CONFIRMED", "https://www.prnewswire.com/news-releases/whitehawk-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights-302932756.html",
     "Re-read 2026-12-30 (UTC). Whitehawk Q3 release: \"On track to report initial Phase 1 data from HWK-007 and HWK-016 in 1H'27.\""),
    ("readout_whwk_2027-12-31", "CONFIRMED", "https://www.prnewswire.com/news-releases/whitehawk-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights-302932756.html",
     "Re-read 2026-12-30 (UTC). Whitehawk Q3 release: \"Initial Phase 1 data from HWK-206 is expected by year-end 2027.\""),
    ("readout_prta_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001559053/000155905326000030/exhibit991q32026earningsre.htm",
     "Re-read 2026-12-30 (UTC). Prothena Q3 release (8-K EX-99.1), TargetTau-1 run by Bristol Myers Squibb: \"with data readout expected in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names moponetug."),
    ("readout_stok_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001623526/000119312526437775/stok-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Stoke Q3 release (8-K EX-99.1), STK-002 OSPREY: \"Initial safety and efficacy results are anticipated in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names STK-002."),
    ("readout_pbls_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001657677/000119312526456892/ck0001657677-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Pebble 8-K EX-99.1: \"Anticipate disclosing updated clinical data from additional patients with ACP in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names zolucatetide."),
    ("readout_pbls_2029-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001657677/000119312526456892/ck0001657677-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Pebble 8-K EX-99.1: \"plan to initiate the randomized, double-blind PEDESTAL Phase 3 registrational trial in the first half of 2027 with topline results anticipated in 2029\"."),
    ("readout_ikt_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001750149/000119312526455560/d95716dex991.htm",
     "Re-read 2026-12-30 (UTC). Inhibikase 8-K EX-99.1: \"An interim safety readout for Part A of the Phase 3 IMPROVE-PAH study (n=50) is planned for the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names IKT-001."),
    ("readout_atos_2027-06-30", "CONFIRMED", "https://www.prnewswire.com/news-releases/atossa-therapeutics-reports-third-quarter-2026-financial-results-and-provides-a-corporate-update-302933991.html",
     "Re-read 2026-12-30 (UTC) at the row's own source. Atossa Q3 release: the company \"anticipates topline data from the Phase 2 EVANGELINE study\" in the second quarter of 2027. Atossa's later SABCS release (the earlier check's source) does not mention EVANGELINE."),
    ("readout_jazz_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1232524/000123252426000056/a3q26earningsrelease.htm",
     "Re-read 2026-12-30 (UTC) at the row's own source. Jazz Q3 release (8-K EX-99.1): \"The company anticipates the OS interim analysis for the event-driven Phase 3 ACTION trial in 1H27\", based on the current pace of event accrual. No SEC filing from Nov 18 to Dec 30 names dordaviprone."),
    ("readout_tcrx_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001783328/000119312526456865/tcrx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). TScan 8-K EX-99.1: \"Share updated data, including >1 year of follow-up time, on Cohort C patients of the ALLOHA study\" in the first half of 2027."),
    ("readout_tcrx_2028-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/0001783328/000119312526456865/tcrx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). TScan 8-K EX-99.1: \"Report initial Phase 1 data on in vivo -engineered TCR-T in H1 2028.\""),
    ("readout_xncr_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1326732/000132673226000062/xncr-20261104xexx991.htm",
     "Re-read 2026-12-30 (UTC). Xencor Q3 release (8-K EX-99.1): \"Xencor plans to present additional results from the 400 mcg/kg IV cohort in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names XmAb819."),
    ("readout_xncr_2027-06-30-xmab412", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1326732/000132673226000062/xncr-20261104xexx991.htm",
     "Re-read 2026-12-30 (UTC). Xencor Q3 release: XmAb412, \"Xencor plans to present initial data from the study in the first half of 2027.\""),
    ("readout_xncr_2027-06-30-xmab819", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1326732/000132673226000062/xncr-20261104xexx991.htm",
     "Re-read 2026-12-30 (UTC). Xencor Q3 release: subcutaneous dose escalation in advanced ccRCC, \"Xencor plans to present results in the first half of 2027.\""),
    ("readout_xncr_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1326732/000132673226000062/xncr-20261104xexx991.htm",
     "Re-read 2026-12-30 (UTC). Xencor Q3 release: XmAb942, \"reaching the primary endpoint analysis of the 12-week induction period in the second half of 2027.\""),
    ("readout_zlab_2027-06-30-zl6201", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm",
     "Re-read 2026-12-30 (UTC). Zai Lab Q3 release (8-K EX-99.1): topline results from the ZL-6201 dose-escalation portion \"in the first half of 2027\". No SEC filing from Nov 18 to Dec 30 names ZL-6201."),
    ("readout_zlab_2027-12-31-elegrobart", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm",
     "Re-read 2026-12-30 (UTC). Zai Lab Q3 release: \"Provide topline results from the China Phase 3 registrational study in 2027.\""),
    ("readout_adag_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1818838/000110465926139404/tm2632418d1_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Adagene 6-K EX-99.1, Dec 21, 2026: \"Adagene remains on track to report data from its randomized Phase 2 muzastotug program in first half of 2027\". Same window as the row's earlier source."),
    ("readout_sctx_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1853921/000119312526458486/sctx-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Scribe 8-K EX-99.1, STX-1150: \"Clinical data expected in the first half of 2027.\" No SEC filing from Nov 18 to Dec 30 names STX-1150."),
    ("readout_blsm_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1839970/000119312526458447/d389211dex991.htm",
     "Re-read 2026-12-30 (UTC). BlossomHill 8-K EX-99.1 milestones, BH-30643: \"1H 2027: Updated Phase 1 data, including C797S durability\". BlossomHill's Dec 7, 2026 8-K (leadership changes) gives no new timing."),
    ("readout_blsm_2027-06-30-bh30236", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1839970/000119312526458447/d389211dex991.htm",
     "Re-read 2026-12-30 (UTC). BlossomHill 8-K EX-99.1, BH-30236: \"1H 2027: Updated Phase 1 data on safety and anti-leukemic effect\"."),
    ("readout_blsm_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1839970/000119312526458447/d389211dex991.htm",
     "Re-read 2026-12-30 (UTC). BlossomHill 8-K EX-99.1, BH-30643: \"2H 2027: Phase 1 data on TKI-naive durability and initial chemo combo cohort data\"."),
    ("readout_zura_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1855644/000110465926134106/tm2631158d1_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Zura Bio corporate overview, December 2026 (8-K EX-99.1, filed Dec 3): \"Topline data expected from SSc TibuSURE Phase 2 study in H1 2027\". Same window as the row's earlier source."),
    ("readout_rtsn_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/2002988/000110465926129354/rtsn-ex99d1.htm",
     "Re-read 2026-12-30 (UTC). Retension 8-K EX-99.1, RTN-001 Phase 2b: \"Topline data are expected in the first half of 2027.\""),
    ("readout_kard_2027-06-30", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/2123613/000119312526456885/ck0002123613-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Kardigan Q3 release (8-K EX-99.1), KINSHIP-DCM Phase 2b: \"topline data expected in 2Q 2027\". No SEC filing from Nov 18 to Dec 30 names danicamtiv."),
    ("readout_kard_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/2123613/000119312526456885/ck0002123613-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Kardigan Q3 release, KATALYST-AV: \"topline data expected in 2H 2027\"."),
    ("readout_kard_2027-12-31-tonlamarse", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/2123613/000119312526456885/ck0002123613-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Kardigan Q3 release, KARDINAL-ASH: \"Topline data are now expected in the second half of 2027.\""),
    ("readout_vxrt_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/72444/000143774926035275/ex_1039446.htm",
     "Re-read 2026-12-30 (UTC). Vaxart 8-K EX-99.1: \"The Company expects to release topline efficacy and safety data from the complete study\" (sentinel and main cohorts) \"by mid-year 2027.\" Inside the row's 2027 window."),
    ("readout_annx_2027-09-30", "CONFIRMED", "https://ir.annexonbio.com/news-releases/news-release-details/annexon-announces-vonaprument-phase-3-archer-ii-trial-geographic",
     "Re-read 2026-12-30 (UTC). Annexon: \"topline efficacy and safety data for the Month 24 primary analyses\" of ARCHER II in Q3 2027."),
    ("readout_howl_2028-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1785530/000119312526513492/d215333dex991.htm",
     "Re-read 2026-12-30 (UTC). Ambros Therapeutics release Dec 28, 2026 (8-K EX-99.1 filed Dec 29 by the former Werewolf Therapeutics), CRPS-RISE: \"The trial is currently enrolling, with topline data expected in 2028.\" The merger closed Dec 28, 2026; the company is now Ambros Therapeutics, Inc. (Nasdaq: AMBX from Dec 29, 2026); the row still files under HOWL."),
    ("readout_ipsc_2026-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1850119/000110465926138545/tm2632244d1_ex99-1.htm",
     "Re-read 2026-12-30 (UTC). Century Therapeutics 8-K EX-99.1, Dec 17, 2026 (IND submitted): \"Initial safety and early efficacy data from the first-in-human CNTY-813 study are anticipated in the second half of 2027.\" Inside the row's 2027 window (now narrowed by the company to the second half)."),
    ("readout_eras_2027-06-30-eras0015", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1761918/000119312526495901/eras-ex99_1.htm",
     "Re-read 2026-12-30 (UTC). Erasca corporate presentation, December 2026 (8-K EX-99.1, Dec 14), ERAS-0015 milestones: \"2027: Combination dose escalation and expansion data\". Same window as the row."),
    ("readout_calc_2027-12-31", "CONFIRMED", "https://www.sec.gov/Archives/edgar/data/1534133/000119312526486947/d186674d8k.htm",
     "Re-read 2026-12-30 (UTC). CalciMedica 8-K, Dec 3, 2026 (IND accepted for CMZ-103): \"The Company expects to dose the first patient in the trial in the first quarter of 2027 and have initial data in mid-2027.\" Inside the row's 2027 window."),
    ("readout_tlx_2027-06-30", "CONFIRMED", "https://www.globenewswire.com/news-release/2026/10/20/3385039/0/en/telix-reports-third-quarter-2026-financial-performance.html",
     "Re-read 2026-12-30 (UTC). Telix Q3 release, TLX597-Tx: \"A data readout is expected in the first half of 2027.\""),
]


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
        changes.append(f"_date_checks.json: {nd} check(s)")
    if missing:
        changes.append("rows not in the dataset (skipped): " + ", ".join(missing))

    raw = jtext("_earnings_manual.json")
    m = json.loads(raw)
    if m["status"].get("HOWL") != HOWL:
        m["status"]["HOWL"] = HOWL
    if jsave_like("_earnings_manual.json", raw, m):
        changes.append("_earnings_manual.json: status.HOWL ended")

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

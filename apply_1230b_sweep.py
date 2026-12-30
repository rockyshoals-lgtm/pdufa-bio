# -*- coding: utf-8 -*-
"""apply_1230b_sweep.py -- OMW Dec 30, 2026 accuracy sweep, second pass (idempotent).

Every source below was opened with WebFetch on 2026-12-30 (UTC; the small hours of Dec 30 Eastern) before anything
was written. RULE 1: dates are calendar days as the sources print them; the checks are stamped with the Eastern day,
as record_date_check.py does. Facts only; not investment advice.

Scope: the 163 open rows the morning pass (apply_1230a_sweep.py) did not reach, all company-guided readouts with
windows from mid-2027 on, whose last check was older than Dec 20, 2026 or missing (BioAge QUELL-CV additional results,
Remix REM-422 ARIA and SELLAS REGAL analyses had none). Method as in the morning: EDGAR full-text search (8-K and 6-K,
Nov 15 to Dec 30, 2026) on each row's drug names and codes, every newer filing naming a row's drug opened, and each
row's cited source (or the newest company document that states its timing) re-read.

1. _date_checks.json: 163 checks (162 CONFIRMED, 1 FIXED). The quote read is in each check's note. 13 checks now cite
   a company document newer than the row's own source that states the same timing (Abivax Q3 6-K of Dec 14, ALX
   Oncology Nov 23, Disc Dec 16 deck, Kymera Nov 23, Lisata/Marea Dec 7 deck, Mesoblast Nov 2026 investor day,
   Molecular Partners Dec 4, Prelude Dec 17 deck, Pyxis Dec 15, RenovoRx Nov 19, EyePoint Dec 16, Helus Nov 24,
   Palvella Dec 10 deck). The two Dec 11 HELD checks (Disc
   selcodebart RALLY-IBD, Molecular Partners MP0712) are now CONFIRMED against documents that state their 2027 timing.
   Wave's Nov 13, 2026 release (WVE-007) was read through its verbatim BioSpace press-release copy because the Wave IR
   page refuses automated reads; the check links the company's own page.

2. readout_kzia_2028-12-31 (Kazia paxalisib, HR+/HER2- breast cancer expansion): 2028 -> first half of 2028
   (key 2028-06-30). The row quoted Kazia's Sep 1, 2026 release ("Clinical updates are anticipated throughout 2027,
   with a full readout anticipated in 2028."). Kazia's newer 6-K, EX-99.1 of Nov 19, 2026 (20-F filing release),
   https://www.sec.gov/Archives/edgar/data/1075880/000119312526467777/d883129dex991.htm , says the offering's
   milestone-linked warrants are "tied to the Stage IV TNBC data readout (expected 2H 2027) and the HR+/HER2- data
   readout (expected 1H 2028)." The row now quotes that and keeps a date_history entry; one _corrections.json entry
   (date 2026-12-30). The TNBC row (2H 2027) already matches.

Leads checked, no change: Century CNTY-813 (readout_ipsc_2026-12-31) already shows the second half of 2027;
CalciMedica CMZ-103 (readout_calc_2027-12-31) already quotes "mid-2027" in its 2027 window, as the site stores
"mid-" guidance. Cogent and argenx rows were not touched. Other leads (no row written here): Relay's Dec 14, 2026
release says ReInspire (zovegalisib, vascular anomalies) "Topline data anticipated by the end of 2027"; Kazia's
Dec 2026 6-K names no new dates.

    python apply_1230b_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

DAY = "2026-12-30"
P = os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs")
KZIA_ID = "readout_kzia_2028-12-31"
KZIA_6K = "https://www.sec.gov/Archives/edgar/data/1075880/000119312526467777/d883129dex991.htm"
KZIA_SEP1 = ("https://www.prnewswire.com/news-releases/kazia-therapeutics-expands-paxalisib-clinical-trial-into-hrher2--"
             "breast-cancer-supported-by-preclinical-data-showing-strong-clinical-activity-and-safety-in-hr-breast-cancer-"
             "302865460.html")
KZIA_Q = ("tied to the Stage IV TNBC data readout (expected 2H 2027) and the HR+/HER2- data readout (expected 1H 2028).")
KZIA_SHORT = "the HR+/HER2- data readout (expected 1H 2028)"

NO = "No 8-K or 6-K filed Nov 15 to Dec 30, 2026 names {} (EDGAR full-text search)."
def R(doc, q, extra=""):
    s = "Re-read 2026-12-30 (UTC). " + doc + ": \"" + q + "\""
    if not extra:
        return s
    sep = " " if (q.rstrip().endswith((".", "?", "!")) or extra.startswith("(") or extra[0].islower()) else ". "
    return s + sep + extra

GNW = "https://www.globenewswire.com/news-release/"
C = []
def add(rid, url, note, verdict="CONFIRMED"):
    C.append((rid, verdict, url, note))

# ---- rows confirmed against a newer company filing
add("readout_abvx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1956827/000195682726000031/a6-kpressreleaseq32026fina.htm",
    R("Abivax 6-K, Q3 2026 release (Dec 14, 2026), listed under \"Mid-2027\"", "Topline results from the Phase 2b ENHANCE-CD induction trial evaluating obefazimod in CD", "Newer than the row's H1 2026 source; same timing."))
add("readout_alxo_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1810182/000119312526470977/alxo-ex99_1.htm",
    R("ALX Oncology 8-K EX-99.1 (Nov 23, 2026)", "topline data from the Phase 2 ASPEN-09-Breast study in the second half of 2027.", "The Dec 8, 2026 offering release does not mention ASPEN-09-Breast."))
add("readout_edsa_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1540159/000117184326008070/exh_991.htm",
    R("Edesa 8-K EX-99.1, fiscal 2026 results (Dec 15, 2026)", "Enrollment is currently underway in Canada and the company anticipates topline data in the fourth quarter of 2027."))
IMVT_DECK = "https://www.sec.gov/Archives/edgar/data/1764013/000176401326000138/exhibit991.htm"
ROIV_DEC9 = "https://www.sec.gov/Archives/edgar/data/1635088/000114036126047461/ef20087284_ex99-1.htm"
add("readout_imvt_2027-12-31", ROIV_DEC9,
    R("Roivant 8-K EX-99.1, 2026 Investor Day release (Dec 9, 2026)", "with topline data expected in mid- and late-2027, respectively", "(FORWARD II and FORWARD). Immunovant's 8-K EX-99.1 deck of the same day: \"expect topline data in mid 2027, starting with FORWARD II\"."))
add("readout_roiv_2027-12-31", ROIV_DEC9,
    R("Roivant 8-K EX-99.1, 2026 Investor Day release (Dec 9, 2026), CEO on 2027", "Phase 3 data in Graves' and MG", "Graves' FORWARD II and FORWARD: \"with topline data expected in mid- and late-2027, respectively\"."))
add("readout_iron_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1816736/000119312526498524/iron-ex99_1.htm",
    R("Disc Medicine 8-K EX-99.1, corporate presentation (Dec 16, 2026)", "Initial data from RALLY-IBD signal-seeking Phase 2 study in anemia of IBD expected in 2027", "Replaces the Dec 11 HELD check (the Dec 7 release read then did not mention selcodebart)."))
add("readout_kymr_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1815442/000119312526470926/d188151dex991.htm",
    R("Kymera 8-K EX-99.1, BROADEN2 results (Nov 23, 2026)", "BREADTH Phase 2b asthma trial ongoing, with topline data expected to be reported by late 2027"))
add("readout_lsta_2027-12-31", "https://www.sec.gov/Archives/edgar/data/320017/000114036126047090/ef20087204_ex99-1.htm",
    R("Lisata 8-K EX-99.1, Marea Therapeutics presentation (Dec 7, 2026)", "TROUGH-2 tests this profile in patients; topline Q4 2027", "Catalysts slide: \"TROUGH-2 topline data (Q4 2027)\". One milestone table in the text extraction reads H1 2028 next to a jumbled label; the three plain statements say Q4 2027, as the row does."))
add("readout_immp_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1506184/000119312526468885/d24364dex991.htm",
    R("Immutep 6-K EX-99.1 (Nov 19, 2026 release)", "Immutep anticipates reporting additional data from EFTISARC-NEO in CY2027.", "Immutep's Dec 10, 2026 6-K (TACTI-003 overall survival) does not mention EFTISARC-NEO."))
add("readout_maia_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1878313/000149315226052720/ex99-1.htm",
    R("MAIA 8-K EX-99.1 (Nov 17, 2026)", "is advancing toward regulatory milestones including 2027 interim survival analysis."))
add("readout_meso_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1345099/000134509926000101/exhibit992asxinvestorday.htm",
    R("Mesoblast 6-K EX-99.2, ASX investor day (Nov 2026), slide 10", "Trial readout H2 CY2027 followed by BLA filing", "Slide 19: \"Trial completion targeted for mid- CY2027\". Both inside the row's 2027. Mesoblast's Dec 10 and Dec 23, 2026 releases give no trial timing."))
add("readout_moln_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1745114/000117184326007903/exh_991.htm",
    R("Molecular Partners 6-K EX-99.1, NACLC 2026 data (Dec 4, 2026)", "DL 3 (150 MBq per dose) is open, and efficacy and additional safety data from the study are expected throughout 2027.", "Replaces the Dec 11 HELD check (the Dec 10 release gives no MP0712 timing)."))
add("readout_prld_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1678660/000119312526501323/d209967dex992.htm",
    R("Prelude 8-K EX-99.2, corporate presentation (Dec 2026, filed Dec 17)", "initial proof of concept data anticipated in 2nd half of 2027."))
add("readout_pyxs_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1782223/000119312526496732/pyxs-ex99_1.htm",
    R("Pyxis 8-K EX-99.1, preliminary MICVO plus KEYTRUDA data (Dec 15, 2026)", "Initial durability data and next steps in development are expected in the second half of 2027."))
add("readout_rnxt_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1574094/000149315226053335/ex99-1.htm",
    R("RenovoRx 8-K EX-99.1 (Nov 19, 2026), About RenovoRx", "anticipates the initial topline data in the second half of 2027."))
add("readout_rmtx_2027-12-31-aria", "https://www.sec.gov/Archives/edgar/data/1787297/000119312526510906/remix_424b3.htm",
    "First check, 2026-12-30 (UTC). Remix Therapeutics (formerly Passage Bio; Nasdaq RMTX) prospectus dated Dec 28, 2026: \"ORR and DoR data are expected approximately in mid-2027.\"")
add("readout_sls_2027-12-31-regal-analyses", "https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm",
    "First check, 2026-12-30 (UTC). SELLAS 8-K EX-99.1, shareholder letter (Dec 28, 2026): \"present these findings at a major medical meeting in mid-year 2027\".")
add("readout_bioa_2027-12-31-quell-cv-additional", "https://www.sec.gov/Archives/edgar/data/1709941/000119312526506168/bioa-ex99_1.htm",
    "First check, 2026-12-30 (UTC). BioAge 8-K EX-99.1 (Dec 22, 2026): \"BioAge plans to report additional QUELL-CV results in 2027, including additional inflammatory, cardiometabolic, and imaging biomarkers.\"")
add("readout_tovx_2027-09-30", GNW + "2026/12/10/3419029/0/en/theriva-biologics-inc-provides-operational-update.html",
    R("Theriva operational update (Dec 10, 2026)", "initial pharmacodynamic data are anticipated by Q3 2027", "Enrollment \"expected to be complete in Q1 2027\"."))
add("readout_eypt_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1314102/000119312526498454/eypt-ex99_1.htm",
    R("EyePoint 8-K EX-99.1 (Dec 16, 2026)", "Pivotal data from the Phase 3 DME program is anticipated to be reported early in the fourth quarter of 2027.", "The Dec 14, 2026 DSMC release says the same."))
add("readout_nbix_2027-12-31", "https://www.prnewswire.com/news-releases/neurocrine-biosciences-highlights-proven-rd-execution-and-multiple-new-growth-opportunities-at-2026-rd-day-302968031.html",
    R("Neurocrine R&D Day release (Dec 15, 2026)", "Topline data from three Phase 3 studies expected in the second half of 2027.", NO.format("osavampator")))
NBIX = "https://www.prnewswire.com/news-releases/neurocrine-biosciences-highlights-proven-rd-execution-and-multiple-new-growth-opportunities-at-2026-rd-day-302968031.html"
for rid, q in (("readout_nbix_2027-12-31-direclidin", "Topline data from the first Phase 3 study expected in the second half of 2027."),
               ("readout_nbix_2027-12-31-nbi890", "Topline Phase 2 data expected in mid-2027."),
               ("readout_nbix_2027-12-31-nbib223", "NBIB-'223 recently entered first-in-human development with initial human data anticipated in 2027."),
               ("readout_nbix_2027-12-31-nbip1435", "Topline proof-of-concept data expected in the second half of 2027")):
    add(rid, NBIX, R("Neurocrine R&D Day release (Dec 15, 2026)", q))

# ---- rows re-read at their own source; newer filings checked
ACAD = "https://www.businesswire.com/news/home/20261104772757/en/Acadia-Pharmaceuticals-Reports-Third-Quarter-2026-Financial-Results/"
add("readout_acad_2027-12-31", ACAD, R("Acadia Q3 release (Nov 4, 2026)", "Two Phase 2 readouts anticipated in 2027: ACP-211 in major depressive disorder (MDD) in the second half", NO.format("ACP-211")))
add("readout_acad_2027-12-31-remlifanse", ACAD, R("Acadia Q3 release (Nov 4, 2026)", "for the first time, guidance for remlifanserin in Lewy body dementia Psychosis (LBDP) in the fourth quarter", NO.format("remlifanserin")))
add("readout_agen_2027-12-31", "https://www.businesswire.com/news/home/20261105453521/en/Agenus-Reports-Third-Quarter-2026-Results-Highlighted-by-First-Marketing-Authorizations-for-BOTBAL-and-Global-Investigator-Support-for-Phase-3-ROBBIN-Study/",
    R("Agenus Q3 release (Nov 5, 2026)", "with an interim pathologic response assessment of the first 100 patients enrolled anticipated in Q4 of 2027.", NO.format("botensilimab")))
ALT = "https://www.sec.gov/Archives/edgar/data/1326190/000132619026000067/alt-ex99d1.htm"
add("readout_alt_2027-12-31", ALT, R("Altimmune 8-K EX-99.1, Q3 release (Nov 12, 2026)", "Enrollment is complete in the RESTORE Phase 2 trial in ALD, with topline data expected in the second half of 2027", "Altimmune's Dec 7, 2026 8-K (board appointment) gives no trial timing."))
add("readout_alt_2029-12-31", ALT, R("Altimmune 8-K EX-99.1, Q3 release (Nov 12, 2026)", "The PERFORMA 52-week topline data readout is anticipated in 2029", "Altimmune's Dec 7, 2026 8-K gives no trial timing."))
ANAB = GNW + "2026/11/12/3402246/0/en/anaptys-reports-fiscal-first-quarter-2027-financial-results-and-provides-business-update.html"
add("readout_anab_2028-12-31", ANAB, R("Anaptys release (Nov 12, 2026), AZUR-2", "Data expected in 2028"))
add("readout_anab_2028-12-31-jemperli", ANAB, R("Anaptys release (Nov 12, 2026), JADE", "Data expected in 2028"))
add("readout_antx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1880438/000119312526452660/antx-ex99_1.htm",
    R("AN2 8-K EX-99.1 (Nov 9, 2026), M. abscessus investigator-initiated Phase 2", "The Company anticipates reporting topline results in late 2027, subject to enrollment progress.", NO.format("epetraborole")))
add("readout_ardx_2027-12-31", GNW + "2026/11/03/3394744/0/en/ardelyx-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
    R("Ardelyx Q3 release (Nov 3, 2026)", "The Company is on track to announce topline data in the second half of 2027.", "Ardelyx's Dec 3, 2026 reorganization release (8-K) gives no ACCEL timing."))
add("readout_asnd_2027-09-30", GNW + "2026/11/12/3401477/0/en/ascendis-pharma-reports-third-quarter-2026-financial-results.html",
    R("Ascendis Q3 release (Nov 12, 2026)", "topline pivotal data expected Q3 2027", "Ascendis's Dec 11, 2026 6-K (YUVIWEL EU launch in Q1 2027) gives no reACHin timing."))
add("readout_atto_2027-12-31", "https://www.sec.gov/Archives/edgar/data/2058707/000119312526453592/atto-ex99_1.htm",
    R("Attovia 8-K EX-99.1 (Nov 9, 2026), Phase 1b in cholestatic pruritus (PBC or PSC, China)", "topline results expected in the second half of 2027", NO.format("ATTO-1310")))
AUTL = GNW + "2026/11/10/3399322/0/en/autolus-therapeutics-reports-third-quarter-2026-financial-results-and-business-updates.html"
AUTL_X = "Autolus's Dec 21, 2026 8-K (2026 revenue) gives no trial timing."
add("readout_autl_2027-10-31", AUTL, R("Autolus Q3 release (Nov 10, 2026)", "Autolus plans to move the first data presentation to the ECTRIMS Global meeting in October 2027.", AUTL_X))
add("readout_autl_2027-12-31", AUTL, R("Autolus Q3 release (Nov 10, 2026), CATULUS", "data are expected to be reported at the end of 2027.", AUTL_X))
add("readout_autl_2028-12-31", AUTL, R("Autolus Q3 release (Nov 10, 2026), LUMINA", "the Company expects to report data in 2028.", AUTL_X))
BBIO = GNW + "2026/10/29/3391801/0/en/bridgebio-reports-third-quarter-2026-financial-results-and-corporate-updates.html"
BBIO_X = "BridgeBio's Nov 23, 2026 8-K concerns another application."
add("readout_bbio_2028-12-31", BBIO, R("BridgeBio Q3 release (Oct 29, 2026)", "The MAA will be based on the final analysis of the Phase 3 FORTIFY study at Month 36, with topline results expected late 2027/early 2028.", BBIO_X))
add("readout_bbio_2028-12-31-encaleret", BBIO, R("BridgeBio Q3 release (Oct 29, 2026), RECLAIM-HP", "Topline results from the study are anticipated in early 2028.", BBIO_X))
add("readout_bcrx_2027-09-30", GNW + "2026/11/04/3395167/29446/en/biocryst-reports-third-quarter-2026-financial-results.html",
    R("BioCryst Q3 release (Nov 4, 2026)", "The program remains on track to report top-line results at six- and twelve-month endpoints in Q3 2027.", NO.format("navenibart")))
add("readout_bdtx_2028-06-30", "https://www.sec.gov/Archives/edgar/data/0001701541/000170154126000030/bdtx-exhibit991_q32026.htm",
    R("Black Diamond 8-K EX-99.1, Q3 release (Nov 10, 2026)", "Interim PFS data are expected in the first half of 2028 (NCT07326566).", NO.format("silevertinib")))
BMRN = "https://www.prnewswire.com/news-releases/biomarin-reports-third-quarter-2026-financial-and-operating-results-302926682.html"
add("readout_bmrn_2027-12-31", BMRN, R("BioMarin Q3 release (Nov 2, 2026)", "The Phase 1/2a study in healthy volunteers and adults with HPP is ongoing, with data expected in 2027.", NO.format("BMN 440")))
add("readout_bmrn_2027-12-31-bmn", BMRN, R("BioMarin Q3 release (Nov 2, 2026), BMN 333", "Dose-response data from this study is expected in 2027.", NO.format("BMN 333")))
add("readout_bmrn_2028-12-31", BMRN, R("BioMarin Q3 release (Nov 2, 2026)", "The Phase 3 ACTION 3 trial is fully enrolled, with pivotal data expected in 2028.", NO.format("BMN 820")))
add("readout_bntx_2026-12-31", "https://www.biontech.com/us/en/home/mediaroom/news/statements/2026/12/PRESERVE-003-Phase-3-Clinical-Trial-of-Gotistobart-Advances-to-Second-Pre-Specified-Interim-Analysis.html",
    R("BioNTech statement (Dec 3, 2026)", "The second pre-specified interim analysis of the OS primary endpoint is on track for 2027.", NO.format("gotistobart")))
add("readout_brve_2027-12-31", "https://www.sec.gov/Archives/edgar/data/2131524/000162828026072702/brve-q3268xkex991xearnings.htm",
    R("Braveheart 8-K EX-99.1, Q3 release (Nov 10, 2026)", "Results from an interim analysis of LVOT gradient at Week 12 are expected in the second half of 2027.", NO.format("BHB-1893")))
add("readout_cgen_2027-12-31", "https://www.prnewswire.com/il/news-releases/compugen-reports-third-quarter-2026-results-302933203.html",
    R("Compugen Q3 release (Nov 9, 2026), ARTEMIDE-Biliary01 high-level results", "are now anticipated in the second half of 2027", NO.format("rilvegostomig")))
CLLS = GNW + "2026/11/13/3402347/0/en/cellectis-reports-third-quarter-2026-financial-results-and-provides-a-business-update.html"
add("readout_clls_2027-12-31", CLLS, R("Cellectis Q3 release (Nov 12, 2026 ET), .HEAL-101", "with preliminary clinical data expected in the second half of 2027.", NO.format(".HEAL-101")))
add("readout_clls_2028-06-30", CLLS, R("Cellectis Q3 release (Nov 12, 2026 ET), .HEAL-201", "Cellectis plans to initiate a Phase 1 IIT in China, with preliminary clinical data expected in the first half of 2028."))
add("readout_cntx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1842952/000162828026072768/contexttherapeuticsq326ear.htm",
    R("Context 8-K EX-99.1, Q3 release (Nov 10, 2026)", "2H 2027: Phase 1a initial data", NO.format("CT-202")))
CORT = "https://www.businesswire.com/news/home/20261103499437/en/Corcept-Therapeutics-Announces-Third-Quarter-Financial-Results-and-Provides-Corporate-Update/"
CORT_X = "\"Next year\" is 2027 (release of Nov 3, 2026). Corcept's Dec 9, 2026 8-K (CFO appointment) gives no trial timing."
for rid, trial in (("readout_cort_2027-12-31", "BELLA Part B"), ("readout_cort_2027-12-31-nenocorila", "SYNERGY"),
                   ("readout_cort_2027-12-31-relacorila", "BELLA Part C"), ("readout_cort_2027-12-31-relacorila-2", "TRIDENT"),
                   ("readout_cort_2027-12-31-relacorila-3", "relacorilant plus enzalutamide Phase 2")):
    add(rid, CORT, R("Corcept Q3 release (Nov 3, 2026), " + trial, "Results expected by the end of next year", CORT_X))
add("readout_cytk_2027-12-31", GNW + "2026/11/04/3395757/35409/en/cytokinetics-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
    R("Cytokinetics Q3 release (Nov 4, 2026)", "We expect to present topline data in early 2027.", "Cytokinetics's Dec 8, 2026 8-K (license agreement) does not mention CEDAR-HCM."))
add("readout_dftx_2027-12-31", "https://www.businesswire.com/news/home/20261106929797/en/Definium-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Recent-Highlights/",
    R("Definium Q3 release (Nov 6, 2026)", "Topline data is expected in 2027.", NO.format("DT120")))
add("readout_edit_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1650664/000165066426000100/editasmedicinepressrelease.htm",
    R("Editas 8-K EX-99.1, Q3 release (Nov 9, 2026)", "topline safety and efficacy results from Part 1 available in the second half of 2027.", NO.format("EDIT-401")))
EVMN = "https://www.businesswire.com/news/home/20261112392424/en/Evommune-Reports-Third-Quarter-2026-Financial-Results-and-Provides-Business-Highlights/"
add("readout_evmn_2027-12-31", EVMN, R("Evommune Q3 release (Nov 12, 2026), EVO756", "with top-line data expected in the second half of 2027", NO.format("EVO756")))
add("readout_evmn_2027-12-31-evo570", EVMN, R("Evommune Q3 release (Nov 12, 2026), EVO570", "with healthy volunteer and biomarker data expected mid-2027.", NO.format("EVO570")))
add("readout_evmn_2027-12-31-evo646", EVMN, R("Evommune Q3 release (Nov 12, 2026), EVO646", "with healthy volunteer and biomarker data expected in the second half of 2027.", NO.format("EVO646")))
add("readout_evmn_2028-12-31", EVMN, R("Evommune Q3 release (Nov 12, 2026), EVO301", "Data Expected in 2028", NO.format("EVO301")))
add("readout_fth_2027-12-31", "https://www.businesswire.com/news/home/20261103631868/en/Faeth-Therapeutics-Reports-Third-Quarter-2026-Financial-Results-and-Operational-Updates/",
    R("Faeth Q3 release (Nov 3, 2026)", "interim data is anticipated in 2027", NO.format("serabelisib")))
add("readout_glue_2027-12-31-mrt2359", GNW + "2026/11/05/3396213/0/en/monte-rosa-therapeutics-announces-third-quarter-2026-financial-results-and-business-updates.html",
    R("Monte Rosa Q3 release (Nov 5, 2026)", "Phase 2 data update expected in 2027", NO.format("MRT-2359")))
add("readout_help_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1833141/000095010326018035/dp257414_ex9901.htm",
    R("Helus 6-K EX-99.1 (Nov 24, 2026 release)", "The Company expects to report topline results from the EMBRACE study in 4Q 2027.", "Helus's later 6-Ks (Dec 1 and Dec 2 offering releases, Dec 21 CFO appointment) do not mention EMBRACE."))
IMRX = GNW + "2026/10/29/3391832/0/en/immuneering-reports-third-quarter-2026-financial-results-and-provides-business-updates.html"
add("readout_imrx_2027-12-31", IMRX, R("Immuneering Q3 release (Oct 29, 2026), milestone list", "Late-2027: Preliminary data readout expected from Phase 2 trial of atebimetinib + anti-PD-1 (cemiplimab) in lung cancer.", NO.format("atebimetinib")))
add("readout_imrx_2028-12-31", IMRX, R("Immuneering Q3 release (Oct 29, 2026), milestone list", "Mid-2028: Topline data readout from the MAPKeeper 301 trial.", NO.format("atebimetinib")))
add("readout_imvt_2028-12-31", GNW + "2026/11/09/3398263/0/en/immunovant-provides-corporate-updates-and-reports-financial-results-for-the-quarter-ended-september-30-2026.html",
    R("Immunovant quarterly release (Nov 9, 2026)", "In calendar year 2028, topline data are expected for the potentially registrational trial of IMVT-1402", "(CIDP). Roivant's Dec 9, 2026 release: \"All other clinical development timelines remain on track\"."))
ROIVQ = GNW + "2026/11/09/3398229/34323/en/roivant-reports-financial-results-for-the-second-quarter-ended-september-30-2026-and-provides-business-update.html"
add("readout_roiv_2028-12-31", ROIVQ, R("Roivant quarterly release (Nov 9, 2026)", "In calendar year 2028, topline data are expected for the potentially registrational trial of IMVT-1402 in CIDP.", "Roivant's Dec 9, 2026 release: \"All other clinical development timelines remain on track\"."))
add("readout_roiv_2028-12-31-brepocitin", ROIVQ, R("Roivant quarterly release (Nov 9, 2026)", "expects topline data from the Phase 3 study in CS in calendar year 2028", "Roivant's Dec 9, 2026 release says the CS and LPP studies are \"on track to meet or improve upon previously disclosed timelines\"."))
INBX = "https://www.prnewswire.com/news-releases/inhibrx-reports-third-quarter-2026-financial-results-302939250.html"
INBX_X = "Inhibrx's Nov 17, 2026 8-K (ozekibart) gives no ordastobart timing."
add("readout_inbx_2027-12-31", INBX, R("Inhibrx Q3 release (Nov 13, 2026)", "Following the Phase 2 expansion, the initial read out of which is expected around mid-2027", INBX_X))
add("readout_inbx_2027-12-31-ordastobar", INBX, R("Inhibrx Q3 release (Nov 13, 2026), perioperative NSCLC Phase 1/2", "in mid-2027.", INBX_X))
add("readout_ions_2027-12-31", "https://www.businesswire.com/news/home/20261109740265/en/Ionis-reports-third-quarter-2026-financial-results-and-highlights-progress-on-key-programs/",
    R("Ionis Q3 release (Nov 9, 2026)", "Completed enrollment in the Phase 3 REVEAL study, with data expected in the second half of 2027", NO.format("obudanersen")))
IRLA = GNW + "2026/11/13/3402546/0/en/irulya-therapeutics-provides-corporate-update-and-reports-third-quarter-2026-financial-results.html"
add("readout_irla_2028-03-31", IRLA, R("IRulya Q3 release (Nov 13, 2026)", "The Phase 2b trial of LAM-001 in PH-ILD is ongoing, with data anticipated in the first quarter of 2028.", NO.format("LAM-001")))
add("readout_irla_2028-12-31", IRLA, R("IRulya Q3 release (Nov 13, 2026), SAPH", "with data anticipated in the fourth quarter of 2028.", NO.format("LAM-001")))
add("readout_jbio_2027-12-31", GNW + "2026/11/13/3402493/0/en/jade-biosciences-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
    R("Jade Q3 release (Nov 13, 2026)", "interim biomarker-rich data expected in 2027 to inform indication prioritization.", NO.format("JADE201")))
KLRA = GNW + "2026/11/04/3395791/0/en/kailera-reports-third-quarter-2026-financial-results-and-provides-business-updates.html"
add("readout_klra_2027-12-31", KLRA, R("Kailera Q3 release (Nov 4, 2026)", "U.S. Phase 2b high-dose obesity data anticipated in mid-2027", NO.format("ribupatide")))
add("readout_klra_2027-12-31-kai4729", KLRA, R("Kailera Q3 release (Nov 4, 2026), KAI-4729", "with data anticipated in 2027.", NO.format("KAI-4729")))
add("readout_klra_2027-12-31-safiglipro", KLRA, R("Kailera Q3 release (Nov 4, 2026)", "Global Phase 2 obesity data anticipated in mid-2027", NO.format("safiglipron")))
add("readout_klra_2028-12-31", KLRA, R("Kailera Q3 release (Nov 4, 2026), KaiNETIC", "Data are anticipated in mid-2028.", NO.format("ribupatide")))
add("readout_kura_2028-12-31", GNW + "2026/11/10/3400190/35186/en/kura-oncology-reports-third-quarter-2026-financial-results-and-corporate-update.html",
    R("Kura Q3 release (Nov 10, 2026)", "Initial topline results from the frontline KOMET-017 registrational program are anticipated in 2028", NO.format("ziftomenib")))
add("readout_lpcn_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1535955/000149315226050842/ex99-1.htm",
    R("Lipocine 8-K EX-99.1 (Nov 10, 2026)", "Topline results from the BLOOM study are expected in 2H 2027.", NO.format("LPCN 1154")))
LTGO = "https://www.sec.gov/Archives/edgar/data/2056611/000119312526448537/ltgo-ex99_1.htm"
add("readout_ltgo_2027-12-31", LTGO, R("Latigo 8-K EX-99.1 (Nov 5, 2026), onzotrigine Phase 3", "with topline results expected in the second half of 2027", NO.format("onzotrigine")))
add("readout_ltgo_2027-12-31-ltg321", LTGO, R("Latigo 8-K EX-99.1 (Nov 5, 2026)", "Expect to report topline results from the Phase 2 clinical trial in the second half of 2027.", NO.format("LTG-321")))
add("readout_lyel_2027-12-31", GNW + "2026/11/04/3395800/0/en/lyell-immunopharma-reports-business-highlights-and-financial-results-for-the-third-quarter-2026.html",
    R("Lyell Q3 release (Nov 4, 2026)", "PiNACLE pivotal data disclosure is on track for mid-2027, with BLA submission expected to follow in the second half of 2027.", "Lyell's 8-Ks of Dec 1 and Dec 15, 2026 give no new timing."))
MAZE = GNW + "2026/11/09/3398948/0/en/maze-therapeutics-reports-third-quarter-2026-financial-results-and-recent-highlights.html"
add("readout_maze_2027-12-31", MAZE, R("Maze Q3 release (Nov 9, 2026)", "In early 2027, Maze expects to announce the final data from HORIZON", NO.format("MZE829")))
add("readout_maze_2027-12-31-mze782", MAZE, R("Maze Q3 release (Nov 9, 2026), CIPheR", "Topline data from the trial is expected in 2027.", NO.format("MZE782")))
add("readout_mgtx_2027-12-31", GNW + "2026/11/12/3401528/0/en/meiragtx-reports-third-quarter-2026-financial-and-operational-results.html",
    R("MeiraGTx Q3 release (Nov 12, 2026)", "remains on track for a 12-month pivotal data readout in mid-2027", NO.format("AAV2-hAQP1")))
add("readout_mist_2028-12-31", GNW + "2026/11/13/3402500/0/en/milestone-pharmaceuticals-reports-third-quarter-2026-financial-results-and-announces-cost-efficiency-measures-designed-to-extend-cash-runway-through-afib-rvr-phase-3-data.html",
    R("Milestone Q3 release (Nov 13, 2026), ReVeRA-301", "topline data expected in the second half of 2028", NO.format("etripamil")))
MPLT = GNW + "2026/11/16/3403378/0/en/maplight-therapeutics-reports-third-quarter-2026-financial-results-and-provides-business-update.html"
add("readout_mplt_2027-12-31", MPLT, R("MapLight Q3 release (Nov 16, 2026)", "Topline results from VISTA are expected in the second half of 2027.", "No later 8-K names ML-007C-MA."))
add("readout_mplt_2028-12-31", MPLT, R("MapLight Q3 release (Nov 16, 2026), ZEPHYR-2", "with topline results expected in 2028.", "No later 8-K names ML-007C-MA."))
NERV = "https://www.sec.gov/Archives/edgar/data/1598646/000119312526450877/d192598dex991.htm"
add("readout_nerv_2027-12-31", NERV, R("Minerva 8-K EX-99.1 (Nov 6, 2026)", "The topline data from Phase A is expected in 2H 2027.", "Minerva's Nov 16, 2026 8-K (study update transcript) says the same: Phase A results \"during the course of second half of next year\"."))
add("readout_nerv_2028-12-31", NERV, R("Minerva 8-K EX-99.1 (Nov 6, 2026)", "The topline data from Phase B is expected in 2H 2028.", "Minerva's Nov 16, 2026 8-K (study update transcript) gives no other Phase B timing."))
add("readout_ngne_2027-12-31", "https://www.businesswire.com/news/home/20261109901272/en/Neurogene-Reports-Third-Quarter-2026-Financial-Results-and-Highlights-Recent-Updates/",
    R("Neurogene Q3 release (Nov 9, 2026)", "Anticipate reporting topline data from the Embolden\u2122 registrational trial in the second half of 2027", NO.format("NGN-401")))
add("readout_nktr_2028-12-31", "https://www.prnewswire.com/news-releases/nektar-therapeutics-announces-third-quarter-2026-financial-results-302938396.html",
    R("Nektar Q3 release (Nov 12, 2026)", "Initial topline data from the ZENITH AD program are expected in mid-2028, with a BLA submission targeted for 2029.", NO.format("rezpegaldesleukin")))
add("readout_nvs_2027-12-31-gia632", "https://www.novartis.com/sites/novartis_com/files/q3-2026-investor-presentation.pdf",
    R("Novartis Q3 2026 investor presentation, p. 55, NCT07220577 (CGIA632A12201)", "Readout Milestone(s) 2027", "Novartis's Nov 19, 2026 6-K does not mention GIA632."))
add("readout_nvs_2027-12-31-iptacopan", "https://www.novartis.com/sites/novartis_com/files/meet-novartis-management-2026-presentation.pdf",
    R("Meet Novartis Management 2026 presentation, slide 26", "Fabhalta (CFB inhibitor; gMG) Readout 2027", "Novartis's Nov 19, 2026 6-K gives no Fabhalta gMG timing."))
add("readout_ocul_2027-03-31", GNW + "2026/11/09/3398240/0/en/ocular-therapeutix-reports-third-quarter-2026-financial-results-and-business-highlights.html",
    R("Ocular Therapeutix Q3 release (Nov 9, 2026)", "SOL-R primary endpoint timing updated to Week 40 with topline results on track for 1Q 2028 after key secondary endpoints are evaluated", NO.format("AXPAXLI")))
ODTX = GNW + "2026/11/04/3395169/0/en/odyssey-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html"
add("readout_odtx_2027-12-31", ODTX, R("Odyssey Q3 release (Nov 4, 2026), OD-001 Phase 2b monotherapy topline induction results", "are expected in the second half of 2027.", NO.format("OD-001")))
add("readout_odtx_2027-12-31-od002", ODTX, R("Odyssey Q3 release (Nov 4, 2026)", "The Company expects to report healthy participant data in the second half of 2027.", NO.format("OD-002")))
add("readout_oric_2027-12-31", GNW + "2026/11/16/3404112/0/en/oric-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-operational-and-rinzimetostat-program-updates.html",
    R("ORIC Q3 release (Nov 16, 2026)", "Mid-2027: 1L EGFR exon 20 monotherapy data and combination data with SC amivantamab", "No later 8-K names enozertinib."))
PALI = "https://www.sec.gov/Archives/edgar/data/1357459/000135745926000025/pali-ex99_1.htm"
add("readout_pali_2027-12-31", PALI, R("Palisade 8-K EX-99.1 (Nov 10, 2026)", "Topline results from the 12-week induction period are expected in Q4 2027.", NO.format("PALI-2108")))
add("readout_pali_2028-03-31", PALI, R("Palisade 8-K EX-99.1 (Nov 10, 2026)", "Initiation of enrollment is targeted for Q1 2027, with the primary efficacy readout expected in Q1 2028.", NO.format("PALI-2108")))
add("readout_pbyi_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1401667/000143774926035279/ex_1011140.htm",
    R("Puma 8-K EX-99.1, Q3 release (Nov 5, 2026)", "presentation of updated data from ALISCA\u00ae-Lung1, a Phase II clinical trial of alisertib monotherapy for the treatment of patients with extensive stage small cell lung cancer (2027)", "Puma's Dec 10, 2026 SABCS release gives no ALISCA-Lung1 timing."))
add("readout_pcvx_2027-12-31-vaxa1", GNW + "2026/11/04/3395828/0/en/vaxcyte-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
    R("Vaxcyte Q3 release (Nov 4, 2026)", "Announce topline data from the Phase 1 study in adults in the second half of 2027.", "Vaxcyte's Dec 1, 2026 8-K (VAX-31 infant data) gives no VAX-A1 timing."))
PFE = "https://s206.q4cdn.com/795948973/files/content_files/PFE-USQ_Transcript_2026-11-03.pdf"
add("readout_pfe_2027-12-31", PFE, R("Pfizer Q3 2026 call transcript (Nov 3, 2026), Chris Boshoff", "Just to correct, MEVPRO-2 is actually Q4 2027, the update in clinicaltrials.gov.", NO.format("mevrometostat")))
add("readout_pfe_2027-12-31-amylin", PFE, R("Pfizer Q3 2026 call transcript (Nov 3, 2026), Chris Boshoff, SOLIS-1", "in the second half of 2027", "(efficacy readout)."))
add("readout_phat_2028-03-31", GNW + "2026/10/29/3391109/0/en/phathom-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-business-update.html",
    R("Phathom Q3 release (Oct 29, 2026)", "Topline results are expected in the first quarter 2028.", "Phathom's Nov 30, 2026 8-K (EoE study) does not mention pHalcon-NERD-302."))
add("readout_plrx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1746473/000174647326000127/plrx-20261112xexx991.htm",
    R("Pliant 8-K EX-99.1 (Nov 12, 2026)", "Interim data is expected in 2027.", NO.format("PLN-101095")))
add("readout_plx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1006281/000110465926124761/plx-ex99d1.htm",
    R("Protalix 8-K EX-99.1 (Nov 10, 2026)", "We look forward to top-line results from the RELEASE study in the second half of 2027.", NO.format("PRX-115")))
add("readout_prax_2027-12-31", GNW + "2026/11/09/3398230/0/en/praxis-precision-medicines-provides-corporate-update-and-reports-third-quarter-2026-financial-results.html",
    R("Praxis Q3 release (Nov 9, 2026), EMBRAVE3", "Topline results are anticipated in 2027.", NO.format("elsunersen")))
add("readout_prax_2027-12-31-prax215", GNW + "2026/11/12/3402276/0/en/praxis-precision-medicines-details-launch-readiness-for-relutrigine-and-ulixacaltamide-and-outlines-expanded-pipeline-in-preparation-to-be-the-preeminent-cns-company.html",
    R("Praxis release (Nov 12, 2026)", "with a readout expected in 2027.", NO.format("PRAX-215")))
PRME = GNW + "2026/11/12/3402154/0/en/prime-medicine-reports-third-quarter-2026-financial-results-and-provides-business-updates.html"
add("readout_prme_2027-12-31", PRME, R("Prime Medicine Q3 release (Nov 12, 2026), PM577a", "Initial clinical data are expected in 2027.", NO.format("PM577")))
add("readout_prme_2027-12-31-pm647", PRME, R("Prime Medicine Q3 release (Nov 12, 2026), PM647", "Initial clinical data are expected in 2027.", NO.format("PM647")))
PTIX = "https://www.sec.gov/Archives/edgar/data/1022899/000149315226052871/ex99-1.htm"
for rid in ("readout_ptix_2027-12-31", "readout_ptix_2028-06-30"):
    add(rid, PTIX, R("Protagenic 8-K EX-99.1 (Nov 11, 2026)", "The Company expects topline safety data in the second half of 2027 and exploratory efficacy data in the first half of 2028."))
add("readout_pvla_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1583648/000119312526492652/pvla-ex99_1.htm",
    R("Palvella 8-K EX-99.1 presentation (Dec 10, 2026), QTORIN rapamycin in clinically significant angiokeratomas", "Phase 2 data expected 2H 2027", "Q3 release (Nov 5, 2026): \"Topline results from LOTU are expected in the second half of 2027.\" The Dec 15, 2026 8-K (VIRTA) does not mention LOTU."))
add("readout_qttb_2027-12-31", "https://www.prnewswire.com/news-releases/q32-bio-reports-third-quarter-2026-financial-results-and-provides-corporate-update-302928475.html",
    R("Q32 Bio Q3 release (Nov 4, 2026)", "Q32 Bio anticipates data from the Part B OLE in the second half of 2027.", NO.format("bempikibart")))
RAPP = GNW + "2026/11/04/3395175/0/en/rapport-therapeutics-reports-third-quarter-2026-financials-and-provides-business-update.html"
RAPP_X = "Rapport's Dec 1, 2026 8-K (RAP-219 open-label data) gives no timing for either."
add("readout_rapp_2027-09-30", RAPP, R("Rapport Q3 release (Nov 4, 2026), RAP-219 LAI", "Phase 1 pharmacokinetic data expected in third quarter of 2027.", RAPP_X))
add("readout_rapp_2027-12-31", RAPP, R("Rapport Q3 release (Nov 4, 2026), RAP-641", "Phase 1 preliminary results expected in the second half of 2027.", RAPP_X))
add("readout_rckt_2028-12-31", "https://www.sec.gov/Archives/edgar/data/0001281895/000114036126043434/ef20085455_ex99-1.htm",
    R("Rocket 8-K EX-99.1 (Nov 12, 2026)", "Rocket expects to complete pivotal trial dosing by mid-2027, with topline results anticipated in mid-2028.", NO.format("RP-A501")))
RCUS = "https://www.businesswire.com/news/home/20261104238983/en/Arcus-Biosciences-Reports-Third-Quarter-2026-Financial-Results-and-Provides-a-Pipeline-Update/"
add("readout_rcus_2027-12-31", RCUS, R("Arcus Q3 release (Nov 4, 2026), under \"Upcoming Data Expected in 2027:\"", "More mature OS data for the ARC-20 cohort evaluating casdatifan plus cabozantinib in second-line ccRCC.", NO.format("casdatifan")))
add("readout_rcus_2027-12-31-casdatifan", RCUS, R("Arcus Q3 release (Nov 4, 2026), under \"Upcoming Data Expected in 2027:\"", "Early efficacy and safety data for the ARC-20 cohort evaluating casdatifan plus ivonescimab.", NO.format("casdatifan")))
add("readout_rlay_2027-12-31", GNW + "2026/11/04/3395819/0/en/relay-therapeutics-reports-third-quarter-2026-financial-results-and-corporate-updates.html",
    R("Relay Q3 release (Nov 4, 2026)", "Data update for Phase 1/2 ReDiscover trial triplet combination in 2027", "Relay's Dec 14, 2026 8-K (ASH) says the frontline triplet Phase 3 is estimated to start in early 2027; no new data timing."))
add("readout_rvmd_2027-12-31-rmc5127", "https://ir.revmed.com/news-releases/news-release-details/revolution-medicines-reports-third-quarter-2026-financial",
    R("Revolution Medicines Q3 release (Nov 4, 2026)", "The company expects to report initial clinical monotherapy data in 2027.", NO.format("RMC-5127")))
add("readout_rxrx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1601830/000160183026000144/exhibit991-q0326.htm",
    R("Recursion 8-K EX-99.1 (Nov 2, 2026)", "Preliminary dose expansion data in endometrial cancer are expected in the second half of 2027.", NO.format("REC-1245")))
add("readout_sgmt_2027-12-31", GNW + "2026/11/12/3401448/0/en/sagimet-biosciences-reports-third-quarter-2026-financial-results-and-provides-corporate-updates.html",
    R("Sagimet Q3 release (Nov 12, 2026), AURORA (U.S.)", "with topline data expected in the second half of 2027.", NO.format("denifanstat")))
add("readout_srrk_2027-12-31", "https://www.businesswire.com/news/home/20261110252867/en/Scholar-Rock-Reports-Third-Quarter-2026-Financial-Results-and-Recent-Business-Highlights/",
    R("Scholar Rock Q3 release (Nov 10, 2026)", "Scholar Rock expects to have topline data by year end 2026 and plans to share data from this study in early 2027.", NO.format("SRK-439")))
SRZN = "https://www.sec.gov/Archives/edgar/data/1824893/000119312526453641/srzn-ex99_1.htm"
for rid in ("readout_srzn_2027-12-31", "readout_srzn_2028-12-31"):
    add(rid, SRZN, R("Surrozen 8-K EX-99.1 (Nov 9, 2026)", "Topline data from DUET Phase 1b expected in second half of 2027; Phase 2a topline data expected in 2028", NO.format("SZN-8141")))
STTK = GNW + "2026/11/05/3396386/0/en/shattuck-labs-reports-third-quarter-2026-financial-results-and-recent-business-highlights.html"
add("readout_sttk_2028-06-30", STTK, R("Shattuck Q3 release (Nov 5, 2026), RECEPTIVE-CD1", "These data are expected in the first half of 2028.", NO.format("SL-325")))
add("readout_sttk_2028-06-30-sl325", STTK, R("Shattuck Q3 release (Nov 5, 2026), RECEPTIVE-HS1", "with data expected in the first half of 2028.", NO.format("SL-325")))
add("readout_syre_2028-12-31", GNW + "2026/11/03/3394730/0/en/spyre-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html",
    R("Spyre Q3 release (Nov 3, 2026)", "Topline Week 16 results are planned in late 2027 or early 2028.", NO.format("SPY072")))
TRVI = "https://www.sec.gov/Archives/edgar/data/1563880/000119312526453670/trvi-ex99_1.htm"
add("readout_trvi_2027-12-31", TRVI, R("Trevi 8-K EX-99.1 (Nov 9, 2026), OCEAN-2", "topline results are expected in the second half of 2027", NO.format("Haduvio")))
add("readout_trvi_2027-12-31-haduvio", TRVI, R("Trevi 8-K EX-99.1 (Nov 9, 2026), LAKE", "The Company continues to expect topline results from the full trial in the second half of 2027.", NO.format("Haduvio")))
add("readout_trvi_2028-06-30", TRVI, R("Trevi 8-K EX-99.1 (Nov 9, 2026), OCEAN-1", "topline results are expected in the first half of 2028", NO.format("Haduvio")))
add("readout_trvi_2028-06-30-haduvio", TRVI, R("Trevi 8-K EX-99.1 (Nov 9, 2026), non-IPF ILD Phase 2", "topline results are expected in the first half of 2028", NO.format("Haduvio")))
TTRX = "https://www.sec.gov/Archives/edgar/data/2023016/000121390026117781/ea031158701ex99-1.htm"
add("readout_ttrx_2027-12-31", TTRX, R("Turn 8-K EX-99.1 presentation (Nov 2026), hidradenitis suppurativa", "Q4 2027 Topline Readout Expected", NO.format("GX-03")))
add("readout_ttrx_2028-06-30", TTRX, R("Turn 8-K EX-99.1 presentation (Nov 2026), onychomycosis Phase 3", "1H 2028 Interim Analysis Expected", NO.format("GX-03")))
add("readout_ttrx_2028-12-31", TTRX, R("Turn 8-K EX-99.1 presentation (Nov 2026), onychomycosis Phase 3", "Q4 2028 Topline Results Expected", NO.format("GX-03")))
add("readout_tvtx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/0001438533/000143853326000074/a2026q3_8-kxex991.htm",
    R("Travere 8-K EX-99.1, Q3 release (Nov 2, 2026), HARMONY", "with topline data anticipated in 2H 2027.", NO.format("pegtibatinase")))
TYRA = "https://www.prnewswire.com/news-releases/tyra-biosciences-reports-third-quarter-2026-financial-results-and-recent-highlights-302934907.html"
add("readout_tyra_2026-08-31", TYRA, R("Tyra Q3 release (Nov 10, 2026), milestone for 2027", "LG-UTUC: Initial Phase 2 results", NO.format("dabogratinib")))
add("readout_tyra_2027-12-31", TYRA, R("Tyra Q3 release (Nov 10, 2026), milestone for 2027", "ACH: Initial Phase 2 results from safety sentinel cohort", NO.format("dabogratinib")))
add("readout_tyra_2027-12-31-dabogratin", TYRA, R("Tyra Q3 release (Nov 10, 2026), milestone for 2027", "IR NMIBC: Phase 3 adjuvant study initiation; additional Phase 2 ablative study results", NO.format("dabogratinib")))
add("readout_ucbjy_2028-12-31", "https://www.ucb.com/newsroom/press-releases/article/ucb-delivers-strong-results-raises-2026-guidance-and-positions-for-next-growth-phase",
    R("UCB Half-Year Report 2026 (Jul 30, 2026)", "First topline results are expected in 2028.", "UCB does not file 8-Ks or 6-Ks; no newer UCB statement of this timing was found in this pass."))
add("readout_uthr_2027-12-31", "https://ir.unither.com/~/media/Files/U/United-Therapeutics-IR/documents/events-and-presentations/q3-2026-investor-presentation.pdf",
    R("United Therapeutics Q3 2026 investor presentation, slide 16", "TETON-PPF data expected 2H/27", "No 8-K filed Nov 15 to Dec 30, 2026 names Tyvaso or TETON-PPF."))
add("readout_vcre_2027-12-31", "https://storage.mfn.se/3098414f-1509-4dbc-ab9e-37cdd131c2fc/interim-report-q3-2026.pdf",
    R("Vicore interim report Q3 2026 (Nov 5, 2026)", "with topline results on the therapeutic potential of buloxibutid expected in mid-2027.", "Inside the row's 2027."))
VKTX = "https://www.prnewswire.com/news-releases/viking-therapeutics-reports-third-quarter-2026-financial-results-and-provides-corporate-update-302922632.html"
add("readout_vktx_2027-12-31", VKTX, R("Viking Q3 release (Oct 28, 2026)", "The company expects the results from Part 2 of this study to be available in 2027.", NO.format("VK2735")))
add("readout_vktx_vanquish2_2026q3", VKTX, R("Viking Q3 release (Oct 28, 2026), VANQUISH-1 and VANQUISH-2", "The company expects these studies to be completed in 2027.", NO.format("VK2735")))
add("readout_vktx_2028-12-31", VKTX, R("Viking Q3 release (Oct 28, 2026)", "The company anticipates the results of the extension studies to be available in 2028.", NO.format("VK2735")))
add("readout_vogx_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1903784/000118518526005214/vogenxex99-1.htm",
    R("Vogenx 8-K EX-99.1 (Nov 6, 2026)", "topline results expected in the second half of 2027", NO.format("mizagliflozin")))
add("readout_vtvt_2027-12-31", "https://www.sec.gov/Archives/edgar/data/1641489/000164148926000035/vtvt-20260930xexx991pressr.htm",
    R("vTv 8-K EX-99.1, Q3 release (Nov 5, 2026)", "Topline results are expected in mid 2027.", NO.format("cadisegliatin")))
add("readout_vxrt_2027-12-31-oral", "https://investors.vaxart.com/news-releases/news-release-details/vaxart-provides-business-update-and-reports-third-quarter-2026",
    R("Vaxart Q3 release (Nov 5, 2026)", "expects to release topline efficacy and safety data from the complete study", "by mid-year 2027. No 8-K filed Nov 15 to Dec 30, 2026 names VXA-CoV2."))
add("readout_wve_2027-12-31", "https://ir.wavelifesciences.com/news-releases/news-release-details/wave-life-sciences-highlights-wve-007-inhbe-sirna-progress",
    R("Wave release (Nov 13, 2026), read through its verbatim BioSpace press-release copy because the IR page refuses automated reads", "Wave expects to deliver six-month data from its Phase 2a trial in 2027.", NO.format("WVE-007")))
add("readout_xene_2027-12-31", GNW + "2026/11/09/3398912/33485/en/xenon-reports-q3-2026-financial-results-and-provides-business-update.html",
    R("Xenon Q3 release (Nov 9, 2026)", "Data from the Phase 1b study are expected in 2027.", NO.format("NBI-921355")))
add("readout_xers_2028-12-31", "https://www.sec.gov/Archives/edgar/data/1867096/000186709626000114/exh991q32026earningsrelease.htm",
    R("Xeris 8-K EX-99.1, Q3 release (Nov 5, 2026)", "Xeris remains on track to initiate Cornerstone by year-end 2026, with topline data expected in late 2028", NO.format("XP-8121")))
XFOR = GNW + "2026/11/04/3395871/0/en/x4-pharmaceuticals-reports-third-quarter-2026-financial-results-and-provides-corporate-update.html"
for rid in ("readout_xfor_2028-03-31", "readout_xfor_2028-03-31-mavorixafo"):
    add(rid, XFOR, R("X4 Q3 release (Nov 4, 2026)", "With topline data from both our global 4WARD trial and our new 4STEPS trial expected in the first quarter of 2028", NO.format("mavorixafor")))
YARW = "https://www.sec.gov/Archives/edgar/data/1566044/000156604426000017/yarw-q32026earningsrelease.htm"
add("readout_yarw_2027-12-31", YARW, R("Yarrow 8-K EX-99.1, Q3 release (Nov 12, 2026)", "Topline results from the Phase 2a portion of the trial are expected in the second half of 2027.", NO.format("YB-101")))
add("readout_yarw_2027-12-31-yb101", YARW, R("Yarrow 8-K EX-99.1, Q3 release (Nov 12, 2026)", "Data from GenSci's ongoing Phase 1 multiple ascending dose (\"MAD\") trial in TED are anticipated in the second half of 2027", NO.format("YB-101")))


C.append((KZIA_ID, "FIXED", KZIA_6K,
          "Re-read 2026-12-30 (UTC). Kazia 6-K EX-99.1 (Nov 19, 2026 release): milestone-linked warrants \"" + KZIA_Q +
          "\" Newer than the Sep 1, 2026 release the row quoted (full readout in 2028). Row narrowed to the first half "
          "of 2028."))

CORR = [
    {"date": DAY, "page": "/ticker/KZIA",
     "was": ("Kazia's paxalisib HR+/HER2- breast cancer expansion readout was listed for 2028, from Kazia's September 1, "
             "2026 release (\u201ca full readout anticipated in 2028\u201d)."),
     "now": ("Kazia's newer release of November 19, 2026 (Form 6-K) says the HR+/HER2- data readout is \u201cexpected 1H "
             "2028\u201d. The row now shows the first half of 2028 and quotes it."),
     "source": KZIA_6K},
]


def jtext(p):
    return io.open(p, encoding="utf-8").read()


def jsave_like(p, raw, d):
    out = json.dumps(d, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else "")
    if out != raw:
        io.open(p, "w", encoding="utf-8").write(out)
        return True
    return False


def fix_kzia(changes):
    src = jtext(P)
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    r = next(x for x in rows if x["id"] == KZIA_ID)
    d = r["_d"]
    assert r["st"] == "Guided" and d.get("indication") == "HR+/HER2- breast cancer", r["st"]
    if d.get("guided_window") != "2028-H1":
        assert d.get("source_url") == KZIA_SEP1 and r["d"] == "2028-12-31", d.get("source_url")
        d.setdefault("date_history", []).append(
            {"date": "2028-06-30", "changed": DAY,
             "why": ("Re-sourced to the company's newer statement (6-K EX-99.1, 2026-11-19): \u201c" + KZIA_Q + "\u201d "
                     "Was \u201cClinical updates are anticipated throughout 2027, with a full readout anticipated in "
                     "2028.\u201d (press release 2026-09-01); window was 2028, now the first half of 2028.")})
    for k, v in (("guided_precision", "half"), ("guided_window", "2028-H1"), ("guided_label", "1H 2028"),
                 ("guided_form", "6-K EX-99.1"), ("guided_filed", "2026-11-19"), ("guidance_text", KZIA_SHORT),
                 ("date_quote", KZIA_SHORT), ("source_url", KZIA_6K), ("source", "company guidance (SEC filing)"),
                 ("readout_described", "HR+/HER2- data readout"),
                 ("guidance_checked", {"date": DAY, "note": ("Newest dated statement: Kazia 6-K EX-99.1, 2026-11-19, "
                                                             "HR+/HER2- data readout expected 1H 2028.")})):
        if d.get(k) != v:
            d[k] = v
            changes.append(f"{KZIA_ID}._d.{k}")
    for k, v in (("d", "2028-06-30"), ("url", KZIA_6K)):
        if r.get(k) != v:
            r[k] = v
            changes.append(f"{KZIA_ID}.{k}")
    new = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
    if new != src:
        io.open(P, "w", encoding="utf-8").write(new)


def main():
    changes = []
    fix_kzia(changes)
    src = jtext(P)
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, verdict, url, note in C:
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

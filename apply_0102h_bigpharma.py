# -*- coding: utf-8 -*-
"""apply_0102h_bigpharma.py -- Phase 3 results that large US-listed drugmakers announced from Oct 1 to Dec 31, 2026 on
their own newsrooms (no 8-K), for trials pdufa.bio never listed, added as rows already Reported; plus one 2027 window
stated in one of those releases (OMW, Eastern day Jan 2, 2027).

How they were found: the newsroom lists of Eli Lilly (PR Newswire company page), Pfizer (pfizer.com press releases,
pages 1-2), Merck (merck.com/media/news, pages 1-4, Sep 18 to Dec 22, 2026), AbbVie (PR Newswire company page, Oct 1
to Dec 15), Johnson & Johnson (jnj.com lists, partial) and Bristol Myers Squibb (web search, news.bms.com) were read,
and every release that announced a Phase 3 primary-endpoint result was opened. EDGAR full-text search of 6-K filings
(Oct 1, 2026 to Jan 2, 2027) was read for AstraZeneca, Novartis, Sanofi, Novo Nordisk and GSK; their Phase 3 results
in that window are already on the site (AZN LAVENDER, NVS ORION-4/RECHARGE/VAYHIT-1, GSK OCEAN/ARTEMIS-011) or were
approvals. Each release below was read with WebFetch on the Eastern day Jan 2, 2027 (~09:10-10:40 UTC = 4:10-5:40 AM
ET = 1:10-2:40 AM PT; the fetch tool served stored copies) and re-opened by a red-team pass that checked the headline,
the quoted words, trial name, phase and NCT number word for word, and that the release is the company's first report
of the result (not a conference presentation of a topline given earlier). Headlines longer than the fetch tool's
125-character quote limit were printed in segments and are joined here with a single space.

Every ticker is a large NYSE-listed company that still trades; none is a target in acquisitions.json (each appears
there only as a buyer). No partner row exists for any of these trials (searched the dataset and
readout_reported_manual.json by trial name, NCT and drug; Protagonist, Kelun-Biotech: none).

Rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_lly_2026-10-19-shine2  LLY  2026-10-19  Lilly release (PR Newswire, "INDIANAPOLIS, Oct. 19, 2026", 04:40
    ET): mirikizumab (Omvoh), SHINE-2 Phase 3 single-arm open-label study, pediatric ulcerative colitis (ages 4 to
    17 enrolled; efficacy population 6 to 17); one-year results presented at UEG Week 2026. "Among responders, 50%
    achieved clinical remission at Week 52, meeting the study's primary endpoint."
    https://www.prnewswire.com/news-releases/lillys-omvoh-mirikizumab-mrkz-meets-primary-endpoint-of-clinical-remission-and-is-the-first-il-23p19-inhibitor-to-report-one-year-phase-3-results-in-pediatric-ulcerative-colitis-302911320.html
 2. readout_lly_2026-10-28-transcendt2d2  LLY  2026-10-28  Lilly release (PR Newswire, "INDIANAPOLIS, Oct 28, 2026",
    06:45 ET): retatrutide vs Ozempic 2 mg, TRANSCEND-T2D-2 Phase 3 (NCT06260722), type 2 diabetes; "positive topline
    results". "At 80 weeks, retatrutide met the primary and all key secondary endpoints".
    https://www.prnewswire.com/news-releases/lillys-retatrutide-delivered-greater-a1c-reduction-and-more-than-double-the-weight-loss-of-ozempics-highest-approved-dose-in-head-to-head-trial-302921328.html
 3. readout_lly_2026-11-09-attainosa  LLY  2026-11-09  Lilly release (PR Newswire, "INDIANAPOLIS, Nov. 9, 2026", 09:30
    ET): orforglipron (Foundayo), ATTAIN-OSA Phase 3 (NCT06649045; two pivotal studies, without and with PAP),
    obstructive sleep apnea with obesity or overweight; presented at AHA Scientific Sessions 2026 the same day. No
    earlier topline found (Lilly Q2 and Q3 2026 results releases do not name ATTAIN-OSA). "At 52 weeks, Foundayo met
    the primary endpoint, significantly reducing the apnea-hypopnea index (AHI)".
    https://www.prnewswire.com/news-releases/lillys-foundayo-orforglipron-significantly-reduced-obstructive-sleep-apnea-severity-reinforcing-its-potential-to-improve-health-beyond-weight-loss-302932877.html
 4. readout_pfe_2026-10-27-magnetismm32  PFE  2026-10-27  Pfizer release (pfizer.com, Business Wire, "Tuesday, October
    27, 2026 - 06:45am"): elranatamab (ELREXFIO) monotherapy, MagnetisMM-32 Phase 3, relapsed or refractory multiple
    myeloma; "today announced topline results". "At the pre-specified interim analysis for efficacy, the study met its
    primary endpoint of progression-free survival (PFS)". NCT06152575 is stated in Pfizer's Dec 15, 2026 ASH release
    (not in the Oct 27 release).
    https://www.pfizer.com/news/press-release/press-release-detail/pfizers-elrexfio-outperforms-standard-regimens-and-meets
 5. readout_mrk_2026-11-20-trofuse015  MRK  2026-11-20  Merck release (merck.com, "November 20, 2026 6:45 am EST"):
    sacituzumab tirumotecan (sac-TMT, licensed from Kelun-Biotech), TroFuse-015 pivotal Phase 3 (NCT06356311),
    third-line or later gastroesophageal adenocarcinoma. "met its primary endpoint of overall survival (OS)".
    https://www.merck.com/news/merck-announces-trofuse-015-trial-evaluating-sacituzumab-tirumotecan-sac-tmt-met-primary-endpoint-of-overall-survival-os-in-third-line-or-later-locally-advanced-unresectable-or-metastatic-gastroes/
 6. readout_mrk_2026-12-15-atlasuc  MRK  2026-12-15  Merck release (merck.com, "December 15, 2026 6:45 am EST"):
    tulisokibart, ATLAS-UC Study 1 (induction and maintenance), Phase 3 (NCT06052059 for the program), ulcerative
    colitis; "today announced topline results". "The study met its primary endpoint of clinical remission according
    to the Modified Mayo Score (MMS) at week 12". (Study 2, induction only, was announced earlier, per the release,
    before Sep 18, 2026.)
    https://www.merck.com/news/mercks-tulisokibart-met-primary-and-ranked-secondary-endpoints-in-phase-3-atlas-uc-induction-and-maintenance-study-in-patients-with-moderately-to-severely-active-ulcerative-colitis-uc/
 7. readout_mrk_2026-12-16-coralreefcombo  MRK  2026-12-16  Merck release (merck.com, "December 16, 2026, 6:45 am
    EST"): enlicitide (LIPFENDRA) with rosuvastatin, CORALreef Combination Phase 3 (NCT07216482), untreated
    hypercholesterolemia; "positive topline results". "CORALreef Combination successfully met its primary endpoint of
    mean percent change from baseline in LDL-C at week 8".
    https://www.merck.com/news/mercks-lipfendra-enlicitide-coadministered-with-rosuvastatin-met-all-primary-and-key-secondary-endpoints-in-phase-3-coralreef-combination-study-in-adults-with-hypercholesterolemia/
 8. readout_jnj_2026-11-07-iconicpsa1  JNJ  2026-11-07  J&J release (jnj.com, "New Brunswick, N.J. (November 7,
    2026)"): icotrokinra (ICOTYDE), ICONIC-PsA 1 Phase 3 (NCT06878404), biologic-naive active psoriatic arthritis;
    late-breaking poster at ACR Convergence 2026. No earlier report: EDGAR full text "ICONIC-PsA" in 2026 finds only
    Protagonist 8-Ks of Jan 12 and Aug 5, 2026, which list the study as ongoing. "The Phase 3 ICONIC-PsA 1 study met
    its primary endpoint".
    https://www.jnj.com/media-center/press-releases/johnson-johnson-announces-icotyde-icotrokinra-delivers-significant-improvement-in-psoriatic-arthritis-disease-activity-among-biologic-naive-patients-with-once-daily-targeted-oral-peptide
 9. readout_abbv_2026-10-22-intrepid  ABBV  2026-10-22  AbbVie release (news.abbvie.com, "NORTH CHICAGO, Ill., Oct.
    22, 2026 /PRNewswire/"): lutikizumab, INTREPID Phase 3 (NCT06468228), hidradenitis suppurativa; "today announced
    positive topline results". "The study met its primary endpoint and 8 ranked secondary endpoints." (The site's
    open row readout_abbv_2027-12-31 is the 36-week extension from the same release and stays as it is.)
    https://news.abbvie.com/2026-10-22-AbbVie-Announces-Topline-Results-from-the-Phase-3-INTREPID-Trial-Showing-Lutikizumab-Significantly-Improved-Signs-and-Symptoms-of-Disease-in-Patients-with-Hidradenitis-Suppurativa
10. readout_abbv_2026-12-14-stepuphs  ABBV  2026-12-14  AbbVie release (PR Newswire, "North Chicago, Ill., December 14,
    2026", 08:30 ET): upadacitinib (RINVOQ), Step-Up HS Phase 3 (NCT05889182), Period 1, hidradenitis suppurativa
    after biologic therapy; "positive topline results from Period 1". "The study met its primary endpoint of HiSCR 50
    at Week 16 and all ranked secondary endpoints".
    https://www.prnewswire.com/news-releases/abbvies-upadacitinib-rinvoq-succeeds-at-week-16-in-phase-3-study-of-patients-with-moderate-to-severe-hidradenitis-suppurativa-where-limited-treatment-options-exist-302966149.html
11. readout_bmy_2026-10-12-aloftipf  BMY  2026-10-12  BMS release (news.bms.com, "PRINCETON, N.J.--(BUSINESS WIRE)--",
    October 12, 2026): admilparant, ALOFT-IPF pivotal Phase 3 (NCT06003426), idiopathic pulmonary fibrosis. "The trial
    met its primary endpoint at the 60 mg dose". (The site's open row for ALOFT-PPF is a different trial.)
    https://news.bms.com/news/details/2026/Bristol-Myers-Squibb-Announces-Phase-3-ALOFT-IPF-Trial-Evaluating-Admilparant-in-Adults-with-Idiopathic-Pulmonary-Fibrosis-Met-Primary-Endpoint/default.aspx
12. readout_bmy_2026-11-25-poetyksle1  BMY  2026-11-25  BMS release (news.bms.com, Business Wire, November 25, 2026):
    deucravacitinib (Sotyktu), POETYK SLE-1 Phase 3 (NCT05617677), systemic lupus erythematosus; "today announced
    topline results". "The POETYK SLE-1 trial met the primary endpoint".
13. readout_bmy_2026-11-25-poetyksle2  BMY  2026-11-25  same release: POETYK SLE-2 Phase 3 (NCT05620407). "the primary
    endpoint was not met due to a higher placebo response than was seen in POETYK SLE-1."
    https://news.bms.com/news/details/2026/Bristol-Myers-Squibb-Announces-Results-from-Phase-3-POETYK-SLE-1-and-POETYK-SLE-2-Trials-Evaluating-Sotyktu-deucravacitinib-in-Systemic-Lupus-Erythematosus/default.aspx

Guided (company window, same release as row 10):
14. readout_abbv_2027-12-31-stepuphs  ABBV  2027 (year)  "Additional data from the study are expected in 2027 and may be
    used to support regulatory submissions for upadacitinib in hidradenitis suppurativa."

Stored as apply_0102g_results.py stores results the site never listed (st Reported, d = release day, dp day, source
and reported_source_url = the company's release, outcome words in "oc", a readout_reported_manual.json entry with
outcome "positive" or "primary endpoint not met"); the guided row as apply_0102g_readouts.py stores a company window.
No release printed a time after 4 PM ET, so none is marked released after the close. No /corrections entry: no
published fact changes (results the site did not carry, not fixes).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
dateline; times are as printed (Eastern where the release says ET or EST; Pfizer's site prints no zone).

    python apply_0102h_bigpharma.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T10:40:00Z"

MET = ("Met primary endpoint", "positive")
NOT_MET = ("Did not meet primary endpoint", "primary endpoint not met")

PRN = "https://www.prnewswire.com/news-releases/"
U_SHINE = PRN + ("lillys-omvoh-mirikizumab-mrkz-meets-primary-endpoint-of-clinical-remission-and-is-the-first-il-23p19-"
                 "inhibitor-to-report-one-year-phase-3-results-in-pediatric-ulcerative-colitis-302911320.html")
U_TRANS = PRN + ("lillys-retatrutide-delivered-greater-a1c-reduction-and-more-than-double-the-weight-loss-of-ozempics-"
                 "highest-approved-dose-in-head-to-head-trial-302921328.html")
U_OSA = PRN + ("lillys-foundayo-orforglipron-significantly-reduced-obstructive-sleep-apnea-severity-reinforcing-its-"
               "potential-to-improve-health-beyond-weight-loss-302932877.html")
U_MM32 = ("https://www.pfizer.com/news/press-release/press-release-detail/"
          "pfizers-elrexfio-outperforms-standard-regimens-and-meets")
U_TF15 = ("https://www.merck.com/news/merck-announces-trofuse-015-trial-evaluating-sacituzumab-tirumotecan-sac-tmt-met-"
          "primary-endpoint-of-overall-survival-os-in-third-line-or-later-locally-advanced-unresectable-or-metastatic-"
          "gastroes/")
U_ATLAS = ("https://www.merck.com/news/mercks-tulisokibart-met-primary-and-ranked-secondary-endpoints-in-phase-3-atlas-"
           "uc-induction-and-maintenance-study-in-patients-with-moderately-to-severely-active-ulcerative-colitis-uc/")
U_CORAL = ("https://www.merck.com/news/mercks-lipfendra-enlicitide-coadministered-with-rosuvastatin-met-all-primary-and-"
           "key-secondary-endpoints-in-phase-3-coralreef-combination-study-in-adults-with-hypercholesterolemia/")
U_ICON = ("https://www.jnj.com/media-center/press-releases/johnson-johnson-announces-icotyde-icotrokinra-delivers-"
          "significant-improvement-in-psoriatic-arthritis-disease-activity-among-biologic-naive-patients-with-once-daily-"
          "targeted-oral-peptide")
U_INTR = ("https://news.abbvie.com/2026-10-22-AbbVie-Announces-Topline-Results-from-the-Phase-3-INTREPID-Trial-Showing-"
          "Lutikizumab-Significantly-Improved-Signs-and-Symptoms-of-Disease-in-Patients-with-Hidradenitis-Suppurativa")
U_STEP = PRN + ("abbvies-upadacitinib-rinvoq-succeeds-at-week-16-in-phase-3-study-of-patients-with-moderate-to-severe-"
                "hidradenitis-suppurativa-where-limited-treatment-options-exist-302966149.html")
U_ALOFT = ("https://news.bms.com/news/details/2026/Bristol-Myers-Squibb-Announces-Phase-3-ALOFT-IPF-Trial-Evaluating-"
           "Admilparant-in-Adults-with-Idiopathic-Pulmonary-Fibrosis-Met-Primary-Endpoint/default.aspx")
U_SLE = ("https://news.bms.com/news/details/2026/Bristol-Myers-Squibb-Announces-Results-from-Phase-3-POETYK-SLE-1-and-"
         "POETYK-SLE-2-Trials-Evaluating-Sotyktu-deucravacitinib-in-Systemic-Lupus-Erythematosus/default.aspx")
H_SLE = ("Bristol Myers Squibb Announces Results from Phase 3 POETYK SLE-1 and POETYK SLE-2 Trials Evaluating Sotyktu "
         "(deucravacitinib) in Systemic Lupus Erythematosus")
W_SLE = "Bristol Myers Squibb release, Business Wire, “PRINCETON, N.J.”, November 25, 2026, no time printed"

NEW = [
    dict(id="readout_lly_2026-10-19-shine2", t="LLY", company="ELI LILLY & Co", d="2026-10-19",
         name="mirikizumab (Omvoh) Phase 3 SHINE-2 one-year results (pediatric ulcerative colitis)",
         ta="Gastroenterology", program="mirikizumab (Omvoh)", trial="SHINE-2 (Phase 3, single-arm, open-label)",
         nct=None, indication="Moderately to severely active ulcerative colitis in pediatric patients",
         url=U_SHINE,
         head=("Lilly's Omvoh (mirikizumab-mrkz) meets primary endpoint of clinical remission and is the first "
               "IL-23p19 inhibitor to report one-year Phase 3 results in pediatric ulcerative colitis"),
         lead="", quote="Among responders, 50% achieved clinical remission at Week 52, meeting the study's primary endpoint.",
         when="Lilly release, “INDIANAPOLIS, Oct. 19, 2026 /PRNewswire/”, 04:40 ET",
         tail=(" The release says the primary endpoint was judged against a pre-specified benchmark based on the adult "
               "placebo remission rate, and that the one-year results were presented at UEG Week 2026."),
         oc=MET),
    dict(id="readout_lly_2026-10-28-transcendt2d2", t="LLY", company="ELI LILLY & Co", d="2026-10-28",
         name="retatrutide vs Ozempic 2 mg Phase 3 TRANSCEND-T2D-2 topline (type 2 diabetes)", ta="Metabolic",
         program="retatrutide", trial="TRANSCEND-T2D-2 (Phase 3, NCT06260722)", nct="NCT06260722",
         indication="Type 2 diabetes inadequately controlled with metformin, with or without an SGLT2 inhibitor",
         url=U_TRANS,
         head=("Lilly's retatrutide delivered greater A1C reduction and more than double the weight loss of Ozempic's "
               "highest approved dose in head-to-head trial"),
         lead="", quote="At 80 weeks, retatrutide met the primary and all key secondary endpoints",
         when="Lilly release, “INDIANAPOLIS, Oct 28, 2026 /PRNewswire/”, 06:45 ET",
         oc=MET),
    dict(id="readout_lly_2026-11-09-attainosa", t="LLY", company="ELI LILLY & Co", d="2026-11-09",
         name="orforglipron (Foundayo) Phase 3 ATTAIN-OSA results (obstructive sleep apnea)", ta="Respiratory",
         program="orforglipron (Foundayo)", trial="ATTAIN-OSA (Phase 3, NCT06649045)", nct="NCT06649045",
         indication="Moderate-to-severe obstructive sleep apnea in adults with obesity or overweight",
         url=U_OSA,
         head=("Lilly's Foundayo (orforglipron) significantly reduced obstructive sleep apnea severity, reinforcing its "
               "potential to improve health beyond weight loss"),
         lead="", quote="At 52 weeks, Foundayo met the primary endpoint, significantly reducing the apnea-hypopnea index (AHI)",
         when="Lilly release, “INDIANAPOLIS, Nov. 9, 2026 /PRNewswire/”, 09:30 ET",
         tail=(" The release says the trial comprised two pivotal studies (without and with PAP therapy) and that the "
               "results were presented at the American Heart Association Scientific Sessions 2026 that day."),
         oc=MET),
    dict(id="readout_pfe_2026-10-27-magnetismm32", t="PFE", company="Pfizer Inc.", d="2026-10-27",
         name="elranatamab (ELREXFIO) Phase 3 MagnetisMM-32 topline (relapsed or refractory multiple myeloma)",
         ta="Oncology", program="elranatamab (ELREXFIO)", trial="MagnetisMM-32 (Phase 3, NCT06152575)",
         nct="NCT06152575",
         indication="Relapsed or refractory multiple myeloma after anti-CD38 therapy and lenalidomide",
         url=U_MM32,
         head=("Pfizer's ELREXFIO Outperforms Standard Regimens and Meets Primary Endpoint in Phase 3 Study in Relapsed "
               "or Refractory Multiple Myeloma"),
         lead="", quote=("At the pre-specified interim analysis for efficacy, the study met its primary endpoint of "
                         "progression-free survival (PFS)"),
         when="Pfizer release, Business Wire, “Tuesday, October 27, 2026 - 06:45am” as printed on pfizer.com",
         tail=" The NCT number is stated in Pfizer's Dec 15, 2026 release of the detailed results.",
         oc=MET),
    dict(id="readout_mrk_2026-11-20-trofuse015", t="MRK", company="Merck & Co., Inc.", d="2026-11-20",
         name=("sacituzumab tirumotecan (sac-TMT) Phase 3 TroFuse-015 overall survival (third-line or later "
               "gastroesophageal adenocarcinoma)"), ta="Oncology",
         program="sacituzumab tirumotecan (sac-TMT), licensed from Kelun-Biotech",
         trial="TroFuse-015 (pivotal Phase 3, NCT06356311)", nct="NCT06356311",
         indication=("Locally advanced unresectable or metastatic gastroesophageal adenocarcinoma after two or more "
                     "prior lines of systemic therapy"),
         url=U_TF15,
         head=("Merck Announces TroFuse-015 Trial Evaluating Sacituzumab Tirumotecan (Sac-TMT) Met Primary Endpoint of "
               "Overall Survival (OS) in Third-Line or Later Locally Advanced Unresectable or Metastatic "
               "Gastroesophageal Adenocarcinoma"),
         lead="the trial ", quote="met its primary endpoint of overall survival (OS)",
         when="Merck release, Business Wire, “November 20, 2026 6:45 am EST”",
         oc=MET),
    dict(id="readout_mrk_2026-12-15-atlasuc", t="MRK", company="Merck & Co., Inc.", d="2026-12-15",
         name="tulisokibart Phase 3 ATLAS-UC Study 1 (induction and maintenance) topline (ulcerative colitis)",
         ta="Gastroenterology", program="tulisokibart",
         trial="ATLAS-UC Study 1, induction and maintenance (Phase 3, NCT06052059)", nct="NCT06052059",
         indication="Moderately to severely active ulcerative colitis",
         url=U_ATLAS,
         head=("Merck's Tulisokibart Met Primary and Ranked Secondary Endpoints in Phase 3 ATLAS-UC Induction and "
               "Maintenance Study in Patients With Moderately to Severely Active Ulcerative Colitis (UC)"),
         lead="", quote=("The study met its primary endpoint of clinical remission according to the Modified Mayo Score "
                         "(MMS) at week 12"),
         when="Merck release, Business Wire, “December 15, 2026 6:45 am EST”",
         tail=(" The sentence goes on to name week 52 (maintenance). The release says ATLAS-UC Study 2 (induction only) "
               "was announced earlier."),
         oc=MET),
    dict(id="readout_mrk_2026-12-16-coralreefcombo", t="MRK", company="Merck & Co., Inc.", d="2026-12-16",
         name="enlicitide (LIPFENDRA) + rosuvastatin Phase 3 CORALreef Combination topline (hypercholesterolemia)",
         ta="Cardiovascular", program="enlicitide (LIPFENDRA) coadministered with rosuvastatin",
         trial="CORALreef Combination (Phase 3, NCT07216482)", nct="NCT07216482",
         indication="Adults with hypercholesterolemia not receiving lipid-lowering therapy at enrollment",
         url=U_CORAL,
         head=("Merck's LIPFENDRA® (enlicitide) Coadministered with Rosuvastatin Met All Primary and Key Secondary "
               "Endpoints in Phase 3 CORALreef Combination Study in Adults with Hypercholesterolemia"),
         lead="", quote=("CORALreef Combination successfully met its primary endpoint of mean percent change from "
                         "baseline in LDL-C at week 8"),
         when="Merck release, Business Wire, “December 16, 2026, 6:45 am EST”",
         oc=MET),
    dict(id="readout_jnj_2026-11-07-iconicpsa1", t="JNJ", company="Johnson & Johnson", d="2026-11-07",
         name="icotrokinra (ICOTYDE) Phase 3 ICONIC-PsA 1 results (psoriatic arthritis)", ta="Immunology",
         program="icotrokinra (ICOTYDE)", trial="ICONIC-PsA 1 (Phase 3, NCT06878404)", nct="NCT06878404",
         indication="Active psoriatic arthritis in biologic-naive adults",
         url=U_ICON,
         head=("Johnson & Johnson announces ICOTYDE® (icotrokinra) delivers significant improvement in psoriatic "
               "arthritis disease activity among biologic-naive patients with once-daily targeted oral peptide"),
         lead="", quote="The Phase 3 ICONIC-PsA 1 study met its primary endpoint",
         when="Johnson & Johnson release, “New Brunswick, N.J. (November 7, 2026)”, no time printed",
         tail=(" The release says the data were presented as a late-breaking poster at ACR Convergence 2026."
              " Fierce Pharma (November 2026), reporting the trial data, says the 400 mg dose did not meet the primary endpoint (ACR20 at week 16, 52%, p=0.052) while the 200 mg dose met it (58% vs 41% on placebo); the trial's testing order needed both doses to be significant before the secondary endpoints could be tested formally: https://www.fiercepharma.com/pharma/jj-icotyde-pill-drives-biologic-efficacy-psoriatic-arthritis-despite-high-dose-miss"),
         oc=("Met primary endpoint with the 200 mg dose; the 400 mg dose missed it", "reported")),  # red team 2027-01-02: 400 mg missed (Fierce Pharma). Review wording keeps sync_readout_outcomes.py from overwriting a split or not-met outcome
    dict(id="readout_abbv_2026-10-22-intrepid", t="ABBV", company="AbbVie", d="2026-10-22",
         name="lutikizumab Phase 3 INTREPID topline (hidradenitis suppurativa)", ta="Dermatology",
         program="lutikizumab", trial="INTREPID (Phase 3, NCT06468228)", nct="NCT06468228",
         indication="Moderate to severe hidradenitis suppurativa in adults and adolescents",
         url=U_INTR,
         head=("AbbVie Announces Topline Results from the Phase 3 INTREPID Trial Showing Lutikizumab Significantly "
               "Improved Signs and Symptoms of Disease in Patients with Hidradenitis Suppurativa"),
         lead="", quote="The study met its primary endpoint and 8 ranked secondary endpoints.",
         when="AbbVie release, “NORTH CHICAGO, Ill., Oct. 22, 2026 /PRNewswire/”, no time printed",
         oc=MET),
    dict(id="readout_abbv_2026-12-14-stepuphs", t="ABBV", company="AbbVie", d="2026-12-14",
         name="upadacitinib (RINVOQ) Phase 3 Step-Up HS Period 1 topline (hidradenitis suppurativa)",
         ta="Dermatology", program="upadacitinib (RINVOQ)", trial="Step-Up HS, Period 1 (Phase 3, NCT05889182)",
         nct="NCT05889182",
         indication=("Moderate to severe hidradenitis suppurativa after inadequate response or intolerance to "
                     "biologic therapy"),
         url=U_STEP,
         head=("AbbVie's Upadacitinib (RINVOQ®) Succeeds at Week 16 in Phase 3 Study of Patients with Moderate to "
               "Severe Hidradenitis Suppurativa Where Limited Treatment Options Exist"),
         lead="", quote="The study met its primary endpoint of HiSCR 50 at Week 16 and all ranked secondary endpoints",
         when="AbbVie release, “North Chicago, Ill., December 14, 2026 /PRNewswire/”, 08:30 ET",
         oc=MET),
    dict(id="readout_bmy_2026-10-12-aloftipf", t="BMY", company="Bristol-Myers Squibb Company", d="2026-10-12",
         name="admilparant Phase 3 ALOFT-IPF topline (idiopathic pulmonary fibrosis)", ta="Respiratory",
         program="admilparant", trial="ALOFT-IPF (pivotal Phase 3, NCT06003426)", nct="NCT06003426",
         indication="Idiopathic pulmonary fibrosis",
         url=U_ALOFT,
         head=("Bristol Myers Squibb Announces Phase 3 ALOFT-IPF Trial Evaluating Admilparant in Adults with Idiopathic "
               "Pulmonary Fibrosis Met Primary Endpoint"),
         lead="", quote="The trial met its primary endpoint at the 60 mg dose",
         when="Bristol Myers Squibb release, Business Wire, “PRINCETON, N.J.”, October 12, 2026, no time printed",
         tail=" Per the release, the result at the 120 mg dose was not statistically significant, so that dose did not meet the primary endpoint.",
         oc=("Met primary endpoint (60 mg dose)", "positive")),
    dict(id="readout_bmy_2026-11-25-poetyksle1", t="BMY", company="Bristol-Myers Squibb Company", d="2026-11-25",
         name="deucravacitinib (Sotyktu) Phase 3 POETYK SLE-1 topline (systemic lupus erythematosus)",
         ta="Immunology", program="deucravacitinib (Sotyktu)", trial="POETYK SLE-1 (Phase 3, NCT05617677)",
         nct="NCT05617677", indication="Systemic lupus erythematosus",
         url=U_SLE, head=H_SLE, lead="", quote="The POETYK SLE-1 trial met the primary endpoint",
         when=W_SLE,
         tail=" The same release reports POETYK SLE-2 (NCT05620407), whose primary endpoint was not met.",
         oc=MET),
    dict(id="readout_bmy_2026-11-25-poetyksle2", t="BMY", company="Bristol-Myers Squibb Company", d="2026-11-25",
         name="deucravacitinib (Sotyktu) Phase 3 POETYK SLE-2 topline (systemic lupus erythematosus)",
         ta="Immunology", program="deucravacitinib (Sotyktu)", trial="POETYK SLE-2 (Phase 3, NCT05620407)",
         nct="NCT05620407", indication="Systemic lupus erythematosus",
         url=U_SLE, head=H_SLE, lead="in POETYK SLE-2, ",
         quote="the primary endpoint was not met due to a higher placebo response than was seen in POETYK SLE-1.",
         when=W_SLE,
         tail=" The same release reports POETYK SLE-1 (NCT05617677) as meeting its primary endpoint.",
         oc=NOT_MET),
]

GUIDED = [
    dict(id="readout_abbv_2027-12-31-stepuphs", t="ABBV", company="AbbVie", d="2027-12-31", dp="year",
         name="upadacitinib (RINVOQ) Phase 3 Step-Up HS additional data (hidradenitis suppurativa)",
         ta="Dermatology", program="upadacitinib (RINVOQ)", trial="Step-Up HS (Phase 3, NCT05889182)",
         indication=("Moderate to severe hidradenitis suppurativa after inadequate response or intolerance to "
                     "biologic therapy"),
         url=U_STEP, filed="2026-12-14", window="2027", label="expected in 2027",
         quote=("Additional data from the study are expected in 2027 and may be used to support regulatory "
                "submissions for upadacitinib in hidradenitis suppurativa."),
         described="additional data"),
]


def review(f):
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    return (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
            f"{f['lead']}“{q}”{end}{f.get('tail', '')}")


RED = (f"{DAY}: found by an OMW pass over large drugmakers' own newsrooms (Oct 1 to Dec 31, 2026; they seldom file "
       "8-Ks for trial results); release read on the company's site or its wire copy and re-opened by a red-team "
       "pass: headline, quote, trial name, phase and NCT checked word for word; the release is the company's first "
       "report of the result (no earlier topline found); the ticker still trades (NYSE, not a target in "
       "acquisitions.json); no partner row for the trial.")


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0
    for f in NEW:
        rv = review(f)
        oc, outcome = f["oc"]
        dd = {"nct_id": None, "indication": f["indication"], "market_cap_usd": None, "program": f["program"],
              "trial": f["trial"], "source_url": f["url"], "source": "company release (company newsroom)",
              "readout_described": "topline / primary endpoint results", "review": rv,
              "reported_source_url": f["url"],
              "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own release of {f['d']} "
                                                        "reporting the readout"}],
              "ta_basis": f"indication named in company source: {f['indication']}", "red_team": RED}
        if f.get("nct"):
            dd["nct_stated"] = f["nct"]
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        blob = json.dumps(want, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, f["id"]
        cur = by.get(f["id"])
        if cur is None:
            rows.append(want)
            by[f["id"]] = want
            n += 1
            print(f"  {f['id']}: added (Reported {f['d']}, {oc})")
        elif cur != want:
            cur.clear()
            cur.update(want)
            n += 1
            print(f"  {f['id']}: updated")
        entry = {"id": f["id"], "t": f["t"], "drug": f["program"], "reported_date": f["d"], "outcome": outcome,
                 "summary": rv, "source_url": f["url"], "guided_window": "", "trial": f["trial"],
                 "indication": f["indication"],
                 "note": (f"OMW {DAY}: Oct-Dec 2026 result from a large drugmaker's own newsroom that the site never "
                          "listed; red-teamed against the primary release")}
        old = next((m for m in man["reported"] if m.get("id") == f["id"]), None)
        if old != entry:
            man["reported"] = [m for m in man["reported"] if m.get("id") != f["id"]] + [entry]
            n += 1
    for g in GUIDED:
        assert g["d"][:4] in g["quote"], g["id"]
        dd = {"nct_id": None, "indication": g["indication"], "market_cap_usd": None, "program": g["program"],
              "trial": g["trial"], "guided_precision": "year", "guided_window": g["window"],
              "guided_label": g["label"], "guided_form": "press release", "guided_filed": g["filed"],
              "guidance_text": g["quote"], "source_url": g["url"], "source": "company guidance (company release)",
              "readout_described": g["described"], "date_quote": g["quote"],
              "red_team": (f"{DAY}: window quoted word for word from AbbVie's release of {g['filed']} (re-opened by a "
                           "red-team pass); the Period 1 topline of the same release is row "
                           "readout_abbv_2026-12-14-stepuphs."),
              "date_history": [{"date": g["d"], "note": f"created {DAY} from the company's own statement (press "
                                                        f"release {g['filed']})"}],
              "ta_basis": f"indication named in company source: {g['indication']}", "listing": "NYSE: ABBV"}
        want = {"id": g["id"], "t": g["t"], "company": g["company"], "d": g["d"], "dp": g["dp"], "name": g["name"],
                "type": "Readout", "ta": g["ta"], "cap": "", "st": "Guided", "url": g["url"], "ua": UA, "_d": dd}
        cur = by.get(g["id"])
        if cur is None:
            rows.append(want)
            n += 1
            print(f"  {g['id']}: added (Guided {g['window']})")
        elif cur != want:
            cur.clear()
            cur.update(want)
            n += 1
            print(f"  {g['id']}: updated")
    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

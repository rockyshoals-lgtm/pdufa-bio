# -*- coding: utf-8 -*-
"""apply_0101e_decisions.py -- posts 28 FDA decisions of 2025 (24 approvals, 4 complete response letters) that the
decision archive (/decisions, from Jan 2025) never carried, each with its own /fda-decision page, its /decisions row
and a /corrections entry (approvals also an _fda_action_archive.json entry).

Found 2026-12-31 by the run-up study thread (runup_study_decision_sources.json): 28 run-up study rows dated 2025 had
no decision page. apply_0101a_decisions.py posted the 2026 ones; this posts the 2025 ones, the same way. Two pairs
of those rows are one FDA action each, announced for two US-traded companies. The archive gives each partner
ticker its own page for a shared FDA action (about 40 pairs, e.g. IRWD-2026-05-27 and ABBV-2026-05-27 for
Linzess, each with its own _fda_action_archive.json entry), so each ticker gets its own page here too:
  * Carvykti, Oct 10, 2025: one CBER supplement approval, STN 125746/249, addressed to Janssen Biotech, Inc.
    JNJ-2025-10-10 cites the FDA's notice (Legend's 6-K is not a JNJ filing); LEGN-2025-10-10 cites Legend Biotech's
    own Form 6-K of Oct 10, 2025 (CIK 1801198).
  * Linzess, Nov 4, 2025: one Drugs@FDA supplement, NDA 202811 S-022, applicant AbbVie. ABBV-2025-11-05 cites the FDA's
    notice; IRWD-2025-11-05 cites Ironwood's own third quarter 2025 results release (8-K Exhibit 99.1, Nov 10, 2025,
    CIK 1446847), the first Ironwood document found that states the approval, beside the FDA's notice (content
    current as of Nov 5, 2025), which dates the public day.
Each pair page names the other. The run-up guard's one-action rule keys on (ticker, application, action date), so two
tickers' rows of one action are allowed. No runup_* file is changed.

The four complete response letters (REGN-2025-04-29, JNJ-2025-08-01, REGN-2025-10-28, NVO-2025-11-05), held in the
first posting until David's yes to the test change, are posted here: tests/test_crl_company_announced.py's PINNED list
names their pages.

Each page is keyed on the same day as its run-up study row (the day the decision was public: the FDA's or the
sponsor's announcement, or the next trading day), the way the archive keys every page, and shows the FDA's own action
day beside it where an FDA record gives one. Drug and indication are written exactly as the study row carries them, so
the page and the study agree.

Every fact below was read at its source on 2027-01-01 Eastern (RULE 1: dates are calendar days as the sources print
them; Drugs@FDA and CBER action dates are the FDA's own, no time of day):
  * the FDA action day and application: Drugs@FDA through openFDA (_fda_approvals_months.json, the rebuild's copy);
    for CBER products the FDA's "2025 Biological License Application Supplement Noteworthy Approvals" page (Jivi,
    Spikevax) or the CBER approval letters themselves (Breyanzi and Abecma, Carvykti);
  * the announcement: the sponsor's own release or filing, or the FDA's own notice, each fetched and its quote checked.
  * Drug and indication of the two pair pages are the LEGN and IRWD run-up study rows', verbatim.
  * complete response letters: the FDA does not publish these letters' dates and none of the four is in openFDA's
    released-CRL file, so each page says "announced" on the company's date and quotes the company. Regeneron's two
    releases state the letter dates (April 23, 2025; "Yesterday" = October 27, 2025); the pages give those as
    Regeneron's account, not as an FDA record, and no _fda_action_archive.json entry is written for the four CRLs.

  SNY   Merilog        BLA 761325 ORIG   FDA 2025-02-14  FDA press announcement Feb 14, 2025 (first rapid-acting insulin biosimilar)
  ONC   Tevimbra       BLA 761380 ORIG   FDA 2025-03-03  BeiGene, Ltd. release Mar 4, 2025 6:00 AM ET (1L ESCC, PD-L1 >=1)
  MRK   Keytruda       BLA 125514 S-170  FDA 2025-03-19  FDA notice Mar 19, 2025 (traditional approval, 1L HER2+ gastric)
  BAYRY Vitrakvi       NDA 210861 S-012 / 211710 S-010 FDA 2025-04-09  Bayer release Apr 10, 2025 (full approval, NTRK)
  BMY   Camzyos        NDA 214998 S-010  FDA 2025-04-17  BMS release Apr 17, 2025 (label update, echo monitoring)
  REGN  Eylea HD PFS   CRL               letter Apr 23, 2025 (Regeneron)  Regeneron Q1 2025 release Apr 29, 2025 (8-K ex. 99.1)
  BAYRY Jivi           STN 125661/972    FDA 2025-05-14  Bayer release May 19, 2025 (ages 7 to under 12 added)
  BAYRY Nubeqa         NDA 212099 S-008  FDA 2025-06-03  Bayer release Jun 3, 2025 (mCSPC)
  ONC   Brukinsa tabs  NDA 218785 ORIG-1, ORIG-2 FDA 2025-06-10  BeOne release Jun 11, 2025 (tablet formulation)
  LLY   Amyvid         NDA 202008 S-046  FDA 2025-06-23  Lilly release Jun 25, 2025 (label update)
  BMY   Breyanzi/Abecma STN 125714/591 and 125736/488 FDA 2025-06-26  BMS release Jun 26, 2025 (REMS removed)
  LLY   Kisunla        BLA 761248 S-004  FDA 2025-07-01  Lilly release Jul 9, 2025 (new titration schedule)
  MRNA  Spikevax       STN 125752/276    FDA 2025-07-09  Moderna release Jul 10, 2025 (6 months to 11 years at increased risk)
  BAYRY Kerendia       NDA 215341 S-009  FDA 2025-07-11  Bayer release Jul 14, 2025 (HF with LVEF >=40%)
  GILD  Biktarvy       NDA 210251 S-023  FDA 2025-07-30  Gilead statement Jul 30, 2025 (new indication)
  NVO   Alhemo         BLA 761428 ORIG   FDA 2025-07-31  Novo Nordisk release Jul 31, 2025 (hemophilia A or B without inhibitors)
  NVS   Leqvio         NDA 214012 S-016  FDA 2025-07-31  Novartis release Jul 31, 2025 (label update, monotherapy)
  JNJ   Darzalex Faspro CRL              not dated        J&J release Aug 1, 2025 (CEPHEUS sBLA, facility inspections)
  REGN  Evkeeza        BLA 761181 S-002  FDA 2025-09-25  Regeneron release Sep 26, 2025 (children 1 to under 5)
  JNJ   Simponi        BLA 125289 S-157  FDA 2025-10-07  J&J release Oct 7, 2025 (pediatric UC, at least 15 kg)
  JNJ   Carvykti       STN 125746/249    FDA 2025-10-10  FDA notice Oct 10, 2025; Legend Biotech 6-K same day (label update)
  LEGN  Carvykti       STN 125746/249    FDA 2025-10-10  Legend Biotech Form 6-K Oct 10, 2025 (same FDA action as JNJ)
  REGN  Eylea HD PFS   CRL               letter Oct 27, 2025 (Regeneron)  Regeneron Q3 2025 release Oct 28, 2025 (8-K ex. 99.1)
  ABBV  Linzess        NDA 202811 S-022  FDA 2025-11-04  FDA notice, content current as of Nov 5, 2025 (pediatric IBS-C)
  IRWD  Linzess        NDA 202811 S-022  FDA 2025-11-04  Ironwood Q3 2025 release Nov 10, 2025 (8-K ex. 99.1); FDA notice Nov 5, 2025
  NVO   Wegovy PDS290  CRL               not dated        Novo Nordisk 9M 2025 report Nov 5, 2025 (SEC 6-K)
  JNJ   Darzalex Faspro BLA 761145 S-032 FDA 2025-11-19  FDA notice Nov 19, 2025 (traditional approval, AL amyloidosis)
  MNKD  Furoscix       NDA 209988 S-004  FDA 2025-12-22  MannKind release Dec 23, 2025 (pediatric patients 43 kg or more)

Page details: three CRL pages state "FDA decision date: not found in a public FDA record" and the announced day
(as RHHBY-2025-07-18 does); REGN-2025-04-29 shows Regeneron's stated letter date, April 23, 2025, beside its announced
day (as INCY-2026-03-06 shows Incyte's); BMY-2025-06-26 (two products) is listed in _decision_plural_subjects.json so its verbs
agree. rewrite_decision_snippets.py gains a short form for a company-dated CRL whose snippet ran over 160 characters.

Duplicates checked: no page of the same ticker within 45 days names the same drug and action (REGN-2025-04-21 is a
different EYLEA HD letter, the extended-dosing sBLA; JNJ-2025-11-07 is
DARZALEX FASPRO supplement 29, smoldering myeloma; IRWD-2026-05-27 is a later Linzess supplement, S-023, functional
constipation; LEGN had no 2025 decision page), and no dataset PDUFA row carries these decisions (the dataset holds no 2025 goal dates for them), so no
early or late margin is given. Built with no_prices (FMP over its allowance). Facts only; not investment advice.
Idempotent.

Red team fixes (2027-01-01 Eastern), each re-read at its source that day:
  * GILD-2025-07-30: the approval sentence, the /decisions row and a second quote carry the label's limit, in Gilead's
    words: "with no known or suspected resistance to the integrase strand inhibitor (INSTI) class, emtricitabine or
    tenofovir" (Gilead statement, Jul 30, 2025). The Indication line stays the study row's verbatim, because
    tests/test_runup_study_current.py requires the study row and the page to agree; widening the study row
    (runup_study_indications.json) is the study thread's.
  * MRK-2025-03-19: "locally advanced unresectable or metastatic", as the FDA's notice of Mar 19, 2025 has it; the
    FDA record is now the Mar 19, 2025 letter (appletter/2025/125514Orig1s170ltr.pdf, signed 03/19/2025), not the
    corrected letter of Apr 3, 2025 that the FDA filed under appletter/2026.
  * ONC-2025-03-04: the headline named "the BeiGene of March 4, 2025"; it now reads "the BeiGene, Ltd. release", the
    issuer the release itself names (Business Wire copy: "BeiGene, Ltd.", "a global oncology company that intends to
    change its name to BeOne Medicines Ltd.").
  * ONC-2025-06-11: cites the FDA approval package for NDA 218785 Original 1 and Original 2 (both letters, Jun 10,
    2025) in place of the Original 1 letter alone.
  * BMY-2025-06-26: the two CBER letters differ by one comma ("March 21, 2025 to" in Breyanzi's, "March 21, 2025, to"
    in Abecma's); each is quoted as written. h1 "FDA REMS removal" keeps the h1 under build_breadcrumbs' 110
    characters, so the breadcrumb names the page.
  * JNJ-2025-11-19: the FDA's notice names "Darzalex Faspro, Janssen Biotech Inc."; the words "a Johnson & Johnson
    company" were not the source's and are gone.
"""
import html
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
L25 = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/"
L26 = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
CBER25 = ("https://www.fda.gov/vaccines-blood-biologics/development-approval-process-cber/"
          "2025-biological-license-application-supplement-noteworthy-approvals")
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
TODAY = "2027-01-01"   # the Eastern day these fixes were made (RULE 1)
ME = "apply_0101e_decisions.py"


def long(d):
    return f"{MONTHS[int(d[5:7])]} {int(d[8:10])}, {d[:4]}"


def short(d):
    return f"{MONTHS[int(d[5:7])][:3]} {int(d[8:10])}, {d[:4]}"


# key = run-up study row (ticker, public day). drug / indication are the study row's, verbatim. oc: Approved | CRL.
D = [
    dict(t="SNY", day="2025-02-14", fda="2025-02-14", oc="Approved", company="Sanofi", cap="Large",
         drug="Merilog (insulin aspart-szjj)",
         indication="Improve glycemic control in adults and pediatric patients with diabetes mellitus",
         verb="approved", what="Merilog (insulin aspart-szjj) as a biosimilar to Novolog (insulin aspart), the first "
                              "rapid-acting insulin biosimilar",
         h1g="FDA approval as a biosimilar to Novolog", row="Merilog (insulin aspart-szjj), rapid-acting insulin biosimilar",
         record="BLA 761325 original application", letter=L25 + "761325Orig1s000ltr.pdf",
         src="https://www.fda.gov/news-events/press-announcements/fda-approves-first-rapid-acting-insulin-biosimilar-product-treatment-diabetes",
         label="FDA press announcement, February 14, 2025",
         quotes=["Today, the U.S. Food and Drug Administration approved Merilog (insulin-aspart-szjj) as biosimilar to "
                 "Novolog", "The FDA granted approval of Merilog to Sanofi-Aventis U.S. LLC."]),
    dict(t="ONC", day="2025-03-04", fda="2025-03-03", oc="Approved", company="BeOne Medicines", cap="Large",
         drug="Tevimbra (tislelizumab-jsgr)",
         indication="First-line unresectable or metastatic ESCC, PD-L1 >=1, with platinum chemotherapy",
         verb="approved", what="TEVIMBRA (tislelizumab-jsgr) with platinum-containing chemotherapy for the first-line "
                              "treatment of adults with unresectable or metastatic esophageal squamous cell carcinoma "
                              "whose tumors express PD-L1 (1 or more)",
         h1g="FDA approval in first-line esophageal squamous cell carcinoma",
         row="TEVIMBRA (tislelizumab-jsgr), first-line ESCC with chemotherapy",
         record="BLA 761380 original application, a new indication filed as its own BLA",
         letter=L25 + "761380Orig1s000ltr.pdf",
         src="https://ir.beonemedicines.com/news/tevimbra-approved-in-u-s-for-first-line-treatment-of-advanced-esophageal-squamous-cell-carcinoma-in-combination/8379a7c3-35ce-45af-82d3-164c64ecf37c",
         label="BeiGene, Ltd. release, March 4, 2025, 6:00 AM ET", head_name="BeiGene, Ltd. release",
         quotes=["has approved TEVIMBRA\u00ae (tislelizumab-jsgr), in combination with platinum-containing "
                 "chemotherapy"],
         extra="The release was issued by BeiGene, Ltd., which it describes as \u201ca global oncology company that "
               "intends to change its name to BeOne Medicines Ltd.\u201d"),
    dict(t="MRK", day="2025-03-19", fda="2025-03-19", oc="Approved", company="Merck & Co., Inc.", cap="Large",
         drug="Keytruda (pembrolizumab)",
         indication="First-line locally advanced unresectable or metastatic HER2-positive gastric or GEJ "
                    "adenocarcinoma, PD-L1 CPS >=1, with trastuzumab and chemotherapy",
         verb="granted", what="traditional approval to pembrolizumab (KEYTRUDA) with trastuzumab, fluoropyrimidine- "
                             "and platinum-containing chemotherapy for the first-line treatment of adults with locally "
                             "advanced unresectable or metastatic HER2-positive gastric or gastroesophageal junction "
                             "(GEJ) adenocarcinoma whose tumors express PD-L1 (CPS 1 or more)",
         h1g="FDA traditional approval in HER2-positive gastric cancer",
         row="KEYTRUDA (pembrolizumab), traditional approval in first-line HER2-positive gastric or GEJ cancer",
         record="BLA 125514 supplement 170", letter=L25 + "125514Orig1s170ltr.pdf",
         src="https://www.fda.gov/drugs/resources-information-approved-drugs/fda-approves-pembrolizumab-her2-positive-gastric-or-gastroesophageal-junction-adenocarcinoma",
         label="FDA, March 19, 2025",
         quotes=["On March 19, 2025, the Food and Drug Administration granted traditional approval to pembrolizumab"]),
    dict(t="BAYRY", day="2025-04-10", fda="2025-04-09", oc="Approved", company="Bayer", cap="Large",
         drug="Vitrakvi (larotrectinib)",
         indication="NTRK gene fusion-positive solid tumors, adult and pediatric (accelerated to regular approval)",
         verb="granted", what="full approval to VITRAKVI (larotrectinib) for adult and pediatric patients with NTRK "
                             "gene fusion-positive solid tumors, converting its accelerated approval",
         h1g="FDA full approval in NTRK fusion-positive solid tumors",
         row="VITRAKVI (larotrectinib), full approval in NTRK fusion-positive solid tumors",
         record="NDA 210861 supplement 12 and NDA 211710 supplement 10", letter=L25 + "210861Orig1s012ltr.pdf",
         src="https://www.bayer.com/en/us/news-stories/approval-of-vitrakvi", label="Bayer release, April 10, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has granted full approval for VITRAKVI\u00ae "
                 "(larotrectinib)"]),
    dict(t="BMY", day="2025-04-17", fda="2025-04-17", oc="Approved", company="Bristol-Myers Squibb Company",
         cap="Large", drug="Camzyos (mavacamten)",
         indication="Symptomatic NYHA class II-III obstructive hypertrophic cardiomyopathy in adults (use unchanged)",
         verb="approved", what="an update to the CAMZYOS (mavacamten) Prescribing Information that reduces required "
                              "echocardiogram monitoring for eligible patients in the maintenance phase",
         h1g="FDA label update on echo monitoring", row="CAMZYOS (mavacamten), label update reducing echo monitoring",
         record="NDA 214998 supplement 10", letter=L25 + "214998Orig1s010ltr.pdf",
         src="https://www.businesswire.com/news/home/20250417281835/en",
         label="Bristol Myers Squibb release, April 17, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has updated the U.S. Prescribing Information for "
                 "CAMZYOS\u00ae", "reduced frequency of required echo monitoring from once every 12 weeks to every "
                                  "6 months"]),
    dict(t="REGN", day="2025-04-29", oc="CRL", co_letter="2025-04-23", company="Regeneron Pharmaceuticals",
         cap="Large",
         drug="Eylea HD (aflibercept) 8 mg pre-filled syringe", indication="Prefilled syringe presentation; no new use",
         short="EYLEA HD pre-filled syringe", h1g="complete response letter for the pre-filled syringe",
         row="EYLEA HD (aflibercept) 8 mg pre-filled syringe",
         lead=("Regeneron announced on April 29, 2025 that the FDA had issued a complete response letter for the EYLEA "
               "HD (aflibercept) 8 mg pre-filled syringe; Regeneron dates the letter April 23, 2025"),
         src="https://www.sec.gov/Archives/edgar/data/872589/000180422025000020/exhibit991q12025.htm",
         label="Regeneron first quarter 2025 results release (SEC Form 8-K, Exhibit 99.1), April 29, 2025",
         quotes=["The FDA issued a Complete Response Letter (CRL) for the EYLEA HD pre-filled syringe on April 23, 2025.",
                 "believes the key outstanding issue relates to a question posed by the FDA to a third-party component "
                 "supplier."],
         extra="This is a different letter from the April 2025 EYLEA HD letter on extended dosing intervals."),
    dict(t="BAYRY", day="2025-05-19", fda="2025-05-14", oc="Approved", company="Bayer", cap="Large",
         drug="Jivi (antihemophilic factor, recombinant, PEGylated-aucl)", indication="Hemophilia A, 7 years and older",
         verb="approved", what="a revised Jivi indication that adds children 7 to under 12 years of age with hemophilia A",
         h1g="FDA approval for children 7 and older", row="Jivi (antihemophilic factor, PEGylated-aucl), ages 7 and older",
         record="STN 125661/972, a CBER supplement approval", letter=CBER25,
         letter_label="FDA CBER, 2025 noteworthy BLA supplement approvals",
         src="https://www.businesswire.com/news/home/20250519742201/en", label="Bayer release, May 19, 2025",
         quotes=["Bayer announced that the U.S. Food and Drug Administration (FDA) has approved Jivi\u00ae",
                 "for use in pediatric patients 7 years of age and older with hemophilia A"],
         extra="FDA CBER lists the supplement as: \u201cTo revise the indication to include pediatric patients 7 to "
               "<12 years of age.\u201d"),
    dict(t="BAYRY", day="2025-06-03", fda="2025-06-03", oc="Approved", company="Bayer", cap="Large",
         drug="Nubeqa (darolutamide)", indication="Metastatic castration-sensitive prostate cancer (mCSPC) in adults",
         verb="approved", what="NUBEQA (darolutamide) for metastatic castration-sensitive prostate cancer (mCSPC)",
         h1g="FDA approval in metastatic castration-sensitive prostate cancer",
         row="NUBEQA (darolutamide), metastatic castration-sensitive prostate cancer",
         record="NDA 212099 supplement 8", letter=L25 + "212099Orig1s008ltr.pdf",
         src="https://www.bayer.com/media/en-us/us-fda-approves-third-indication-of-bayer-blockbuster-nubeqa-darolutamide-for-patients-with-advanced-prostate-cancer/",
         label="Bayer release, June 3, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved its oral androgen receptor inhibitor (ARi) "
                 "Nubeqa\u2122 (darolutamide)",
                 "for use in patients with metastatic castration-sensitive prostate cancer (mCSPC)"]),
    dict(t="ONC", day="2025-06-11", fda="2025-06-10", oc="Approved", company="BeOne Medicines", cap="Large",
         drug="Brukinsa (zanubrutinib) tablets", indication="WM, CLL/SLL, MCL, MZL and FL (same as capsules)",
         verb="approved", what="a tablet formulation of BRUKINSA (zanubrutinib) for the indications the capsules "
                              "already held",
         h1g="FDA approval of the tablet formulation", row="BRUKINSA (zanubrutinib) tablets, new dosage form",
         record="NDA 218785 original applications 1 and 2, a new dosage form",
         letter="https://www.accessdata.fda.gov/drugsatfda_docs/nda/2026/218785Orig1s000,%20218785Orig2s000Approv.pdf",
         letter_label="FDA approval package, NDA 218785 Original 1 and Original 2",
         src="https://businesswire.com/news/home/20250611860939/en/U.S.-FDA-Approves-Tablet-Formulation-of-BeOnes-BRUKINSA-for-All-Approved-Indications",
         label="BeOne release, June 11, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved a new tablet formulation of BRUKINSA\u00ae "
                 "(zanubrutinib)"]),
    dict(t="LLY", day="2025-06-25", fda="2025-06-23", oc="Approved", company="Eli Lilly and Company", cap="Large",
         drug="Amyvid (florbetapir F 18)",
         indication="Amyloid PET imaging, including selection of patients indicated for amyloid beta-directed therapy",
         verb="approved", what="an Amyvid (florbetapir F 18) label update that adds the selection of patients for "
                              "amyloid beta-directed therapy",
         h1g="FDA label update", row="Amyvid (florbetapir F 18), label update for selecting patients for therapy",
         record="NDA 202008 supplement 46", letter=L25 + "202008Orig1s046ltr.pdf",
         src="https://investor.lilly.com/news-releases/news-release-details/fda-approves-updated-label-lillys-amyvid-florbetapir-f-18",
         label="Lilly release, June 25, 2025",
         quotes=["the U.S. FDA has approved a label update for Amyvid (florbetapir F 18 injection) for intravenous use"],
         extra="Drugs@FDA lists the applicant as Avid Radiopharmaceuticals."),
    dict(t="BMY", day="2025-06-26", fda="2025-06-26", oc="Approved", company="Bristol-Myers Squibb Company",
         cap="Large", drug="Breyanzi (lisocabtagene maraleucel) and Abecma (idecabtagene vicleucel)",
         indication="Large B-cell lymphoma and other lymphomas (Breyanzi); multiple myeloma (Abecma): REMS removed, "
                    "uses unchanged",
         verb="approved", what="label updates for Breyanzi and Abecma that remove their REMS programs and shorten "
                              "post-infusion driving and proximity restrictions",
         h1g="FDA REMS removal", row="Breyanzi and Abecma, label updates removing REMS",
         record="STN 125714/591 for Breyanzi and STN 125736/488 for Abecma, CBER supplement approvals",
         letter="https://www.fda.gov/media/187950/download", letter_label="FDA CBER approval letter (Breyanzi)",
         letter2="https://www.fda.gov/media/187332/download",
         src="https://www.businesswire.com/news/home/20250626606677/en",
         label="Bristol Myers Squibb release, June 26, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved label updates for both of its CAR T cell "
                 "therapies",
                 "reduce certain patient monitoring requirements and remove the Risk Evaluation and Mitigation Strategy "
                 "(REMS) programs"],
         extra="The CBER letters of June 26, 2025 read: \u201cWe have approved your request received March 21, 2025 "
               "to supplement your Biologics License Application (BLA)\u201d (Breyanzi) and \u201cWe have approved "
               "your request received March 21, 2025, to supplement your Biologics License Application (BLA)\u201d "
               "(Abecma)."),
    dict(t="LLY", day="2025-07-09", fda="2025-07-01", oc="Approved", company="Eli Lilly and Company", cap="Large",
         drug="Kisunla (donanemab-azbt)", indication="Early symptomatic Alzheimer's disease (existing use); new titration",
         verb="approved", what="a Kisunla (donanemab-azbt) label update with a new, more gradual titration dosing "
                              "schedule",
         h1g="FDA label update with new titration", row="Kisunla (donanemab-azbt), new titration dosing schedule",
         record="BLA 761248 supplement 4", letter=L25 + "761248Orig1s004ltr.pdf",
         src="https://www.prnewswire.com/news-releases/fda-approves-updated-label-for-lillys-kisunla-donanemab-azbt-with-new-dosing-in-early-symptomatic-alzheimers-disease-302500615.html",
         label="Lilly release, July 9, 2025",
         quotes=["has approved a label update with a new recommended titration dosing schedule for Kisunla "
                 "(donanemab-azbt)"]),
    dict(t="MRNA", day="2025-07-10", fda="2025-07-09", oc="Approved", company="Moderna, Inc.", cap="Large",
         drug="Spikevax (COVID-19 Vaccine, mRNA)", indication="Prevention of COVID-19, 6 months-11 years at increased risk",
         verb="approved", what="Moderna's supplemental Biologics License Application for Spikevax in children 6 months "
                              "through 11 years of age at increased risk for COVID-19",
         h1g="FDA approval for children at increased risk", row="Spikevax, children 6 months to 11 years at increased risk",
         record="STN 125752/276, a CBER supplement approval", letter=CBER25,
         letter_label="FDA CBER, 2025 noteworthy BLA supplement approvals",
         src="https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/moderna-receives-full-u.s.-fda-approval-for-covid-19-vaccine-spikevax-1047581",
         label="Moderna release, July 10, 2025, 8:00 AM ET",
         quotes=["has approved the supplemental Biologics License Application (sBLA) for Spikevax\u00ae",
                 "in children 6 months through 11 years of age who are at increased risk for COVID-19 disease"]),
    dict(t="BAYRY", day="2025-07-14", fda="2025-07-11", oc="Approved", company="Bayer", cap="Large",
         drug="Kerendia (finerenone)", indication="Heart failure with LVEF >=40% in adults",
         verb="approved", what="KERENDIA (finerenone) for adults with heart failure and a left ventricular ejection "
                              "fraction of 40% or more",
         h1g="FDA approval in heart failure", row="KERENDIA (finerenone), heart failure with LVEF of 40% or more",
         record="NDA 215341 supplement 9", letter=L25 + "215341Orig1s009ltr.pdf",
         src="https://www.bayer.com/media/en-us/us-fda-approves-finerenone-for-new-indication-in-patients-with-heart-failure-with-left-ventricular-ejection-fraction-of--40/",
         label="Bayer release, July 14, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved finerenone (Kerendia\u2122)",
                 "for the treatment of adult patients with heart failure (HF) and a left ventricular ejection fraction "
                 "(LVEF) of \u226540%"]),
    dict(t="GILD", day="2025-07-30", fda="2025-07-30", oc="Approved", company="Gilead Sciences, Inc.", cap="Large",
         drug="Biktarvy (bictegravir, emtricitabine, tenofovir alafenamide)",
         indication="HIV-1, treatment-experienced and not virologically suppressed",
         verb="approved", what="a new Biktarvy indication for people with HIV-1 who have taken antiretroviral treatment "
                              "before and are not virologically suppressed, with no known or suspected resistance to "
                              "the integrase strand inhibitor (INSTI) class, emtricitabine or tenofovir",
         h1g="FDA approval of a new indication",
         row="Biktarvy, HIV-1 treatment-experienced and not virologically suppressed, no known or suspected resistance",
         record="NDA 210251 supplement 23", letter=L25 + "210251Orig1s023ltr.pdf",
         src="https://www.gilead.com/company/company-statements/2025/us-fda-approves-new-biktarvy-indication-for-people-with-hiv-who-are-treatment-experienced-and-restarting-antiretroviral-treatment",
         label="Gilead statement, July 30, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has granted a new approval for a novel indication for "
                 "Biktarvy",
                 "who are not virologically suppressed, with no known or suspected resistance to the integrase strand "
                 "inhibitor (INSTI) class, emtricitabine or tenofovir."]),
    dict(t="NVO", day="2025-07-31", fda="2025-07-31", oc="Approved", company="Novo Nordisk A/S", cap="Large",
         drug="Alhemo (concizumab-mtci)", indication="Prophylaxis in hemophilia A or B without inhibitors, ages 12 and older",
         verb="approved", what="Alhemo (concizumab-mtci) as once-daily prophylaxis for adults and children 12 and "
                              "older with hemophilia A or B without inhibitors",
         h1g="FDA approval in hemophilia A or B without inhibitors",
         row="Alhemo (concizumab-mtci), hemophilia A or B without inhibitors",
         record="BLA 761428 original application, a new indication filed as its own BLA",
         letter=L25 + "761428Orig1s000ltr.pdf",
         src="https://www.prnewswire.com/news-releases/fda-approves-alhemo-as-once-daily-prophylactic-treatment-to-prevent-or-reduce-the-frequency-of-bleeding-episodes-for-adults-and-children-12-years-of-age-and-older-with-hemophilia-a-or-b-hahb-without-inhibitors-302519177.html",
         label="Novo Nordisk release, July 31, 2025",
         quotes=["the US Food and Drug Administration (FDA) approved Alhemo\u00ae (concizumab-mtci) injection as a "
                 "once-daily prophylaxis"]),
    dict(t="NVS", day="2025-07-31", fda="2025-07-31", oc="Approved", company="Novartis", cap="Large",
         drug="Leqvio (inclisiran)",
         indication="Adults with hypercholesterolemia, including HeFH, as adjunct to diet and exercise",
         verb="approved", what="a Leqvio (inclisiran) label update that allows its use as monotherapy with diet and "
                              "exercise",
         h1g="FDA label update for first-line use", row="Leqvio (inclisiran), label update for monotherapy",
         record="NDA 214012 supplement 16", letter=L25 + "214012Orig1s016ltr.pdf",
         src="https://www.novartis.com/us-en/news/media-releases/novartis-twice-yearly-leqvio-inclisiran-receives-fda-approval-new-indication-enabling-first-line-use",
         label="Novartis release, July 31, 2025",
         quotes=["the US Food and Drug Administration (FDA) has approved a label update for Leqvio\u00ae (inclisiran)",
                 "enabling its use as monotherapy along with diet and exercise"]),
    dict(t="JNJ", day="2025-08-01", oc="CRL", company="Johnson & Johnson", cap="Large",
         drug="Darzalex Faspro (daratumumab and hyaluronidase-fihj)",
         indication="Newly diagnosed multiple myeloma, transplant-ineligible (CEPHEUS)",
         short="DARZALEX FASPRO", h1g="complete response letter for newly diagnosed myeloma",
         row="DARZALEX FASPRO (daratumumab and hyaluronidase-fihj), CEPHEUS sBLA",
         lead=("Johnson & Johnson announced on August 1, 2025 that the FDA had issued a complete response letter for "
               "its supplemental BLA for DARZALEX FASPRO in a quadruplet regimen in newly diagnosed, "
               "transplant-ineligible multiple myeloma (Phase 3 CEPHEUS study)"),
         src="https://www.jnj.com/media-center/press-releases/update-on-u-s-regulatory-review-of-supplemental-biologics-license-application",
         label="Johnson & Johnson release, August 1, 2025",
         quotes=["The U.S. Food and Drug Administration (FDA) issued a Complete Response Letter (CRL) for the "
                 "supplemental Biologics License Application for DARZALEX FASPRO\u00ae",
                 "based on observations from facility inspections"],
         extra="The release does not give the date of the letter."),
    dict(t="REGN", day="2025-09-26", fda="2025-09-25", oc="Approved", company="Regeneron Pharmaceuticals", cap="Large",
         drug="Evkeeza (evinacumab-dgnb)", indication="Homozygous familial hypercholesterolemia, ages 1 and older",
         verb="approved", what="Evkeeza (evinacumab-dgnb) for children aged 1 to under 5 with homozygous familial "
                              "hypercholesterolemia, extending its use to ages 1 and older",
         h1g="FDA approval for children from age 1", row="Evkeeza (evinacumab-dgnb), HoFH from age 1",
         record="BLA 761181 supplement 2", letter=L25 + "761181Orig1s002ltr.pdf",
         src="https://investor.regeneron.com/news-releases/news-release-details/evkeezar-evinacumab-dgnb-angptl3-antibody-approved-us-children",
         label="Regeneron release, September 26, 2025, 7:00 AM ET",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved Evkeeza\u00ae (evinacumab-dgnb) ANGPTL3 "
                 "antibody"]),
    dict(t="JNJ", day="2025-10-07", fda="2025-10-07", oc="Approved", company="Johnson & Johnson", cap="Large",
         drug="Simponi (golimumab)",
         indication="Moderately to severely active ulcerative colitis, pediatric patients >=15 kg",
         verb="approved", what="SIMPONI (golimumab) for children with moderately to severely active ulcerative colitis "
                              "weighing at least 15 kg",
         h1g="FDA approval for pediatric ulcerative colitis", row="SIMPONI (golimumab), pediatric ulcerative colitis",
         record="BLA 125289 supplement 157", letter=L25 + "125289Orig1s157ltr.pdf",
         src="https://www.jnj.com/media-center/press-releases/u-s-fda-approves-simponi-golimumab-for-the-treatment-of-pediatric-ulcerative-colitis",
         label="Johnson & Johnson release, October 7, 2025",
         quotes=["Johnson & Johnson today announced that the U.S. Food and Drug Administration (FDA) has approved "
                 "SIMPONI\u00ae (golimumab)",
                 "for the treatment of children living with moderately to severely active ulcerative colitis (UC), "
                 "weighing at least 15 kg"],
         extra="Drugs@FDA lists the applicant as Centocor Ortho Biotech Inc."),
    dict(t="JNJ", day="2025-10-10", fda="2025-10-10", oc="Approved", company="Johnson & Johnson", cap="Large",
         drug="Carvykti (ciltacabtagene autoleucel)",
         indication="Relapsed or refractory multiple myeloma (label update, use unchanged)",
         verb="approved", what="a CARVYKTI (ciltacabtagene autoleucel) label update adding overall survival results "
                              "from CARTITUDE-4 and a boxed warning for immune effector cell-associated enterocolitis",
         h1g="FDA label update with CARTITUDE-4 survival data",
         row="CARVYKTI (ciltacabtagene autoleucel), label update with CARTITUDE-4 overall survival",
         record="STN 125746/249, a CBER supplement approval", letter="https://www.fda.gov/media/189221/download",
         letter_label="FDA CBER approval letter, October 10, 2025",
         src="https://www.fda.gov/vaccines-blood-biologics/safety-availability-biologics/fda-approves-labeling-changes-include-boxed-warning-immune-effector-cell-associated-enterocolitis",
         label="FDA notice, October 10, 2025",
         quotes=["FDA approves labeling changes that include a Boxed Warning for Immune Effector Cell-associated "
                 "Enterocolitis", "following treatment with Ciltacabtagene Autoleucel (CARVYKTI, Janssen Biotech, Inc.)"],
         extra=("The FDA's letter is addressed to Janssen Biotech, Inc., which holds the BLA; the notice also says the "
                "Clinical Studies section now carries overall survival data from CARTITUDE-4. Legend Biotech (LEGN) "
                "announced the label update in a Form 6-K the same day; its page for this FDA action is "
                "/fda-decision/LEGN-2025-10-10.")),
    dict(t="LEGN", day="2025-10-10", fda="2025-10-10", oc="Approved", company="Legend Biotech Corporation", cap="Mid",
         drug="Carvykti (ciltacabtagene autoleucel)",
         indication="Relapsed or refractory multiple myeloma (label update, use unchanged)",
         verb="approved", what="a CARVYKTI (ciltacabtagene autoleucel) label update adding overall survival results "
                              "from CARTITUDE-4 and a boxed warning for immune effector cell-associated enterocolitis",
         h1g="FDA label update with CARTITUDE-4 survival data",
         row="CARVYKTI (ciltacabtagene autoleucel), label update with CARTITUDE-4 overall survival",
         record="STN 125746/249, a CBER supplement approval", letter="https://www.fda.gov/media/189221/download",
         letter_label="FDA CBER approval letter, October 10, 2025",
         src="https://www.sec.gov/Archives/edgar/data/1801198/000117184325006414/f6k_101025.htm",
         label="Legend Biotech Form 6-K, October 10, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved a label update for CARVYKTI",
                 "immune effector cell-associated enterocolitis (IEC-EC) has been added to Boxed Warnings"],
         extra=("The FDA's letter is addressed to Janssen Biotech, Inc., a Johnson & Johnson company, which holds the "
                "BLA. Johnson & Johnson's page for this FDA action is /fda-decision/JNJ-2025-10-10.")),
    dict(t="REGN", day="2025-10-28", oc="CRL", company="Regeneron Pharmaceuticals", cap="Large",
         drug="Eylea HD (aflibercept) 8 mg pre-filled syringe", indication="Prefilled syringe presentation; no new use",
         short="EYLEA HD pre-filled syringe", h1g="second complete response letter for the pre-filled syringe",
         row="EYLEA HD (aflibercept) 8 mg pre-filled syringe",
         lead=("Regeneron announced on October 28, 2025 that the FDA had issued a second complete response letter for "
               "the EYLEA HD (aflibercept) 8 mg pre-filled syringe supplemental BLA the day before, October 27, 2025 by "
               "Regeneron's account"),
         src="https://www.sec.gov/Archives/edgar/data/872589/000087258925000026/exhibit991q32025.htm",
         label="Regeneron third quarter 2025 results release (SEC Form 8-K, Exhibit 99.1), October 28, 2025",
         quotes=["Yesterday, the FDA issued a Complete Response Letter (CRL) for the pre-filled syringe supplemental BLA "
                 "(sBLA).",
                 "The sole approvability issue cited in the CRL relates to unresolved inspection findings at Catalent."],
         extra="The first letter on the pre-filled syringe was announced April 29, 2025 (see /fda-decision/REGN-2025-04-29)."),
    dict(t="ABBV", day="2025-11-05", fda="2025-11-04", oc="Approved", company="AbbVie", cap="Large",
         drug="Linzess (linaclotide)", indication="IBS with constipation, pediatric patients 7 years and older",
         verb="approved", what="LINZESS (linaclotide) capsules for irritable bowel syndrome with constipation (IBS-C) in "
                              "pediatric patients 7 years and older",
         h1g="FDA approval for pediatric IBS-C", row="LINZESS (linaclotide), pediatric IBS-C, ages 7 and older",
         record="NDA 202811 supplement 22", letter=L25 + "202811Orig1s022ltr.pdf",
         src="https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-1st-drug-children-7-years-and-older-irritable-bowel-syndrome-constipation",
         label="FDA notice of the November 4, 2025 approval",
         ann_note="The FDA's notice of the approval is marked content current as of November 5, 2025.",
         quotes=["has approved Linzess (linaclotide) capsules for pediatric patients 7 years and older"],
         extra="Drugs@FDA lists the applicant as AbbVie. Ironwood Pharmaceuticals (IRWD) says it \u201ccollaborates "
               "with AbbVie on the development and commercialization of linaclotide in North America\u201d (Ironwood "
               "third quarter 2025 results, November 10, 2025); its page for this FDA action is "
               "/fda-decision/IRWD-2025-11-05."),
    dict(t="IRWD", day="2025-11-05", fda="2025-11-04", oc="Approved", company="Ironwood Pharmaceuticals", cap="Small",
         drug="Linzess (linaclotide)", indication="IBS with constipation, pediatric patients 7 years and older",
         verb="approved", what="LINZESS (linaclotide) capsules for irritable bowel syndrome with constipation (IBS-C) in "
                              "pediatric patients 7 years and older",
         h1g="FDA approval for pediatric IBS-C", row="LINZESS (linaclotide), pediatric IBS-C, ages 7 and older",
         record="NDA 202811 supplement 22", letter=L25 + "202811Orig1s022ltr.pdf",
         src="https://www.sec.gov/Archives/edgar/data/1446847/000110465925108806/tm2530577d1_ex99-1.htm",
         label="Ironwood third quarter 2025 results release (SEC Form 8-K, Exhibit 99.1), November 10, 2025",
         ann_note="The FDA's notice of the approval is marked content current as of November 5, 2025.",
         ann_src="https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-1st-drug-children-7-years-and-older-irritable-bowel-syndrome-constipation",
         ann_label="FDA notice of the November 4, 2025 approval",
         ann_quote="has approved Linzess (linaclotide) capsules for pediatric patients 7 years and older",
         quotes=["In November, the FDA approved LINZESS for the treatment of irritable bowel syndrome with constipation "
                 "(IBS-C) in patients aged 7 years of age and older.",
                 "Ironwood collaborates with AbbVie on the development and commercialization of linaclotide in North "
                 "America."],
         extra="Drugs@FDA lists the applicant as AbbVie. AbbVie's page for this FDA action is /fda-decision/ABBV-2025-11-05."),
    dict(t="NVO", day="2025-11-05", oc="CRL", company="Novo Nordisk A/S", cap="Large",
         drug="Wegovy (semaglutide 2.4 mg), multi-dose pen", indication="Multi-dose pen presentation; no new use",
         short="Wegovy multi-dose pen", h1g="complete response letter for the multi-dose PDS290 pen",
         row="Wegovy (semaglutide 2.4 mg), multi-dose PDS290 pen",
         lead=("Novo Nordisk announced on November 5, 2025 that the FDA had issued a complete response letter on its "
               "submission of Wegovy (semaglutide 2.4 mg) in the multi-dose PDS290 pen"),
         src="https://www.sec.gov/Archives/edgar/data/353278/000035327825000005/caq32025.htm",
         label="Novo Nordisk financial report for January to September 2025 (SEC Form 6-K), November 5, 2025",
         quotes=["Novo Nordisk received Complete Response Letter in the US related to PDS290 device variant for Wegovy",
                 "The US FDA has issued a Complete Response Letter (CRL) regarding Novo Nordisk\u2019s submission of "
                 "Wegovy"],
         extra="The report does not give the date of the letter."),
    dict(t="JNJ", day="2025-11-19", fda="2025-11-19", oc="Approved", company="Johnson & Johnson", cap="Large",
         drug="Darzalex Faspro (daratumumab and hyaluronidase-fihj)",
         indication="Adults with newly diagnosed light chain (AL) amyloidosis",
         verb="granted", what="traditional approval to daratumumab and hyaluronidase-fihj (DARZALEX FASPRO) with "
                             "bortezomib, cyclophosphamide and dexamethasone for adults with newly diagnosed light chain "
                             "(AL) amyloidosis",
         h1g="FDA traditional approval in AL amyloidosis",
         row="DARZALEX FASPRO (daratumumab and hyaluronidase-fihj), traditional approval in AL amyloidosis",
         record="BLA 761145 supplement 32", letter=L25 + "761145Orig1s032ltr.pdf",
         src="https://www.fda.gov/drugs/resources-information-approved-drugs/fda-grants-traditional-approval-daratumumab-and-hyaluronidase-fihj-newly-diagnosed-light-chain",
         label="FDA, November 19, 2025",
         quotes=["the Food and Drug Administration granted traditional approval to daratumumab and hyaluronidase-fihj"],
         extra="The FDA's notice names the product as \u201cDarzalex Faspro, Janssen Biotech Inc.\u201d"),
    dict(t="MNKD", day="2025-12-23", fda="2025-12-22", oc="Approved", company="MannKind Corporation", cap="Small",
         drug="Furoscix (furosemide injection)",
         indication="Edema in chronic heart failure or CKD, pediatric patients >=43 kg",
         verb="approved", what="a supplemental New Drug Application expanding FUROSCIX to pediatric patients weighing "
                              "43 kg or more",
         h1g="FDA approval for pediatric patients 43 kg or more", row="FUROSCIX (furosemide), pediatric patients 43 kg or more",
         record="NDA 209988 supplement 4", letter=L25 + "209988Orig1s004ltr.pdf",
         src="https://www.globenewswire.com/news-release/2025/12/23/3209855/29517/en/p.html",
         label="MannKind release, December 23, 2025, 8:05 AM ET",
         quotes=["The U.S. Food and Drug Administration (FDA) has approved a supplemental New Drug Application (sNDA) "
                 "for FUROSCIX\u00ae"],
         extra=("Drugs@FDA lists the applicant as scPharmaceuticals; MannKind's release says \u201cFUROSCIX is a "
                "registered trademark of scPharmaceuticals, a wholly owned subsidiary of MannKind Corporation.\u201d")),
]

def quotes(e):
    e_ = html.escape
    return " ".join(f"&ldquo;{e_(x)}&rdquo;" + ("" if x.endswith(".") else ".") for x in e["quotes"])


def spec(e):
    e_ = html.escape
    day = e["day"]
    src_a = f"<a href=\"{e['src']}\" {A}>{e_(e['label'])}</a>"
    tail = (" No PDUFA goal date for this application was on pdufa.bio's calendar, so no early or late margin is "
            "given. This decision was added to the decision archive after the fact (see "
            "<a href=\"/corrections\">corrections</a>).")
    if e["oc"] == "CRL":
        head = f"{e['lead']}."
        note = f"{e_(e['lead'])}. {src_a}: {quotes(e)}"
        if e.get("extra"):
            note += " " + e_(e["extra"])
        note += (" The FDA does not publish the dates of complete response letters, and no FDA record of this letter "
                 "was found, " + ("so the letter date shown is the company's own and the page is keyed on the day it "
                                  "was announced." if e.get("co_letter") else
                                  "so the page is dated by the company's announcement.") + tail)
        return {"ticker": e["t"], "date": day, "fda_action_date": e.get("co_letter"), "outcome": "CRL",
                "no_prices": True, "drug": e_(e["drug"]),
                "indication": e_(e["indication"]), "company": e_(e["company"]), "cap": e["cap"],
                "headline": e_(head),
                "h1": f'{e_(e["drug"])} <span class="g">{e_(e["h1g"])}</span>: announced {short(day)}',
                "pdufa_note": note, "source": e["src"], "source_label": e_(e["label"])}
    fda = e["fda"]
    lead = f"The FDA {e['verb']} {e['what']} on {long(fda)}"
    if e.get("ann_note"):
        head = f"{lead}. {e['ann_note']}"
    elif day != fda:
        name = e.get("head_name") or e["label"].split(",")[0].split(" (")[0]
        head = f"{lead}; the {name} of {long(day)} announced it."
    else:
        head = f"{lead}."
    lt = e.get("letter_label") or "Drugs@FDA"
    note = (f"{e_(lead)} ({e_(e['record'])}, FDA action date {long(fda)}: <a href=\"{e['letter']}\" {A}>{e_(lt)}</a>"
            + (f"; <a href=\"{e['letter2']}\" {A}>FDA CBER approval letter (Abecma)</a>" if e.get("letter2") else "")
            + f"). {src_a}: {quotes(e)}")
    if e.get("ann_src"):
        note += f" <a href=\"{e['ann_src']}\" {A}>{e_(e['ann_label'])}</a>: &ldquo;{e_(e['ann_quote'])}&rdquo;."
    if e.get("extra"):
        note += " " + e_(e["extra"])
    note += tail
    return {"ticker": e["t"], "date": day, "fda_action_date": fda if fda != day else None, "outcome": "Approved",
            "no_prices": True, "drug": e_(e["drug"]), "indication": e_(e["indication"]),
            "company": e_(e["company"]), "cap": e["cap"], "headline": e_(head),
            "h1": f'{e_(e["drug"])} <span class="g">{e_(e["h1g"])}</span>: {short(fda)}',
            "pdufa_note": note, "source": e["src"], "source_label": e_(e["label"])}


def main():
    import build_decision_page as bdp
    px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
    assert len({(e["t"], e["day"]) for e in D}) == len(D) == 28
    specs = []
    for e in D:
        s = spec(e)
        if not s.get("fda_action_date"):
            s.pop("fda_action_date", None)
        specs.append(s)
        slug = f"{e['t']}-{e['day']}"
        if not os.path.exists(os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")):
            bdp.build(s, px)
        else:
            print(f"  = /fda-decision/{slug}: page exists")
    io.open(os.path.join(HERE, "decision_pages_0101e_missed_2025.json"), "w", encoding="utf-8").write(
        json.dumps(specs, indent=1, ensure_ascii=False) + "\n")

    # A CRL page states that no public FDA record dates the letter, and the company's announcement day, the way the
    # archive's other company-announced CRLs do (RHHBY-2025-07-18); build_decision_page writes the day as the FDA's.
    # A letter the company's own filing dates (REGN-2025-04-29: "on April 23, 2025") is shown with that date beside the
    # announcement day, as INCY-2026-03-06 shows Incyte's 8-K date (crl_company_announced.json carries it too).
    for e in D:
        if e["oc"] != "CRL" or e.get("co_letter"):
            continue
        p = os.path.join(HERE, "pdufa_site_src", "fda-decision", f"{e['t']}-{e['day']}", "index.html")
        doc = io.open(p, encoding="utf-8").read()
        old = f'<div class="kv"><span>FDA decision date</span><b>{e["day"]}</b></div>'
        new = ('<div class="kv"><span>FDA decision date</span><b>not found in a public FDA record</b></div>'
               f'<div class="kv"><span>Announced</span><b>{e["day"]}</b></div>')
        if old in doc:
            io.open(p, "w", encoding="utf-8").write(doc.replace(old, new, 1))
            print(f"  /fda-decision/{e['t']}-{e['day']}: FDA decision date not found in a public FDA record; announced")

    # BMY-2025-06-26 records two products' approvals (Breyanzi and Abecma): the verbs agree (fix_plural_decision_subjects)
    ppath = os.path.join(HERE, "_decision_plural_subjects.json")
    plural = json.load(io.open(ppath, encoding="utf-8"))
    if "BMY-2025-06-26" not in plural:
        plural["BMY-2025-06-26"] = "Breyanzi (lisocabtagene maraleucel) and Abecma (idecabtagene vicleucel)"
        io.open(ppath, "w", encoding="utf-8").write(json.dumps(plural, indent=1, ensure_ascii=False) + "\n")
        print("  _decision_plural_subjects.json: BMY-2025-06-26 added")

    # /decisions rows, into the 2025 block (fix_decisions_order.py sorts each year block and recounts it)
    dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
    dh = io.open(dpath, encoding="utf-8").read()
    added = 0
    for e in D:
        slug = f"{e['t']}-{e['day']}"
        if f'href="/fda-decision/{slug}"' in dh:
            # a row already posted is kept in step with the spec's row text (GILD-2025-07-30, red team 2027-01-01)
            m = re.search(r'(<a class="row" href="/fda-decision/' + re.escape(slug)
                          + r'">.*?<div class="d"><span class="(?:ok|bad)">(?:Approved|CRL)</span>: )(.*?)(</div></a>)', dh)
            if m and m.group(2) != html.escape(e["row"]):
                dh = dh[:m.start(2)] + html.escape(e["row"]) + dh[m.end(2):]
                added += 1
            continue
        if e["oc"] == "CRL":
            row = (f'<a class="row" href="/fda-decision/{slug}"><div class="t">{e["t"]} &middot; {e["day"]} '
                   f'<span class="bad">&#10007;</span></div><div class="d"><span class="bad">CRL</span>: '
                   f'{html.escape(e["row"])}</div></a>')
        else:
            row = (f'<a class="row" href="/fda-decision/{slug}"><div class="t">{e["t"]} &middot; {e["day"]} '
                   f'<span class="ok">&#10003;</span></div><div class="d"><span class="ok">Approved</span>: '
                   f'{html.escape(e["row"])}</div></a>')
        i = dh.find('<div class="mhead">2025 &middot; ')
        assert i > 0, "2025 block missing"
        j = dh.index('<div class="grid">', i) + len('<div class="grid">')
        dh = dh[:j] + row + dh[j:]
        added += 1
    if added:
        io.open(dpath, "w", encoding="utf-8").write(dh)
        subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
        print(f"  /decisions: {added} rows added or brought in step")

    # The FDA's own action day for each approval page, as the archive records it (sync_archive_fda_dates.py keeps an
    # entry that carries a date and a basis). CRLs get none: no FDA record dates them.
    apath = os.path.join(HERE, "_fda_action_archive.json")
    arch = json.load(io.open(apath, encoding="utf-8"))
    na = 0
    for e in D:
        if e["oc"] != "Approved":
            continue
        slug = f"{e['t']}-{e['day']}"
        cur = arch.get(slug) or {}
        if (cur.get("date") == e["fda"] and cur.get("basis") and cur.get("source_url") == e["letter"]
                and cur.get("name") == e["drug"] and cur.get("record") == e["record"]):
            continue
        cber = "CBER" in e["record"]
        arch[slug] = {"basis": ("OMW 2027-01-01: " + ("FDA CBER record read" if cber else "Drugs@FDA record read")
                                + f" ({ME})"),
                      "checked": TODAY, "date": e["fda"], "name": e["drug"], "oc": "Approved",
                      "record": e["record"], "source_url": e["letter"]}
        na += 1
    if na:
        io.open(apath, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False) + "\n")
        print(f"  _fda_action_archive.json: {na} FDA action days recorded")

    cpath = os.path.join(HERE, "_corrections.json")
    craw = io.open(cpath, encoding="utf-8").read()
    cor = json.loads(craw)
    n = 0
    for e in D:
        page = f"/fda-decision/{e['t']}-{e['day']}"
        brand = e["drug"].split(" (")[0]
        if e["oc"] == "CRL":
            was = (f"The decision archive (/decisions, from January 2025) had no entry for the complete response letter "
                   f"for {e['short']} ({e['company']}) announced {long(e['day'])}, so /decisions and the 2025 counts "
                   f"left it out.")
            now = (f"Added: {e['lead']}; {e['label']}. The decision has its own page at {page} and a row on /decisions.")
            source = f"{e['label']}: {e['src']}"
        else:
            was = (f"The decision archive (/decisions, from January 2025) had no entry for the FDA's {long(e['fda'])} "
                   f"approval of {brand} ({e['company']}), so /decisions and the 2025 counts left it out.")
            now = (f"Added: the FDA {e['verb']} {e['what']} on {long(e['fda'])} ({e['record']}); {e['label']}. "
                   f"The decision has its own page at {page} and a row on /decisions.")
            source = (f"{e.get('letter_label') or 'Drugs@FDA'}: {e['letter']}"
                      + (f"; FDA CBER approval letter (Abecma): {e['letter2']}" if e.get("letter2") else "")
                      + f"; {e['label']}: {e['src']}"
                      + (f"; {e['ann_label']}: {e['ann_src']}" if e.get("ann_src") else ""))
        new = {"date": TODAY, "page": page, "was": was, "now": now, "source": source}
        old = [x for x in cor["entries"] if x.get("page") == page and "decision archive" in x.get("was", "")]
        if old:
            # this round's own entry (dated TODAY, not yet live) is kept in step with the page's wording
            if old[0].get("date") == TODAY and old[0] != new:
                old[0].update(new)
                n += 1
            continue
        cor["entries"].append(new)
        n += 1
    if n:
        io.open(cpath, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        print(f"  /corrections: {n} entries added or brought in step, dated {TODAY}")
    print(f"  {len(D)} decisions checked")


if __name__ == "__main__":
    main()

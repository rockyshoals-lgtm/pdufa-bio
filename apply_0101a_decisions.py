# -*- coding: utf-8 -*-
"""apply_0101a_decisions.py -- posts 23 FDA approvals of 2026 that the decision archive (/decisions, from Jan 2025)
never carried, each with its own /fda-decision page, its /decisions row and a /corrections entry.

Found 2026-12-31 by the run-up study thread (runup_study_decision_sources.json): matching Drugs@FDA's 2025-2026
approvals and CBER's approval list against the study turned up FDA decisions of US-traded companies that the site has
no decision page for. 51 of them are in the study today; the 23 dated 2026 are posted here. The 28 dated 2025 are
listed in the OMW notes (r0101/moat.md) for a later pass.

Each page is keyed on the same day as its run-up study row (the day the approval was public: the FDA's or the
sponsor's announcement, or the next trading day), the way the archive keys every page, and shows the FDA's own action
day beside it. Drug and indication are written exactly as the study row carries them, so the page and the study agree.

Every fact below was read at its source on 2026-12-31 Eastern (RULE 1: dates are calendar days as the sources print
them; Drugs@FDA action dates are the FDA's own, no time of day):
  * the FDA action day and application: Drugs@FDA through openFDA (_fda_approvals_months.json, the rebuild's copy),
    and for Tecartus (a CBER product) the FDA's "2026 Biological License Application Supplement Noteworthy Approvals"
    page (approval date 04/01/2026);
  * the announcement: the sponsor's own release or the FDA's own notice, each fetched and its quote checked.

  OGN   Nexplanon     NDA 021529 S-027  FDA 2026-01-16  Organon release Jan 16, 2026 (five-year duration of use)
  MNKD  Afrezza       NDA 022472 S-027  FDA 2026-01-23  MannKind release Jan 26, 2026 (starting mealtime dose)
  GSK   Wellcovorin   NDA 018342 S-015  FDA 2026-03-09  FDA bulletin Mar 10, 2026 (cerebral folate deficiency)
  VRTX  Alyftrek      NDA 218730 S-001  FDA 2026-03-27  Vertex release Apr 1, 2026 (ages 6 and older, more variants)
  GILD  Tecartus      BLA (CBER)        FDA 2026-04-01  Gilead statement Apr 2, 2026 (traditional approval, R/R MCL)
  RHHBY Vabysmo       BLA 761235 S-008  FDA 2026-04-09  Genentech statement Apr 9, 2026 (RVO beyond six months)
  JNJ   Caplyta       NDA 209500 S-017  FDA 2026-04-24  J&J release Apr 27, 2026 (relapse data, schizophrenia)
  RHHBY Ocrevus       BLA 761053 S-038  FDA 2026-05-08  Genentech statement May 8, 2026 (pediatric RRMS)
  OTSKY Inqovi        NDA 212576 S-008  FDA 2026-05-13  Taiho Oncology release May 13, 2026 (AML, with venetoclax)
  AZN   Fasenra       BLA 761070 S-023  FDA 2026-05-13  AstraZeneca US article May 14, 2026 (HES, 12 and older)
  RHHBY Tecentriq     BLA 761034 S-061  FDA 2026-05-15  Genentech release May 15, 2026 (adjuvant ctDNA+ MIBC)
  SNY   Tzield        BLA 761183 S-010  FDA 2026-06-12  Sanofi release Jun 12, 2026 (accelerated, ages 8 to 17)
  AMPH  Rextovy       NDA 208969 S-002  FDA 2026-06-16  FDA press announcement Jun 16, 2026 (nonprescription)
  SNY   Sarclisa Escena BLA 761445 ORIG FDA 2026-07-09  Sanofi release Jul 10, 2026 (subcutaneous, multiple myeloma)
  LLY   Retevmo       NDA 213246 S-017 / 218160 S-007 FDA 2026-07-14  FDA notice Jul 14, 2026 (traditional approval)
  NVS   Fabhalta      NDA 218276 S-007  FDA 2026-07-16  Novartis release Jul 16, 2026 (traditional approval, IgAN)
  RDY   Zimrixby      BLA 761376 ORIG   FDA 2026-07-31  Dr. Reddy's release Aug 1, 2026 (SEC exhibit 99.1)
  JNJ   Imaavy        BLA 761430 S-002  FDA 2026-08-24  J&J release Aug 24, 2026 (wAIHA)
  GSK   Tivicay PD    NDA 213983 S-007 / 204790 S-034 FDA 2026-08-25  FDA notice Aug 25, 2026 (newborns, ViiV)
  ONC   Tevimbra      BLA 761232 S-018  FDA 2026-08-25  BeOne release Aug 25, 2026 (1L HER2+ GEA, zanidatamab)
  JNJ   Stelara       BLA 761044 S-021  FDA 2026-08-28  FDA notice Aug 28, 2026 (pediatric UC, 2 and older)
  MRK   Keytruda      BLA 125514 S-191  FDA 2026-10-16  FDA notice (traditional approval, TMB-H solid tumors)
  ABBV  Skyrizi       BLA 761105 S-053  FDA 2026-10-23  AbbVie release Oct 23, 2026 (subcutaneous induction, CD)

Duplicates checked: no page of the same ticker within 30 days names the same drug, and no dataset PDUFA row carries
these decisions. None had a PDUFA goal date on the site, so no dataset row is added (no goal to source) and no early
or late margin is given. Built with no_prices (FMP over its allowance). Facts only; not investment advice. Idempotent.
"""
import html
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
DFA = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
ME = "apply_0101a_decisions.py"


def long(d):
    return f"{MONTHS[int(d[5:7])]} {int(d[8:10])}, {d[:4]}"


def short(d):
    return f"{MONTHS[int(d[5:7])][:3]} {int(d[8:10])}, {d[:4]}"


# key = run-up study row (ticker, public day). drug / indication are the study row's, verbatim.
D = [
    dict(t="OGN", day="2026-01-16", fda="2026-01-16", company="Organon", cap="Mid",
         drug="Nexplanon (etonogestrel implant)", indication="Prevention of pregnancy, up to 5 years",
         what="a supplemental New Drug Application extending NEXPLANON's duration of use to up to five years",
         h1g="FDA approval of five-year use", row="NEXPLANON (etonogestrel implant), use up to five years",
         record="NDA 021529 supplement 27", letter=DFA + "021529Orig1s027ltr.pdf",
         src="https://www.organon.com/news/organon-announces-us-food-and-drug-administration-approval-of-supplemental-new-drug-application-extending-duration-of-use-of-nexplanon-etonogestrel-implant-68-mg-radiopaque/",
         label="Organon release, January 16, 2026",
         quotes=["has approved a supplemental New Drug Application (sNDA)",
                 "The sNDA extends the duration of use of NEXPLANON for up to five years"]),
    dict(t="MNKD", day="2026-01-26", fda="2026-01-23", company="MannKind Corporation", cap="Small",
         drug="Afrezza (insulin human) inhalation powder", indication="Diabetes (existing use), starting mealtime dosage",
         what="an update to Afrezza's Prescribing Information on the starting mealtime dose for adults switching from "
              "subcutaneous mealtime insulin",
         h1g="FDA label update on starting dose", row="Afrezza (insulin human), starting-dose label update",
         record="NDA 022472 supplement 27", letter=DFA + "022472Orig1s027ltr.pdf",
         src="https://investors.mannkindcorp.com/node/21056", label="MannKind release, January 26, 2026",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved an update to the Prescribing Information for "
                 "Afrezza\u00ae"]),
    dict(t="GSK", day="2026-03-10", fda="2026-03-09", company="GSK plc", cap="Large",
         drug="Wellcovorin (leucovorin calcium)",
         indication="Cerebral folate transport deficiency with confirmed FOLR1 variant",
         what="expanded use of Wellcovorin (leucovorin calcium) tablets for cerebral folate deficiency in adult and "
              "pediatric patients with a confirmed folate receptor 1 (FOLR1) gene variant",
         h1g="FDA approval for cerebral folate deficiency", row="Wellcovorin (leucovorin calcium), cerebral folate deficiency",
         record="NDA 018342 supplement 15", letter=DFA + "018342Orig1s015ltr.pdf",
         src="https://content.govdelivery.com/accounts/USFDA/bulletins/40d8840", label="FDA bulletin, March 10, 2026",
         quotes=["approved expanded use of Wellcovorin (leucovorin calcium) tablets for the treatment of cerebral folate "
                 "deficiency"]),
    dict(t="VRTX", day="2026-04-01", fda="2026-03-27", company="Vertex", cap="Large",
         drug="Alyftrek (vanzacaftor, tezacaftor, and deutivacaftor)",
         indication="Cystic fibrosis, age 6 and older with a clinical diagnosis of CF and qualifying CFTR variants",
         what="expanded use of ALYFTREK in people with cystic fibrosis ages 6 and older with a qualifying CFTR variant",
         h1g="FDA approval of expanded use", row="ALYFTREK (vanzacaftor/tezacaftor/deutivacaftor), expanded CFTR variants",
         record="NDA 218730 supplement 1", letter=DFA + "218730Orig1s001ltr.pdf",
         src="https://investors.vrtx.com/news-releases/news-release-details/vertex-announces-us-fda-approval-label-extensions-alyftrekr-and",
         label="Vertex release, April 1, 2026",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved expanded use of ALYFTREK\u00ae"]),
    dict(t="GILD", day="2026-04-02", fda="2026-04-01", company="Gilead Sciences, Inc.", cap="Large",
         drug="Tecartus (brexucabtagene autoleucel)", indication="Relapsed/refractory mantle cell lymphoma, adults",
         what="traditional (full) approval of Kite's Tecartus for adults with relapsed or refractory mantle cell "
              "lymphoma, converting its accelerated approval",
         h1g="FDA traditional approval for mantle cell lymphoma",
         row="TECARTUS (brexucabtagene autoleucel), traditional approval in R/R MCL",
         record="CBER supplement approval, April 1, 2026 (ZUMA-2 final report)",
         letter="https://www.fda.gov/vaccines-blood-biologics/development-approval-process-cber/2026-biological-license-application-supplement-noteworthy-approvals",
         letter_label="FDA CBER, 2026 noteworthy BLA supplement approvals",
         src="https://www.gilead.com/company/company-statements/2026/us-fda-grants-full-approval-of-kite-tecartus-for-adult-patients-with-relapsed-or-refractory-mantle-cell-lymphoma",
         label="Gilead statement, April 2, 2026", extra="Tecartus is a therapy of Kite, a Gilead company.",
         quotes=["The U.S. Food and Drug Administration (FDA) has granted traditional (full) approval to Kite\u2019s "
                 "CAR T-cell therapy,"]),
    dict(t="RHHBY", day="2026-04-09", fda="2026-04-09", company="Roche Holding AG", cap="Large",
         drug="Vabysmo (faricimab-svoa)", indication="Macular edema following retinal vein occlusion (RVO)",
         what="a Vabysmo label update for macular edema following retinal vein occlusion (RVO), extending treatment "
              "beyond six months",
         h1g="FDA approval in RVO beyond six months", row="VABYSMO (faricimab-svoa), RVO treatment beyond six months",
         record="BLA 761235 supplement 8", letter=DFA + "761235Orig1s008ltr.pdf",
         src="https://www.gene.com/media/statements/ps_040926", label="Genentech statement, April 9, 2026", extra="Genentech is a member of the Roche Group.",
         quotes=["has received U.S. Food and Drug Administration (FDA) approval of Vabysmo\u00ae (faricimab-svoa)"]),
    dict(t="JNJ", day="2026-04-27", fda="2026-04-24", company="Johnson & Johnson",
         cap="Large", drug="Caplyta (lumateperone)",
         indication="Schizophrenia in adults, long-term relapse prevention data",
         what="a supplemental New Drug Application adding long-term relapse-prevention data in schizophrenia to "
              "CAPLYTA's label",
         h1g="FDA approval of relapse-prevention data", row="CAPLYTA (lumateperone), schizophrenia relapse-prevention sNDA",
         record="NDA 209500 supplement 17", letter=DFA + "209500Orig1s017ltr.pdf",
         src="https://www.jnj.com/media-center/press-releases/fda-approves-caplyta-lumateperone-snda-with-robust-new-data-supporting-reduced-risk-of-relapse-in-schizophrenia",
         label="Johnson & Johnson release, April 27, 2026",
         extra="Drugs@FDA lists the application under Intra-Cellular Therapies, now part of Johnson & Johnson.",
         quotes=["has approved a supplemental New Drug Application (sNDA)"]),
    dict(t="RHHBY", day="2026-05-08", fda="2026-05-08", company="Roche Holding AG", cap="Large",
         drug="Ocrevus (ocrelizumab)",
         indication="Relapsing-remitting multiple sclerosis, age 10 and older weighing at least 25 kg",
         what="Ocrevus (ocrelizumab) intravenous infusion for relapsing-remitting multiple sclerosis in pediatric "
              "patients 10 years of age and older weighing at least 25 kg",
         h1g="FDA approval for pediatric relapsing MS", row="OCREVUS (ocrelizumab), pediatric relapsing-remitting MS",
         record="BLA 761053 supplement 38", letter=DFA + "761053Orig1s038ltr.pdf",
         src="https://www.gene.com/media/statements/ps_050826", label="Genentech statement, May 8, 2026", extra="Genentech is a member of the Roche Group.",
         quotes=["has received U.S. Food and Drug Administration (FDA) approval of Ocrevus\u00ae (ocrelizumab)"]),
    dict(t="OTSKY", day="2026-05-13", fda="2026-05-13", company="Otsuka Holdings", cap="Large",
         drug="Inqovi (decitabine and cedazuridine)",
         indication="Newly diagnosed acute myeloid leukemia, with venetoclax",
         what="INQOVI (decitabine and cedazuridine) plus venetoclax for adults with newly diagnosed acute myeloid "
              "leukemia who are 75 or older or have comorbidities that preclude intensive induction chemotherapy",
         h1g="FDA approval with venetoclax in AML", row="INQOVI (decitabine and cedazuridine) plus venetoclax, AML",
         record="NDA 212576 supplement 8", letter=DFA + "212576Orig1s008ltr.pdf",
         src="https://www.taihooncology.com/us/news/us-fda-approves-inqovi-in-combination-with-venetoclax-the-first-all-oral-combination-treatment-for-patients-with-acute-myeloid-leukemia-who-are-ineligible-for-intensive-induction-chemotherapy/",
         label="Taiho Oncology release, May 13, 2026",
         quotes=["has approved INQOVI (decitabine and cedazuridine) plus venetoclax"],
         extra="Taiho's release says Taiho Pharmaceutical is a subsidiary of Otsuka Holdings."),
    dict(t="AZN", day="2026-05-14", fda="2026-05-13", company="AstraZeneca", cap="Large",
         drug="Fasenra (benralizumab)", indication="Hypereosinophilic syndrome, age 12 and older",
         what="FASENRA (benralizumab) for adult and pediatric patients aged 12 years and older with hypereosinophilic "
              "syndrome", h1g="FDA approval for hypereosinophilic syndrome",
         row="FASENRA (benralizumab), hypereosinophilic syndrome",
         record="BLA 761070 supplement 23", letter=DFA + "761070Orig1s023correctedltr.pdf",
         src="https://www.astrazeneca-us.com/content/az-us/media/articles/2026/FASENRA-approved-in-US-for-hypereosinophilic-syndrome.html",
         label="AstraZeneca US article, May 14, 2026",
         quotes=["has been approved by the US FDA",
                 "adult and pediatric patients aged 12 years and older with hypereosinophilic syndrome"]),
    dict(t="RHHBY", day="2026-05-15", fda="2026-05-15", company="Roche Holding AG", cap="Large",
         drug="Tecentriq / Tecentriq Hybreza (atezolizumab)",
         indication="Adjuvant muscle-invasive bladder cancer after cystectomy with ctDNA molecular residual disease",
         what="Tecentriq and Tecentriq Hybreza as adjuvant treatment for adults with muscle-invasive bladder cancer "
              "with ctDNA molecular residual disease after cystectomy",
         h1g="FDA approval in adjuvant bladder cancer",
         row="TECENTRIQ / TECENTRIQ HYBREZA (atezolizumab), adjuvant ctDNA-positive bladder cancer",
         record="BLA 761034 supplement 61", letter=DFA + "761034Orig1s061ltr.pdf",
         src="https://www.gene.com/media/press-releases/15112/2026-05-15/fda-approves-genentechs-tecentriq-for-ad",
         label="Genentech release, May 15, 2026", extra="Genentech is a member of the Roche Group.",
         quotes=["has approved Tecentriq\u00ae (atezolizumab) and Tecentriq Hybreza\u00ae (atezolizumab and "
                 "hyaluronidase-tqjs) as an adjuvant treatment"]),
    dict(t="SNY", day="2026-06-12", fda="2026-06-12", company="Sanofi", cap="Large",
         drug="Tzield (teplizumab-mzwv)",
         indication="Delay the decline in endogenous insulin production in pediatric patients 8 to 17 recently "
                    "diagnosed with Stage 3 T1D",
         what="accelerated approval of Tzield (teplizumab-mzwv) for children aged 8 to 17 recently diagnosed with "
              "stage 3 type 1 diabetes", h1g="FDA accelerated approval in stage 3 type 1 diabetes",
         row="TZIELD (teplizumab-mzwv), stage 3 type 1 diabetes, ages 8 to 17 (accelerated approval)",
         record="BLA 761183 supplement 10", letter=DFA + "761183s010,014ltr.pdf",
         src="https://www.sanofi.com/en/media-room/press-releases/2026/2026-06-12-22-09-58-3311349",
         label="Sanofi release, June 12, 2026",
         quotes=["has granted accelerated approval to Tzield (teplizumab-mzwv)",
                 "children aged eight to 17 years recently diagnosed with stage 3 T1D"]),
    dict(t="AMPH", day="2026-06-16", fda="2026-06-16", company="Amphastar Pharmaceuticals", cap="Small",
         drug="Rextovy (naloxone hydrochloride)", indication="Emergency treatment of opioid overdose, nonprescription",
         what="nonprescription (over-the-counter) use of Rextovy, Amphastar's 4 mg naloxone hydrochloride nasal spray "
              "for emergency treatment of opioid overdose", h1g="FDA nonprescription approval",
         row="REXTOVY (naloxone nasal spray), nonprescription approval",
         record="NDA 208969 supplement 2", letter=DFA + "208969s002ltr.pdf",
         src="https://www.fda.gov/news-events/press-announcements/fda-broadens-access-over-counter-naloxone-nasal-spray-opioid-overdose",
         label="FDA press announcement, June 16, 2026",
         quotes=["The FDA granted the nonprescription approval to Amphastar Pharmaceuticals, Inc."]),
    dict(t="SNY", day="2026-07-10", fda="2026-07-09", company="Sanofi", cap="Large",
         drug="Sarclisa Escena (isatuximab-irfc)", indication="Multiple myeloma",
         what="subcutaneous Sarclisa (isatuximab-irfc) Escena with standard-of-care regimens for multiple myeloma",
         h1g="FDA approval of subcutaneous isatuximab", row="SARCLISA ESCENA (isatuximab-irfc), subcutaneous, multiple myeloma",
         record="BLA 761445 original application", letter=DFA + "761445Orig1s000Correctedltr.pdf",
         src="https://www.sanofi.com/en/media-room/press-releases/2026/2026-07-10-12-35-09-3325483",
         label="Sanofi release, July 10, 2026",
         quotes=["has approved subcutaneous (SC) Sarclisa (isatuximab-irfc) Escena"]),
    dict(t="LLY", day="2026-07-14", fda="2026-07-14", company="Eli Lilly and Company", cap="Large",
         drug="Retevmo (selpercatinib)",
         indication="Locally advanced or metastatic RET gene fusion-positive solid tumors, age 2 and older, after "
                    "prior systemic treatment or with no satisfactory alternatives",
         what="traditional approval of selpercatinib (Retevmo) for locally advanced or metastatic RET fusion-positive "
              "solid tumors in adults and children 2 and older",
         h1g="FDA traditional approval in RET fusion-positive solid tumors",
         row="RETEVMO (selpercatinib), traditional approval in RET fusion-positive solid tumors",
         record="NDA 213246 supplement 17 and NDA 218160 supplement 7", letter=DFA + "213246Orig1s017,218160Orig1s007ltr.pdf",
         src="https://www.fda.gov/drugs/resources-information-approved-drugs/fda-grants-traditional-approval-selpercatinib-locally-advanced-or-metastatic-ret-fusion-positive",
         label="FDA, July 14, 2026",
         quotes=["On July 14, 2026, the Food and Drug Administration granted traditional approval to selpercatinib"]),
    dict(t="NVS", day="2026-07-16", fda="2026-07-16", company="Novartis", cap="Large",
         drug="Fabhalta (iptacopan)", indication="Primary IgA nephropathy in adults at risk for disease progression",
         what="traditional approval of Fabhalta (iptacopan) to slow kidney function decline in adults with primary "
              "IgA nephropathy", h1g="FDA traditional approval in IgA nephropathy",
         row="FABHALTA (iptacopan), traditional approval in IgA nephropathy",
         record="NDA 218276 supplement 7", letter=DFA + "218276Orig1s007ltr.pdf",
         src="https://www.novartis.com/us-en/news/media-releases/novartis-fabhalta-iptacopan-receives-fda-traditional-approval-first-and-only-complement-inhibitor-significantly-slow-kidney-function-decline-primary-igan",
         label="Novartis release, July 16, 2026",
         quotes=["the US Food and Drug Administration (FDA) has granted traditional approval for Fabhalta\u00ae "
                 "(iptacopan)"]),
    dict(t="RDY", day="2026-08-03", fda="2026-07-31", company="Dr. Reddy's Laboratories", cap="Large",
         drug="Zimrixby (rituximab-cdxx)",
         indication="Non-Hodgkin lymphoma, chronic lymphocytic leukemia, rheumatoid arthritis, GPA/MPA, adults",
         what="Dr. Reddy's rituximab biosimilar ZIMRIXBY (rituximab-cdxx, the name Drugs@FDA lists)",
         h1g="FDA approval of rituximab biosimilar", row="ZIMRIXBY (rituximab-cdxx), rituximab biosimilar",
         record="BLA 761376 original application", letter=DFA + "761376Orig1s000ltr.pdf",
         src="https://www.sec.gov/Archives/edgar/data/0001135951/000157587226000547/rdy0933_ex99-1.htm",
         label="Dr. Reddy's release, August 1, 2026 (SEC exhibit 99.1)",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved its rituximab biosimilar"], ann="2026-08-01",
         extra="August 1, 2026 was a Saturday; the page is keyed on the next trading day."),
    dict(t="JNJ", day="2026-08-24", fda="2026-08-24", company="Johnson & Johnson", cap="Large",
         drug="Imaavy (nipocalimab-aahu)",
         indication="Warm autoimmune hemolytic anemia (wAIHA), age 12 and older, currently or previously treated with "
                    "corticosteroids",
         what="IMAAVY (nipocalimab-aahu) for warm autoimmune hemolytic anemia (wAIHA)",
         h1g="FDA approval for warm autoimmune hemolytic anemia", row="IMAAVY (nipocalimab-aahu), warm autoimmune hemolytic anemia",
         record="BLA 761430 supplement 2", letter=DFA + "761430Orig1s002ltr.pdf",
         src="https://www.jnj.com/media-center/press-releases/fda-approves-imaavy-nipocalimab-aahu-as-first-ever-treatment-for-warm-autoimmune-hemolytic-anemia-waiha-representing-a-landmark-advancement-for-patients",
         label="Johnson & Johnson release, August 24, 2026",
         quotes=["in adults and pediatric patients 12 years of age and older currently or previously treated with "
                 "corticosteroids"]),
    dict(t="GSK", day="2026-08-25", fda="2026-08-25", company="GSK plc", cap="Large",
         drug="Tivicay PD (dolutegravir sodium)",
         indication="HIV-1 treatment, pediatric patients including term neonates weighing at least 2 kg",
         what="Tivicay PD tablets for oral suspension (dolutegravir) for HIV infection in babies from birth, weighing "
              "at least 2 kg", h1g="FDA approval for newborns with HIV",
         row="TIVICAY PD (dolutegravir), HIV in newborns weighing at least 2 kg",
         record="NDA 213983 supplement 7 and NDA 204790 supplement 34 (ViiV Healthcare)",
         letter=DFA + "204790Orig1s034,213983Orig1s007ltr.pdf",
         src="https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-drug-treat-hiv-infection-newborns",
         label="FDA, August 25, 2026", extra="Drugs@FDA lists the applicant as ViiV Healthcare, GSK's HIV company.",
         quotes=["has approved Tivicay PD tablets for oral suspension (dolutegravir)",
                 "to treat HIV infection in babies from birth up to four weeks weighing at least 2 kg"]),
    dict(t="ONC", day="2026-08-25", fda="2026-08-25", company="BeOne Medicines", cap="Large",
         drug="Tevimbra (tislelizumab-jsgr)",
         indication="First-line HER2-positive gastroesophageal adenocarcinoma, with zanidatamab and chemotherapy",
         what="TEVIMBRA (tislelizumab-jsgr) with zanidatamab and chemotherapy as first-line treatment of adults with "
              "unresectable or metastatic HER2-positive gastric, gastroesophageal junction or esophageal adenocarcinoma",
         h1g="FDA approval in first-line HER2-positive gastroesophageal cancer",
         row="TEVIMBRA (tislelizumab-jsgr), first-line HER2-positive gastroesophageal adenocarcinoma",
         record="BLA 761232 supplement 18", letter=DFA + "761232Orig1s018ltr.pdf",
         src="https://www.businesswire.com/news/home/20260825943679/en/", label="BeOne release, August 25, 2026",
         quotes=["has approved the supplemental Biologics License Application (sBLA) for TEVIMBRA\u00ae"]),
    dict(t="JNJ", day="2026-08-28", fda="2026-08-28", company="Johnson & Johnson", cap="Large",
         drug="Stelara (ustekinumab)", indication="Moderately to severely active ulcerative colitis, ages 2 and older",
         what="Stelara (ustekinumab) injection for moderately to severely active ulcerative colitis in pediatric "
              "patients 2 years and older", h1g="FDA approval for pediatric ulcerative colitis",
         row="STELARA (ustekinumab), pediatric ulcerative colitis",
         record="BLA 761044 supplement 21 and BLA 125261 supplement 173", letter=DFA + "761044Orig1s021,125261Orig1s173ltr.pdf",
         src="https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-stelara-pediatric-ulcerative-colitis",
         label="FDA, August 28, 2026", extra="Drugs@FDA lists the application under Janssen Biotech, a Johnson & Johnson company.",
         quotes=["has approved Stelara (ustekinumab) injection for the treatment of moderately to severely active "
                 "ulcerative colitis (UC)", "in pediatric patients aged 2 years old and older"]),
    dict(t="MRK", day="2026-10-22", fda="2026-10-16", company="Merck & Co., Inc.", cap="Large",
         drug="Keytruda / Keytruda Qlex (pembrolizumab)",
         indication="Unresectable or metastatic TMB-high (>=13 mut/Mb) solid tumors after prior treatment, adult and "
                    "pediatric",
         what="traditional approval of pembrolizumab (KEYTRUDA) or pembrolizumab and berahyaluronidase alfa-pmph "
              "(KEYTRUDA QLEX) for unresectable or metastatic tumor mutational burden-high (TMB-H) solid tumors",
         h1g="FDA traditional approval in TMB-high solid tumors",
         row="KEYTRUDA / KEYTRUDA QLEX (pembrolizumab), traditional approval in TMB-high solid tumors",
         record="BLA 125514 supplement 191", letter=DFA + "125514s191ltrCorrected.pdf",
         src="https://www.fda.gov/drugs/cancer-approvals/fda-grants-traditional-approval-pembrolizumab-or-pembrolizumab-and-berahyaluronidase-alfa-pmph",
         label="FDA notice of the October 16, 2026 approval",
         ann_note="The FDA's notice of the approval is marked content current as of October 22, 2026.",
         quotes=["On October 16, 2026, the Food and Drug Administration granted traditional approval to pembrolizumab"]),
    dict(t="ABBV", day="2026-10-23", fda="2026-10-23", company="AbbVie", cap="Large",
         drug="Skyrizi (risankizumab-rzaa)",
         indication="Moderately to severely active Crohn's disease in adults, subcutaneous induction",
         what="a subcutaneous induction regimen for SKYRIZI (risankizumab-rzaa) in adults with moderately to severely "
              "active Crohn's disease", h1g="FDA approval of subcutaneous induction in Crohn's disease",
         row="SKYRIZI (risankizumab-rzaa), subcutaneous induction in Crohn's disease",
         record="BLA 761105 supplement 53", letter=DFA + "761105Orig1s053;%20761262Orig1s019ltr.pdf",
         src="https://news.abbvie.com/2026-10-23-U-S-FDA-Approves-Subcutaneous-Induction-Regimen-for-AbbVies-SKYRIZI-R-risankizumab-rzaa-for-Adults-With-Moderately-to-Severely-Active-Crohns-Disease",
         label="AbbVie release, October 23, 2026",
         quotes=["the U.S. Food and Drug Administration has approved a subcutaneous (SC) induction regimen for "
                 "SKYRIZI\u00ae"]),
]


def spec(e):
    e_ = html.escape
    fda, day = e["fda"], e["day"]
    brand = e["drug"].split(" (")[0]
    verb = "granted" if e["what"].startswith(("traditional", "accelerated")) else "approved"
    lead = f"The FDA {verb} {e['what']} on {long(fda)}"
    ann = e.get("ann", day)
    if e.get("ann_note"):
        head = f"{lead}. {e['ann_note']}"
    elif ann != fda:
        head = f"{lead}; the {e['label'].split(',')[0].split(' (')[0]} of {long(ann)} announced it."
    else:
        head = f"{lead}."
    lt = e.get("letter_label") or "Drugs@FDA"
    q = " ".join(f"&ldquo;{e_(x)}&rdquo;" + ("." if not x.endswith(".") else "") for x in e["quotes"])
    note = (f"{e_(lead)} ({e_(e['record'])}, FDA action date {long(fda)}: <a href=\"{e['letter']}\" {A}>{e_(lt)}</a>). "
            f"<a href=\"{e['src']}\" {A}>{e_(e['label'])}</a>: {q}")
    if e.get("extra"):
        note += " " + e_(e["extra"])
    note += (" No PDUFA goal date for this application was on pdufa.bio's calendar, so no early or late margin is "
             "given. This approval was added to the decision archive after the fact (see "
             "<a href=\"/corrections\">corrections</a>).")
    return {"ticker": e["t"], "date": day, "fda_action_date": fda if fda != day else None, "outcome": "Approved",
            "no_prices": True, "drug": e_(e["drug"]), "indication": e_(e["indication"]),
            "company": e_(e["company"]), "cap": e["cap"], "headline": e_(head),
            "h1": f'{e_(e["drug"])} <span class="g">{e_(e["h1g"])}</span>: {short(fda)}',
            "pdufa_note": note, "source": e["src"], "source_label": e_(e["label"])}


# 2027-01-01 upkeep red team: held out of this batch (the rest are original applications or efficacy supplements under
# PDUFA, by Drugs@FDA's own supplement category), each for the reason given; the OMW thread settles them.
HELD = {}
# 2027-01-01 (upkeep red team, settled by the OMW thread): Keytruda goes in as MRK-2026-10-22, the day the FDA's notice
# was posted (content current as of October 22, 2026) and the day the run-up study also uses, with October 16 shown as
# the FDA's action date. Zimrixby goes in: the archive already holds biosimilar decisions (ALVO-2026-12-03), and the year
# in review now says its count includes biosimilar applications reviewed under BsUFA.


def main():
    global D
    D = [e for e in D if f"{e['t']}-{e['day']}" not in HELD]
    from site_dates import eastern_today
    import build_decision_page as bdp
    px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
    specs = []
    for e in D:
        s = spec(e)
        if not s["fda_action_date"]:
            s.pop("fda_action_date")
        specs.append(s)
        slug = f"{e['t']}-{e['day']}"
        if not os.path.exists(os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")):
            bdp.build(s, px)
        else:
            print(f"  = /fda-decision/{slug}: page exists")
    io.open(os.path.join(HERE, "decision_pages_0101a_missed_2026.json"), "w", encoding="utf-8").write(
        json.dumps(specs, indent=1, ensure_ascii=False) + "\n")

    dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
    dh = io.open(dpath, encoding="utf-8").read()
    added = 0
    for e in D:
        slug = f"{e['t']}-{e['day']}"
        if f'href="/fda-decision/{slug}"' in dh:
            continue
        row = (f'<a class="row" href="/fda-decision/{slug}"><div class="t">{e["t"]} &middot; {e["day"]} '
               f'<span class="ok">&#10003;</span></div><div class="d"><span class="ok">Approved</span>: '
               f'{html.escape(e["row"])}</div></a>')
        anchor = '<a class="row" href="/fda-decision/VTRS-2026-12-22">'
        assert anchor in dh, "anchor row missing"
        dh = dh.replace(anchor, row + anchor, 1)
        added += 1
    if added:
        io.open(dpath, "w", encoding="utf-8").write(dh)
        subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
        print(f"  /decisions: {added} rows added")

    # The FDA's own action day for each page, as the archive records it (sync_archive_fda_dates.py keeps an entry that
    # carries a date and a basis; build_decision_lede.py, build_decision_faq.py and the letters hub read it).
    apath = os.path.join(HERE, "_fda_action_archive.json")
    arch = json.load(io.open(apath, encoding="utf-8"))
    na = 0
    for e in D:
        slug = f"{e['t']}-{e['day']}"
        if (arch.get(slug) or {}).get("date") == e["fda"] and (arch.get(slug) or {}).get("basis"):
            continue
        arch[slug] = {"basis": ("OMW 2026-12-31: " + ("FDA CBER approvals page read" if e["t"] == "GILD" else
                                                     "Drugs@FDA record read") + " (apply_0101a_decisions.py)"),
                      "checked": "2026-12-31", "date": e["fda"], "name": e["drug"], "oc": "Approved",
                      "record": e["record"], "source_url": e["letter"]}
        na += 1
    if na:
        io.open(apath, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False) + "\n")
        print(f"  _fda_action_archive.json: {na} FDA action days recorded")

    cpath = os.path.join(HERE, "_corrections.json")
    craw = io.open(cpath, encoding="utf-8").read()
    cor = json.loads(craw)
    today = eastern_today().isoformat()
    n = 0
    for e in D:
        page = f"/fda-decision/{e['t']}-{e['day']}"
        if any(x.get("page") == page and "decision archive" in x.get("was", "") for x in cor["entries"]):
            continue
        brand = e["drug"].split(" (")[0]
        cor["entries"].append({
            "date": today, "page": page,
            "was": (f"The decision archive (/decisions, from January 2025) had no entry for the FDA's {long(e['fda'])} "
                    f"approval of {brand} ({e['company']}), so /decisions and the 2026 counts left it out."),
            "now": (f"Added: the FDA {'granted' if e['what'].startswith(('traditional', 'accelerated')) else 'approved'} {e['what']} on {long(e['fda'])} ({e['record']}); "
                    f"{e['label']}. The decision has its own page at {page} and a row on /decisions."),
            "source": f"{e.get('letter_label') or 'Drugs@FDA'}: {e['letter']}; {e['label']}: {e['src']}"})
        n += 1
    if n:
        io.open(cpath, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        print(f"  /corrections: {n} entries added, dated {today}")
    print(f"  {len(D)} decisions checked")


if __name__ == "__main__":
    main()

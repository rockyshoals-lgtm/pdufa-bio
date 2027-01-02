# -*- coding: utf-8 -*-
"""apply_0102g_results.py -- Phase 2/3 and pivotal results that US-listed companies announced from Oct 1 to Dec 31, 2026
for trials pdufa.bio never listed, added as rows already Reported (OMW, Eastern day Jan 2, 2027).

Found by EDGAR full-text search of 8-K and 6-K filings: "topline results" (Dec 1, 2026 to Jan 4, 2027, 70 hits),
"met its primary endpoint" (Dec 1 to Jan 4, 14 hits; Oct 1 to Nov 30, 63 hits), "did not meet" + "primary endpoint"
(Oct 1 to Jan 4, 46 hits), "positive topline" (Oct 1 to Nov 30, first 100 of 526), "primary endpoint" topline (Dec 1
to Dec 31, first 100 of 136), "announces positive topline" (15) and "announces topline" (5), Oct 1 to Jan 4. Each hit's
ticker was checked against the dataset and readout_reported_manual.json; only results the site carried nowhere were
opened. Every release below was read at its SEC exhibit with WebFetch on the Eastern day Jan 2, 2027 (~07:00-09:00
UTC = 2:00-4:00 AM ET = 11 PM Jan 1 to 1 AM Jan 2 PT; the fetch tool served stored copies) and then re-opened by a
red-team pass that checked the headline, the quoted words, the trial name, phase and NCT number word for word. A
headline longer than the fetch tool's 125-character quote limit was printed in segments and is joined here with a
single space at the break the tool marked. Each headline says the company is announcing the result (no earlier
topline release); ALKIVIA (argenx, first announced Aug 17, 2026), PROPEL 3 (BridgeBio), PermeaDerm I (AVITA) and
NEO100-01 (NeOnc) were rejected because their results came out before Oct 1.

Every ticker still trades: none is a target in acquisitions.json, and each filed with the SEC in Nov or Dec 2026
(8-K, 6-K, Form 4 or Form 144); EDGAR full text shows no Form 25 or Form 15 for any of them since Sep 1, 2026.

Rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_alks_2026-12-16-vibrance3  ALKS  2026-12-16  Alkermes 8-K ex 99.1 (acc 0001193125-26-498464), "DUBLIN,
    Dec. 16, 2026": alixorexton, Vibrance-3 Phase 2 (NCT06843590), idiopathic hypersomnia. "In Vibrance-3, alixorexton
    met the primary and secondary endpoints tested".
 2. readout_bntx_2026-10-13-aheadmerit  BNTX  2026-10-13  BioNTech 6-K ex 99.1 (acc 0001776985-26-000067), "MAINZ,
    Germany, October 13, 2026": BNT113 + pembrolizumab, AHEAD-MERIT Phase 2/3 (NCT04534205), HPV16-positive head and
    neck cancer. "AHEAD-MERIT Phase 2/3 clinical trial did not meet its first dual primary endpoint of progression-free
    survival". The Phase 3 part's other dual primary endpoint is overall survival (release).
 3. readout_bntx_2026-10-26-dynastybreast02  BNTX  2026-10-26  BioNTech 6-K ex 99.1 (acc 0001776985-26-000074), "MAINZ,
    Germany and SHANGHAI, China, October 26, 2026": trastuzumab pamirtecan (BNT323/DB-1303), DYNASTY-Breast02 Phase 3
    (NCT06018337), HR+/HER2-low metastatic breast cancer. "met its primary endpoint demonstrating a statistically
    significant, yet modest improvement in progression-free survival".
 4. readout_mane_2026-10-19-study304  MANE  2026-10-19  Veradermics 8-K ex 99.1 (acc 0001827635-26-000036), "NEW HAVEN,
    Conn. -- (BUSINESS WIRE) -- Oct. 19, 2026": VDPHL01, Study '304' Phase 3 (NCT06972264), Part A, male pattern hair
    loss. "The trial met all primary and secondary endpoints with high statistical significance".
 5. readout_iron_2026-10-19-apollo  IRON  2026-10-19  Disc Medicine 8-K ex 99.1 (acc 0001193125-26-424649),
    "WATERTOWN, Mass., October 19, 2026": bitopertin, pivotal Phase 3 APOLLO, erythropoietic protoporphyria. "The trial
    met all its primary and secondary endpoints." (The site's open ASH presentation row
    readout_iron_2026-12-15-bitopertin is a different event and is left as it is.)
 6. readout_guts_2026-10-16-remain1  GUTS  2026-10-16  Fractyl Health 8-K ex 99.1 (acc 0001193125-26-423377),
    "BURLINGTON, Mass., October 16, 2026 (GLOBE NEWSWIRE)": Revita DMR System, REMAIN-1 Pivotal Cohort (N=308; no phase
    or NCT stated), weight maintenance after GLP-1 discontinuation. "REMAIN-1 met its pre-specified six-month
    co-primary endpoint of weight loss retention". The second co-primary endpoint is assessed at 12 months and stays on
    the site's open row readout_guts_2027-03-31.
 7. readout_argx_2026-10-08-fb102  ARGX  2026-10-08  argenx 6-K ex 99.1 (acc 0001104659-26-114491), "October 8, 2026,
    7:00 AM CET" (before the US open that day): FB102, FB102-301 Phase 2 (NCT06982963), celiac disease. "Study met
    primary endpoint of change from baseline in the ratio of Vh:Cd (p=0.0176)".
 8. readout_tlsa_2026-11-02-informms  TLSA  2026-11-02  Tiziana 6-K ex 99.1 (acc 0001213900-26-114650), "BOSTON, MA,
    November 2, 2026": intranasal foralumab, INFORM-MS Phase 2a, non-active secondary progressive MS. "The randomized,
    double-blind, placebo-controlled trial met its dual primary endpoints." and "The trial met its neuroinflammation
    endpoint (measured by TSPO-PET) in patients treated with 50 ug nasal foralumab." (the 100 ug arm showed no
    significant PET difference, per the release).
 9. readout_gmab_2026-10-23-rainfol02  GMAB  2026-10-23  Genmab 6-K ex 99.1 (acc 0001434265-26-000138), "COPENHAGEN,
    Denmark; October 23, 2026": rinatabart sesutecan (Rina-S), RAINFOL-02 Phase 3 (NCT06619236), platinum-resistant
    ovarian cancer. "Phase 3 RAINFOL™-02 trial met its primary endpoint of progression-free survival (PFS)".
10. readout_gsk_2026-11-25-ocean  GSK  2026-11-25  GSK 6-K (acc 0001654954-26-010109), "Issued: 25 November 2026,
    London UK": depemokimab (Exdensur) vs mepolizumab, OCEAN phase III (NCT05263934), relapsing or refractory EGPA.
    "Primary endpoint met, with twice-yearly depemokimab demonstrating comparable efficacy and safety to monthly
    mepolizumab".
11. readout_gsk_2026-10-26-artemis011  GSK  2026-10-26  GSK 6-K (acc 0001654954-26-009141), "Issued: 26 October 2026,
    London UK": risvutatug rezetecan (Ris-Rez), ARTEMIS-011 pivotal phase III in China (run by Hansoh Pharma; no NCT
    stated), relapsed osteosarcoma. "The trial met its primary endpoint, demonstrating a statistically significant and
    clinically meaningful improvement".
12. readout_valn_2026-11-09-s4v03  VALN  2026-11-09  Valneva 6-K ex 99.1 (acc 0001628280-26-073616, filed Nov 13),
    "Lyon (France), November 9, 2026": S4V2 tetravalent Shigella vaccine, CHIM trial S4V03 Phase 2 (NCT06615375,
    sponsored by LimmaTech). "The trial met its primary endpoint with a statistically significant reduction in the
    incidence of shigellosis".
13. readout_avbp_2026-10-06-furvent  AVBP  2026-10-06  ArriVent 8-K ex 99.1 (acc 0001104659-26-113898), "NEWTOWN SQUARE,
    PA, October 6, 2026 (GLOBE NEWSWIRE)": firmonertinib, FURVENT pivotal Phase 3 (NCT05607550), first-line EGFR exon 20
    insertion NSCLC. "did not meet its primary endpoint of progression free survival (PFS) by blinded independent
    central review (BICR)".

Each row is stored as apply_1223h_week_readouts.py stores a result the site never listed (st Reported, d = release day,
dp day, source and reported_source_url = the release, _d.review in the company's words) with the outcome in the
company's words in "oc" (as apply_0101a_sweep.py does for Oculis), plus a readout_reported_manual.json entry (outcome
"positive" where the release says the primary endpoint was met, "primary endpoint not met" where it says it was not,
"reported" where one of two primary endpoints is still to come, as the existing entries do). No release printed a time
except argenx (pre-market), so none is marked released after the close. No /corrections entry: no published fact
changes (these are results the site did not carry, not fixes).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
dateline; times are as printed.

    python apply_0102g_results.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T09:00:00Z"
SEC = "https://www.sec.gov/Archives/edgar/data/"

MET = ("Met primary endpoint", "positive")
NOT_MET = ("Did not meet primary endpoint", "primary endpoint not met")

NEW = [
    dict(id="readout_alks_2026-12-16-vibrance3", t="ALKS", company="Alkermes plc", d="2026-12-16",
         name="alixorexton Phase 2 Vibrance-3 topline (idiopathic hypersomnia)", ta="CNS",
         program="alixorexton", trial="Vibrance-3 (Phase 2, NCT06843590)", nct="NCT06843590",
         indication="Idiopathic hypersomnia",
         url=SEC + "1520262/000119312526498464/alks-ex99_1.htm", acc="0001193125-26-498464", form="8-K exhibit 99.1",
         head=("Alkermes Announces Positive Topline Results From Vibrance-3 Phase 2 Study of Alixorexton in Patients With "
               "Idiopathic Hypersomnia"),
         lead="", quote="In Vibrance-3, alixorexton met the primary and secondary endpoints tested",
         when="Alkermes release, “DUBLIN, Dec. 16, 2026”, no time printed; furnished on Form 8-K",
         oc=MET),
    dict(id="readout_bntx_2026-10-13-aheadmerit", t="BNTX", company="BioNTech SE", d="2026-10-13",
         name=("BNT113 + pembrolizumab Phase 2/3 AHEAD-MERIT first dual primary endpoint (PFS) "
               "(HPV16-positive head and neck cancer)"), ta="Oncology",
         program="BNT113 + pembrolizumab", trial="AHEAD-MERIT (Phase 2/3, NCT04534205)", nct="NCT04534205",
         indication=("First-line unresectable recurrent or metastatic HPV16-positive head and neck squamous cell carcinoma "
                     "expressing PD-L1"),
         url=SEC + "1776985/000177698526000067/a991261013_bntxbnt113xprim.htm", acc="0001776985-26-000067",
         form="6-K exhibit 99.1",
         head=("BioNTech Provides Update on Phase 2/3 Clinical Trial for mRNA Cancer Immunotherapy Candidate BNT113 "
               "in Metastatic HPV16-positive Head and Neck Cancer"),
         lead="", quote=("AHEAD-MERIT Phase 2/3 clinical trial did not meet its first dual primary endpoint of "
                         "progression-free survival"),
         when="BioNTech release, “MAINZ, Germany, October 13, 2026”, no time printed; furnished on Form 6-K",
         tail=" The release says the Phase 3 part has dual primary endpoints, progression-free survival and overall survival.",
         oc=("Did not meet first dual primary endpoint (progression-free survival)", "reported")),
    dict(id="readout_bntx_2026-10-26-dynastybreast02", t="BNTX", company="BioNTech SE", d="2026-10-26",
         name="trastuzumab pamirtecan (BNT323/DB-1303) Phase 3 DYNASTY-Breast02 topline (HR+/HER2-low breast cancer)",
         ta="Oncology", program="trastuzumab pamirtecan (BNT323/DB-1303), with DualityBio",
         trial="DYNASTY-Breast02 (Phase 3, NCT06018337)", nct="NCT06018337",
         indication="HR+/HER2-low metastatic breast cancer after endocrine therapy, chemotherapy-naive",
         url=SEC + "1776985/000177698526000074/a991261025_bntxdbxtpamxtop.htm", acc="0001776985-26-000074",
         form="6-K exhibit 99.1",
         head=("BioNTech and DualityBio Announce Topline Results of the DYNASTY-Breast02 Global Phase 3 Clinical Trial "
               "Evaluating Trastuzumab Pamirtecan in HR+/HER2-low Metastatic Breast Cancer"),
         lead="the trial ", quote=("met its primary endpoint demonstrating a statistically significant, yet modest "
                                   "improvement in progression-free survival"),
         when=("BioNTech and DualityBio release, “MAINZ, Germany and SHANGHAI, China, October 26, 2026”, no time "
               "printed; furnished on Form 6-K"),
         oc=MET),
    dict(id="readout_mane_2026-10-19-study304", t="MANE", company="Veradermics, Inc", d="2026-10-19",
         name="VDPHL01 Phase 3 Study '304' Part A topline (male pattern hair loss)", ta="Dermatology",
         program="VDPHL01 (extended-release oral minoxidil)", trial="Study '304' (Phase 3, NCT06972264), Part A",
         nct="NCT06972264", indication="Male pattern hair loss",
         url=SEC + "1827635/000182763526000036/exhibit991datarelease101926.htm", acc="0001827635-26-000036",
         form="8-K exhibit 99.1",
         head=("Veradermics’ Oral VDPHL01 Achieved Early, Consistent, and Robust Hair Growth in Positive Phase 3 ‘304’ "
               "Clinical Trial in Male Pattern Hair Loss"),
         lead="", quote="The trial met all primary and secondary endpoints with high statistical significance",
         when="Veradermics release, Business Wire, Oct. 19, 2026, no time printed; furnished on Form 8-K",
         oc=MET),
    dict(id="readout_iron_2026-10-19-apollo", t="IRON", company="Disc Medicine, Inc.", d="2026-10-19",
         name="bitopertin pivotal Phase 3 APOLLO topline (erythropoietic protoporphyria)", ta="Hematology",
         program="bitopertin", trial="APOLLO (pivotal Phase 3)", nct=None,
         indication="Erythropoietic protoporphyria (EPP), including X-linked protoporphyria, ages 12 and older",
         url=SEC + "1816736/000119312526424649/d156263dex991.htm", acc="0001193125-26-424649", form="8-K exhibit 99.1",
         head=("Disc Medicine Announces Success on All Primary and Secondary Endpoints in the Pivotal Phase 3 APOLLO "
               "Trial of Bitopertin in Adults and Adolescents with Erythropoietic Protoporphyria (EPP)"),
         lead="", quote="The trial met all its primary and secondary endpoints.",
         when="Disc Medicine release, “WATERTOWN, Mass., October 19, 2026”, no time printed; furnished on Form 8-K",
         oc=MET),
    dict(id="readout_guts_2026-10-16-remain1", t="GUTS", company="Fractyl Health, Inc.", d="2026-10-16",
         name="Revita REMAIN-1 Pivotal Cohort six-month co-primary endpoint (weight maintenance after GLP-1)",
         ta="Metabolic", program="Revita (Revita DMR System)", trial="REMAIN-1 Pivotal Cohort (N=308)", nct=None,
         indication="Weight maintenance in adults with obesity after discontinuing GLP-1 therapy",
         url=SEC + "1572616/000119312526423377/guts-ex99_1.htm", acc="0001193125-26-423377", form="8-K exhibit 99.1",
         head=("Fractyl Health's Revita Meets Six-Month Co-Primary Endpoint in Ongoing REMAIN-1 Pivotal Study, "
               "With Highly Statistically Significant Reduction in Weight Regain After GLP-1 Discontinuation"),
         lead="", quote="REMAIN-1 met its pre-specified six-month co-primary endpoint of weight loss retention",
         when="Fractyl Health release, GLOBE NEWSWIRE, October 16, 2026, no time printed; furnished on Form 8-K",
         tail=(" The second co-primary endpoint is assessed at 12 months (the site's row for the 12-month topline stays "
               "open)."),
         oc=("Met six-month co-primary endpoint", "reported")),
    dict(id="readout_argx_2026-10-08-fb102", t="ARGX", company="argenx SE", d="2026-10-08",
         name="FB102 Phase 2 FB102-301 topline (celiac disease)", ta="Gastroenterology",
         program="FB102", trial="FB102-301 (Phase 2, NCT06982963)", nct="NCT06982963", indication="Celiac disease",
         url=SEC + "1697862/000110465926114491/tm2627263d1_ex99-1.htm", acc="0001104659-26-114491",
         form="6-K exhibit 99.1",
         head="argenx Announces Positive Topline Results from Phase 2 Study of FB102 in Celiac Disease",
         lead="", quote="Study met primary endpoint of change from baseline in the ratio of Vh:Cd (p=0.0176)",
         when="argenx release, October 8, 2026, 7:00 AM CET as printed (before the US open); furnished on Form 6-K",
         oc=MET),
    dict(id="readout_tlsa_2026-11-02-informms", t="TLSA", company="Tiziana Life Sciences, Ltd.", d="2026-11-02",
         name="intranasal foralumab Phase 2a INFORM-MS topline (non-active secondary progressive MS)", ta="CNS",
         program="intranasal foralumab", trial="INFORM-MS (Phase 2a)", nct=None,
         indication="Non-active secondary progressive multiple sclerosis",
         url=SEC + "1723069/000121390026114650/ea031046501ex99-1.htm", acc="0001213900-26-114650",
         form="6-K exhibit 99.1",
         head=("Tiziana Announces Positive Topline Results from Phase 2a INFORM-MS Trial of Intranasal Foralumab in "
               "Non-Active Secondary Progressive Multiple Sclerosis"),
         lead="", quote="The randomized, double-blind, placebo-controlled trial met its dual primary endpoints.",
         when="Tiziana release, “BOSTON, MA, November 2, 2026”, no time printed; furnished on Form 6-K",
         tail=(" The release also says: “The trial met its neuroinflammation endpoint (measured by TSPO-PET) in patients "
               "treated with 50 ug nasal foralumab.” It reports no statistically significant PET difference in the "
               "100 ug arm."),
         oc=("Met dual primary endpoints", "positive")),
    dict(id="readout_gmab_2026-10-23-rainfol02", t="GMAB", company="Genmab A/S", d="2026-10-23",
         name="rinatabart sesutecan (Rina-S) Phase 3 RAINFOL-02 topline (platinum-resistant ovarian cancer)",
         ta="Oncology", program="rinatabart sesutecan (Rina-S, GEN1184)", trial="RAINFOL-02 (Phase 3, NCT06619236)",
         nct="NCT06619236", indication="Platinum-resistant ovarian cancer",
         url=SEC + "1434265/000143426526000138/gmab_20261023xex99d1.htm", acc="0001434265-26-000138",
         form="6-K exhibit 99.1",
         head=("Genmab Announces Rinatabart Sesutecan (Rina-S®) Demonstrates Statistically Significant Improvement in "
               "Progression-Free Survival and Overall Survival in Patients with Platinum-Resistant Ovarian Cancer"),
         lead="", quote="Phase 3 RAINFOL™-02 trial met its primary endpoint of progression-free survival (PFS)",
         when="Genmab release, “COPENHAGEN, Denmark; October 23, 2026”, no time printed; furnished on Form 6-K",
         oc=MET),
    dict(id="readout_gsk_2026-11-25-ocean", t="GSK", company="GSK plc", d="2026-11-25",
         name="depemokimab (Exdensur) phase III OCEAN vs mepolizumab (EGPA)", ta="Immunology",
         program="depemokimab (Exdensur)", trial="OCEAN (phase III, NCT05263934)", nct="NCT05263934",
         indication="Relapsing or refractory eosinophilic granulomatosis with polyangiitis (EGPA)",
         url=SEC + "1131399/000165495426010109/a6084e.htm", acc="0001654954-26-010109", form="6-K",
         head=("GSK announces positive phase III results for Exdensur (depemokimab) in eosinophilic granulomatosis with "
               "polyangiitis (EGPA)"),
         lead="", quote=("Primary endpoint met, with twice-yearly depemokimab demonstrating comparable efficacy and "
                         "safety to monthly mepolizumab"),
         when="GSK release, “Issued: 25 November 2026, London UK”, no time printed; furnished on Form 6-K",
         oc=MET),
    dict(id="readout_gsk_2026-10-26-artemis011", t="GSK", company="GSK plc", d="2026-10-26",
         name="risvutatug rezetecan (Ris-Rez) phase III ARTEMIS-011 in China (relapsed osteosarcoma)", ta="Oncology",
         program="risvutatug rezetecan (Ris-Rez), with Hansoh Pharma", trial="ARTEMIS-011 (pivotal phase III, China)",
         nct=None, indication="Relapsed or progressed osteosarcoma after at least two prior lines of therapy (China)",
         url=SEC + "1131399/000165495426009141/a4463a.htm", acc="0001654954-26-009141", form="6-K",
         head=("Ris-Rez reduced risk of disease progression or death by 67% versus chemotherapy in patients with "
               "relapsed osteosarcoma in China"),
         lead="", quote=("The trial met its primary endpoint, demonstrating a statistically significant and clinically "
                         "meaningful improvement"),
         when="GSK release, “Issued: 26 October 2026, London UK”, no time printed; furnished on Form 6-K",
         tail=" The trial was conducted by Hansoh Pharma in China; GSK holds rights outside mainland China, Hong Kong, Macau and Taiwan.",
         oc=MET),
    dict(id="readout_valn_2026-11-09-s4v03", t="VALN", company="Valneva SE", d="2026-11-09",
         name="S4V2 Shigella vaccine Phase 2 S4V03 controlled human infection trial", ta="Infectious",
         program="S4V2 (tetravalent Shigella bioconjugate vaccine)", trial="S4V03 (Phase 2 CHIM, NCT06615375)",
         nct="NCT06615375", indication="Shigellosis (S. sonnei challenge)",
         url=SEC + "1836564/000162828026073616/a2026_11x09xs4v2xinfant-ch.htm", acc="0001628280-26-073616",
         form="6-K exhibit 99.1 (filed 2026-11-13)",
         head="Valneva Announces Positive Phase 2 Results for Tetravalent Shigella Vaccine Candidate S4V2",
         lead="", quote=("The trial met its primary endpoint with a statistically significant reduction in the incidence "
                         "of shigellosis"),
         when="Valneva release, “Lyon (France), November 9, 2026”, no time printed; furnished on Form 6-K on Nov 13",
         tail=" The release says LimmaTech sponsored the trial.",
         oc=MET),
    dict(id="readout_avbp_2026-10-06-furvent", t="AVBP", company="ArriVent BioPharma, Inc.", d="2026-10-06",
         name="firmonertinib pivotal Phase 3 FURVENT topline (EGFR exon 20 insertion NSCLC)", ta="Oncology",
         program="firmonertinib", trial="FURVENT (pivotal Phase 3, NCT05607550)", nct="NCT05607550",
         indication="First-line EGFR exon 20 insertion mutant non-small cell lung cancer",
         url=SEC + "1868279/000110465926113898/tm2627092d1_ex99-1.htm", acc="0001104659-26-113898",
         form="8-K exhibit 99.1",
         head=("ArriVent Announces Program Update from the Phase 3 FURVENT Trial of Firmonertinib in First-Line EGFR "
               "Exon 20 Insertion Mutant NSCLC"),
         lead="the trial ", quote=("did not meet its primary endpoint of progression free survival (PFS) by blinded "
                                   "independent central review (BICR)"),
         when="ArriVent release, GLOBE NEWSWIRE, October 6, 2026, no time printed; furnished on Form 8-K",
         oc=NOT_MET),
]


def review(f):
    # the sentence ends after the closing quote mark, so no page adds a second stop (apply_1223h red team)
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    return (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
            f"{f['lead']}“{q}”{end}{f.get('tail', '')}")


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
        red = (f"{DAY}: found by an OMW sweep of SEC filings (EDGAR full text, 8-K and 6-K, Oct 1, 2026 to Jan 4, 2027); "
               f"release read at its SEC exhibit ({f['form']}, accession {f['acc']}) and re-opened by a red-team pass: "
               "headline, quote, trial name, phase and NCT checked word for word; the headline announces the result "
               "(no earlier topline release); the ticker still trades (no Form 25 or 15, not a target in "
               "acquisitions.json).")
        dd = {"nct_id": None, "indication": f["indication"], "market_cap_usd": None, "program": f["program"],
              "trial": f["trial"], "source_url": f["url"], "source": "company release (SEC filing)",
              "readout_described": "topline / primary endpoint results", "review": rv,
              "reported_source_url": f["url"], "accession": f["acc"],
              "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own release of {f['d']} "
                                                        "reporting the readout"}],
              "ta_basis": f"indication named in company source: {f['indication']}", "red_team": red}
        if f.get("nct"):
            dd["nct_stated"] = f["nct"]
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        cur = by.get(f["id"])
        if cur is None:
            rows.append(want)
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
                 "note": f"OMW {DAY}: Oct-Dec 2026 results the site never listed; red-teamed against the primary release"}
        old = next((m for m in man["reported"] if m.get("id") == f["id"]), None)
        if old != entry:
            man["reported"] = [m for m in man["reported"] if m.get("id") != f["id"]] + [entry]
            n += 1
    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

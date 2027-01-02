# -*- coding: utf-8 -*-
"""apply_0102h_decisions.py -- posts 10 FDA approvals of 2025 that the decision archive (/decisions, from Jan 2025)
never carried, each with its own /fda-decision page, its /decisions row, an _fda_action_archive.json entry and a
/corrections entry (idempotent).

Found 2027-01-02 Eastern: tests/test_runup_study_current.py counted 13 run-up study decisions with no decision page
(runup_study_decision_sources.json entries with in_study true). Ten are 2025 approvals and are posted here. Three are
not:
  * OTSKY-2025-09-22, the Rexulti (brexpiprazole) PTSD complete response letter: crl_company_announced.json holds it
    (2025-09-20-h-lundbeck-rexulti, ticker ""), and build_crl_months.match_tracked would match it to a new
    OTSKY-2025-09-22 page (2 days apart, same drug word, no ticker to stop it), so posting it needs
    tests/test_crl_company_announced.py's PINNED list changed. Held, no test changed.
  * KVUE-2026-07-24 and RDY-2026-12-21: held by apply_0102g_decisions.py (Kenvue stopped trading Nov 2, 2026; the Dr.
    Reddy's CRL is a pinned ledger record).

Each page is keyed on the same day as its run-up study row (the day the approval was public, the way the archive keys
every page) and shows the FDA's own action day beside it. Drug and indication are written exactly as the study row
(pdufa_runup_bifrost_v2.csv) carries them, so the page and the study agree; the approval sentence uses the FDA
letter's or the FDA list's own words.

Every fact below was read at its source on 2027-01-02 Eastern (RULE 1: Drugs@FDA and CBER action dates are calendar
days as the FDA prints them; release times are as the wire prints them, ET):

  BVNRY Vimkunya     STN 125820/0 (CBER)  FDA 2025-02-14  Bavarian Nordic release Feb 14, 2025 17:27 ET (GlobeNewswire,
                                                         after the close)
  OPHLY Romvimza     NDA 219304 ORIG      FDA 2025-02-14  Ono Pharmaceutical release Feb 14, 2025 (Business Wire); letter
                                                         to Deciphera Pharmaceuticals, LLC, "a wholly owned subsidiary
                                                         of Ono"; Deciphera's goal date Feb 17, 2025 (Ono release of
                                                         Aug 15, 2024), a federal holiday
  SCPH  Furoscix     NDA 209988 S-003     FDA 2025-03-06  scPharmaceuticals release Mar 6, 2025 (GlobeNewswire; the URL is
                                                         too long for the fetch tool, the quote was read in HFSA's copy
                                                         of the same release, dateline "BURLINGTON, Mass., March 06,
                                                         2025 (GLOBE NEWSWIRE)", "Nasdaq: SCPH")
  SCNX  Arbli        NDA 218772 ORIG      FDA 2025-03-13  Scienture Holdings release Mar 18, 2025 (8-K Exhibit 99.1,
                                                         "NASDAQ: SCNX"); letter to Scienture LLC
  FSNUY Conexxence / Bomyntra  BLA 761398 ORIG-1  FDA 2025-03-25  Fresenius Kabi release Mar 26, 2025 ("Fresenius receives
                                                         FDA approval"; "Fresenius Kabi is an operating company of the
                                                         Fresenius Group")
  GEHC  Optison      NDA 020899 S-025     FDA 2025-05-09  GE HealthCare release May 13, 2025 (pediatric indication)
  GEHC  Vizamyl      NDA 203137 S-024     FDA 2025-06-23  GE HealthCare release Jun 24, 2025 (new indication: selection
                                                         of patients for amyloid beta-directed therapy)
  HKMPY Tyzavan      NDA 211962 S-017     FDA 2025-06-27  Hikma release Jul 2, 2025 (reformulation: PEG 400 removed,
                                                         boxed warning removed; indications unchanged)
  HKMPY Enoby / Xtrenbo  BLA 761439 ORIG-1  FDA 2025-09-26  Hikma and Gedeon Richter release Sep 29, 2025 (the letter's
                                                         license covers Enoby and Xtrenbo; Hikma holds "the FDA
                                                         registration and exclusive commercialization in the US")
  GRFS  Fesilty      STN 125833/0 (CBER)  FDA 2025-12-16  Grifols release Dec 19, 2025 ("NASDAQ: GRFS"); FDA list names
                                                         Grifols Therapeutics LLC

Listed then and still trading (checked 2027-01-02): none is the target of a deal in acquisitions.json. Bavarian Nordic
reported share buybacks on Dec 21, 2026 (Copenhagen, OMX: BAVA; BVNRY is its US over-the-counter ADR, as UCBJY and
BAYRY are in the archive). Ono has a December 2026 page (OPHLY-2026-12-03). Scienture announced a share repurchase
program on Dec 15, 2026 ("Nasdaq: SCNX"). Fresenius SE (FSNUY) and GE HealthCare (GEHC) are buyers in 2026 deals in
acquisitions.json. Hikma filed a regulatory announcement in London on Dec 7, 2026 (HKMPY is its US OTC ADR). Grifols
(NASDAQ: GRFS) filed a Form 6-K on Dec 1, 2026 (CEO succession).
scPharmaceuticals (SCPH) was listed on Nasdaq on the action day and is now part of MannKind (MNKD), which completed
the purchase on Oct 7, 2025 ("will cease trading as of today and will no longer be listed on the Nasdaq", MannKind
release). The archive keeps an acquired sponsor's decision under the ticker it traded under on the day (SWTX-2025-02-11,
OGN-2025-11-17); the SCPH page says the company is now part of MannKind, as JNJ-2026-04-27 names Intra-Cellular
Therapies "now part of Johnson & Johnson". MannKind's release is not an SEC link (a page may cite only its own
company's SEC filings, tests/test_decision_citations_match.py).

Duplicates checked: no page of the same ticker within 45 days names the same drug (MNKD-2025-12-23 is Furoscix's
later pediatric supplement, S-004), and no dataset PDUFA row carries these decisions. Only Romvimza has a goal date on
pdufa.bio's record (decision_timing_2024_2025.json C181: February 17, 2025, Presidents' Day); its page states it in
Ono's words and the FDA's action the Friday before. Arbli's earlier cycle ended in a complete response letter on its
Aug 19, 2024 goal date (census L047); this approval is the resubmission, whose goal date was not found.
One release came after the 4:00 PM ET close (Bavarian Nordic 17:27 ET Feb 14, 2025): its Announced key fact says so.
Built with no_prices (FMP over its allowance). Facts only; not investment advice.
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
CBER25 = ("https://www.fda.gov/vaccines-blood-biologics/development-approval-process-cber/"
          "2025-biological-license-application-approvals")
CBER_LABEL = "FDA CBER, 2025 biological license application approvals"
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
TODAY = "2027-01-02"   # the Eastern day these pages were made (RULE 1)
ME = "apply_0102h_decisions.py"
SPEC = "decision_pages_0102h_missed_2025.json"
NO_GOAL = " No PDUFA goal date for this review was on pdufa.bio's calendar, so no early or late margin is given."
ADDED = (" This decision was added to the decision archive after the fact (see "
         "<a href=\"/corrections\">corrections</a>).")


def long(d):
    return f"{MONTHS[int(d[5:7])]} {int(d[8:10])}, {d[:4]}"


def short(d):
    return f"{MONTHS[int(d[5:7])][:3]} {int(d[8:10])}, {d[:4]}"


# key = run-up study row (ticker, public day). drug / indication are the study row's, verbatim.
D = [
    dict(t="BVNRY", day="2025-02-14", fda="2025-02-14", company="Bavarian Nordic A/S", cap="Small",
         drug="Vimkunya (Chikungunya Vaccine, Recombinant)",
         indication="Prevention of chikungunya disease, 12 years and older",
         verb="licensed", what="VIMKUNYA (Chikungunya Vaccine, Recombinant) for the prevention of disease caused by "
                              "chikungunya virus in individuals 12 years of age and older",
         h1g="FDA approval of a chikungunya vaccine",
         row="VIMKUNYA (Chikungunya Vaccine, Recombinant), chikungunya prevention, ages 12 and older",
         record="STN 125820/0, a CBER original BLA approval", letter=CBER25, letter_label=CBER_LABEL,
         src="https://www.globenewswire.com/news-release/2025/02/14/3026914/0/en/Bavarian-Nordic-Receives-U-S-FDA-"
             "Approval-of-Chikungunya-Vaccine-for-Persons-Aged-12-and-Older.html",
         label="Bavarian Nordic release (GlobeNewswire), February 14, 2025, 17:27 ET",
         after="5:27 PM ET, after the close",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved VIMKUNYA\u2122"],
         extra="The FDA's list names the licensee as Bavarian Nordic A/S. The release was issued after the US market "
               "close."),
    dict(t="OPHLY", day="2025-02-14", fda="2025-02-14", company="Ono Pharmaceutical Co., Ltd.", cap="Mid",
         drug="Romvimza (vimseltinib)",
         indication="Adults with symptomatic tenosynovial giant cell tumor (TGCT)",
         verb="approved", what="ROMVIMZA (vimseltinib) for adult patients with symptomatic tenosynovial giant cell "
                              "tumor (TGCT)",
         h1g="FDA approval in tenosynovial giant cell tumor",
         row="ROMVIMZA (vimseltinib), symptomatic tenosynovial giant cell tumor",
         record="NDA 219304 original application", letter=L25 + "219304Orig1s000ltr.pdf",
         src="https://www.businesswire.com/news/home/20250214768549/en/",
         label="Ono Pharmaceutical release (Business Wire), February 14, 2025",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved ROMVIMZA\u2122 (vimseltinib), a kinase "
                 "inhibitor"],
         extra=("The FDA's letter limits the use to TGCT \u201cfor which surgical resection will potentially cause "
                "worsening functional limitation or severe morbidity.\u201d It is addressed to Deciphera "
                "Pharmaceuticals, LLC; the release calls Deciphera \u201ca wholly owned subsidiary of Ono.\u201d"),
         links=[("https://deciphera.gcs-web.com/static-files/fc0c044a-6cbb-47d1-b31b-0e447aa33780",
                 "Ono Pharmaceutical release, August 15, 2024",
                 "The FDA assigned a Prescription Drug User Fee Act (PDUFA) goal date of February 17, 2025.")],
         goal=(" The goal date, Monday, February 17, 2025, was a federal holiday (Presidents' Day); the FDA acted on "
               "Friday, February 14, 2025.")),
    dict(t="SCPH", day="2025-03-06", fda="2025-03-06", company="scPharmaceuticals Inc.", cap="Micro",
         drug="Furoscix (furosemide injection)",
         indication="Edema in adult patients with chronic heart failure or chronic kidney disease, including the "
                    "nephrotic syndrome",
         verb="approved", what="a supplemental application revising the FUROSCIX (furosemide injection) indication to "
                              "add use in patients with chronic kidney disease, including the nephrotic syndrome",
         h1g="FDA approval for edema in chronic kidney disease",
         row="FUROSCIX (furosemide injection), edema in chronic kidney disease added",
         record="NDA 209988 supplement 3", letter=L25 + "209988Orig1s003ltr.pdf",
         src="https://www.globenewswire.com/news-release/2025/03/06/3038597/0/en/scPharmaceuticals-Announces-FDA-"
             "Approval-of-Supplemental-New-Drug-Application-Expanding-the-FUROSCIX-Indication-to-Include-the-"
             "Treatment-of-Edema-in-Patients-with-Chronic-Kidney-Di.html",
         label="scPharmaceuticals release (GlobeNewswire), March 6, 2025", head_name="scPharmaceuticals release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved the supplemental New Drug Application "
                 "(sNDA) for FUROSCIX\u00ae",
                 "to expand the indication to include treatment of edema in patients with chronic kidney disease "
                 "(CKD)"],
         links=[("https://investors.mannkindcorp.com/node/20771", "MannKind release, October 7, 2025",
                 "MannKind Corporation (Nasdaq: MNKD) successfully completed the previously announced acquisition "
                 "of scPharmaceuticals Inc.")],
         extra=("scPharmaceuticals traded on Nasdaq as SCPH on the action day; it is now part of MannKind "
                "Corporation, and SCPH shares stopped trading on October 7, 2025.")),
    dict(t="SCNX", day="2025-03-18", fda="2025-03-13", company="Scienture Holdings, Inc.", cap="Nano",
         drug="Arbli (losartan potassium) oral suspension",
         indication="Hypertension in adults and children over 6; stroke risk reduction in hypertension with left "
                    "ventricular hypertrophy; diabetic nephropathy",
         verb="approved", what="Arbli (losartan potassium) oral suspension for three uses, "
                              "including hypertension in adults and children greater than 6 years old",
         h1g="FDA approval of a new dosage form",
         row="ARBLI (losartan potassium) oral suspension, hypertension and other losartan uses",
         record="NDA 218772 original application", letter=L25 + "218772Orig1s000ltr.pdf",
         src="https://www.sec.gov/Archives/edgar/data/1382574/000149315225011152/ex99-1.htm",
         label="Scienture Holdings release (8-K Exhibit 99.1), March 18, 2025",
         head_name="Scienture Holdings release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved SCN-102, one of the products being "
                 "developed by Scienture, LLC"],
         extra=("The FDA's letter lists the other two uses: \u201cReduction of the risk of stroke in patients with "
                "hypertension and left ventricular hypertrophy\u201d and \u201cTreatment of diabetic nephropathy with "
                "an elevated serum creatinine and proteinuria\u201d in patients with type 2 diabetes and a history of "
                "hypertension. It is addressed to Scienture LLC.")),
    dict(t="FSNUY", day="2025-03-26", fda="2025-03-25", company="Fresenius SE & Co. KGaA", cap="Large",
         drug="Conexxence / Bomyntra (denosumab-bnht)",
         indication="Osteoporosis and bone-loss uses (Conexxence); skeletal-related events, giant cell tumor of "
                    "bone, hypercalcemia of malignancy (Bomyntra)",
         verb="approved", what="Conexxence (denosumab-bnht), biosimilar to Prolia, and Bomyntra (denosumab-bnht), "
                              "biosimilar to Xgeva",
         h1g="FDA approval of denosumab biosimilars",
         row="CONEXXENCE and BOMYNTRA (denosumab-bnht), biosimilars to Prolia and Xgeva",
         record="BLA 761398 original application 1", letter=L25 + "761398Orig1s000ltr.pdf",
         src="https://www.fresenius-kabi.com/news/fda-approval-for-denosumab-biosimilars",
         label="Fresenius Kabi release, March 26, 2025", head_name="Fresenius Kabi release",
         quotes=["received FDA approval for all indications of the reference products"],
         extra=("The FDA's letter is addressed to Fresenius Kabi USA, LLC; the release says \u201cFresenius Kabi is "
                "an operating company of the Fresenius Group\u201d.")),
    dict(t="GEHC", day="2025-05-13", fda="2025-05-09", company="GE HealthCare Technologies Inc.", cap="Large",
         drug="Optison (perflutren protein-type A microspheres)",
         indication="Ultrasound enhancing agent for echocardiography, pediatric patients added",
         verb="approved", what="a supplemental application that expands the OPTISON (perflutren protein-type A "
                              "microspheres) indication to include pediatric patients",
         h1g="FDA approval for pediatric patients",
         row="OPTISON (perflutren protein-type A microspheres), pediatric echocardiography",
         record="NDA 020899 supplement 25", letter=L25 + "020899Orig1s025ltr.pdf",
         src="https://www.gehealthcare.com/about/newsroom/press-releases/ge-healthcare-announces-fda-approval-of-"
             "pediatric-indication-for-optison-ultrasound-enhancing-agent",
         label="GE HealthCare release, May 13, 2025", head_name="GE HealthCare release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved a pediatric indication",
                 "indicated for use in adult and pediatric patients with suboptimal echocardiograms"]),
    dict(t="GEHC", day="2025-06-24", fda="2025-06-23", company="GE HealthCare Technologies Inc.", cap="Large",
         drug="Vizamyl (flutemetamol F 18)",
         indication="PET imaging of amyloid; selection of patients for amyloid beta-directed therapy",
         verb="approved", what="a supplemental application adding a new VIZAMYL (flutemetamol F 18) indication: use "
                              "for selection of patients who are indicated for amyloid beta-directed therapy",
         h1g="FDA approval of a therapy-selection indication",
         row="VIZAMYL (flutemetamol F 18), selection of patients for amyloid beta-directed therapy",
         record="NDA 203137 supplement 24", letter=L25 + "203137Orig1s024ltr.pdf",
         src="https://investor.gehealthcare.com/node/11231/pdf",
         label="GE HealthCare release, June 24, 2025", head_name="GE HealthCare release",
         quotes=["The FDA has approved an updated label for Vizamyl (flutemetamol F 18 injection)"],
         extra=("The FDA's letter says the supplement also adds \u201cthe use of quantitative image analysis\u201d to "
                "the label's image interpretation section.")),
    dict(t="HKMPY", day="2025-07-02", fda="2025-06-27", company="Hikma Pharmaceuticals PLC", cap="Mid",
         drug="Tyzavan (vancomycin injection)",
         indication="Septicemia, infective endocarditis, skin and skin structure, bone and lower respiratory tract "
                    "infections, adults and pediatric patients 1 month and older",
         verb="approved", what="a reformulation of Tyzavan (vancomycin injection) that removes the excipient "
                              "polyethylene glycol 400 and removes the boxed warning from the prescribing "
                              "information; its uses are unchanged",
         h1g="FDA approval of a reformulation",
         row="TYZAVAN (vancomycin injection), reformulation without PEG 400, boxed warning removed",
         record="NDA 211962 supplement 17", letter=L25 + "211962Orig1s017ltr.pdf",
         src="https://www.hikma.com/news/hikma-receives-fda-approval-for-tyzavan-vancomycin-injection-usp-in-the-us/",
         label="Hikma release, July 2, 2025", head_name="Hikma release",
         quotes=["today announced the approval of a novel formulation of the first-of-its-kind, ready-to-infuse "
                 "formulation of vancomycin"],
         extra=("The FDA's letter: \u201cThis Prior Approval sNDA provides for a reformulation of the drug product "
                "(removal of the excipient polyethylene glycol 400 [PEG 400] from the formulation).\u201d")),
    dict(t="HKMPY", day="2025-09-29", fda="2025-09-26", company="Hikma Pharmaceuticals PLC", cap="Mid",
         drug="Enoby / Xtrenbo (denosumab-qbde)",
         indication="Denosumab biosimilars referencing Prolia and Xgeva",
         verb="approved", what="Enoby (denosumab-qbde) as a biosimilar to Prolia, in a letter whose license covers "
                              "Enoby and Xtrenbo (denosumab-qbde), the Xgeva biosimilar",
         h1g="FDA approval of denosumab biosimilars",
         row="ENOBY and XTRENBO (denosumab-qbde), biosimilars to Prolia and Xgeva",
         record="BLA 761439 original application 1", letter=L25 + "761439Orig1s000ltr.pdf",
         src="https://www.hikma.com/news/hikma-and-richter-receive-fda-approval-for-denosumab-biosimilars-enobytm-"
             "denosumab-qbde-and-xtrenbotm-denosumab-qbde-referencing-prolia-and-xgeva-respectively/",
         label="Hikma and Gedeon Richter release, September 29, 2025", head_name="Hikma and Gedeon Richter release",
         quotes=["has granted approval for the Biologics License Applications (BLA)"],
         extra=("The FDA's letter: \u201cUnder this license, you are authorized to manufacture Enoby (denosumab-qbde) "
                "and Xtrenbo (denosumab-qbde).\u201d Under the companies' agreement, Richter develops and "
                "manufactures the products and Hikma handles \u201cthe FDA registration and exclusive "
                "commercialization in the US\u201d.")),
    dict(t="GRFS", day="2025-12-19", fda="2025-12-16", company="Grifols, S.A.", cap="Mid",
         drug="Fesilty (fibrinogen, human-chmt)",
         indication="Acute bleeding episodes in congenital fibrinogen deficiency, adults and children",
         verb="licensed", what="FESILTY (fibrinogen, human-chmt) for acute bleeding episodes in pediatric and adult "
                              "patients with congenital fibrinogen deficiency, including hypo- or afibrinogenemia",
         h1g="FDA approval in congenital fibrinogen deficiency",
         row="FESILTY (fibrinogen, human-chmt), bleeding in congenital fibrinogen deficiency",
         record="STN 125833/0, a CBER original BLA approval", letter=CBER25, letter_label=CBER_LABEL,
         src="https://www.grifols.com/de/view-news/-/news/grifols-receives-us-fda-approval-for-new-fibrinogen-"
             "concentrate-fesiltytm-fibrinogen-human-chmt",
         label="Grifols release, December 19, 2025", head_name="Grifols release",
         quotes=["has been approved by the U.S. Food and Drug Administration for the treatment of acute bleeding "
                 "episodes"],
         extra="The FDA's list names the licensee as Grifols Therapeutics LLC. The release adds that FESILTY is not "
               "indicated for dysfibrinogenemia."),
]


def quotes(e):
    e_ = html.escape
    return " ".join(f"&ldquo;{e_(x)}&rdquo;" + ("" if x.endswith(".") else ".") for x in e["quotes"])


def spec(e):
    e_ = html.escape
    day, fda = e["day"], e["fda"]
    src_a = f"<a href=\"{e['src']}\" {A}>{e_(e['label'])}</a>"
    tail = (e.get("goal") or NO_GOAL) + ADDED
    lead = f"The FDA {e['verb']} {e['what']} on {long(fda)}"
    if day != fda:
        name = e.get("head_name") or e["label"].split(",")[0].split(" (")[0]
        head = f"{lead}; the {name} of {long(day)} announced it."
    else:
        head = f"{lead}."
    lt = e.get("letter_label") or "Drugs@FDA"
    note = (f"{e_(lead)} ({e_(e['record'])}, FDA action date {long(fda)}: <a href=\"{e['letter']}\" {A}>{e_(lt)}</a>)"
            f". {src_a}: {quotes(e)}")
    if e.get("extra"):
        note += " " + e_(e["extra"])
    for u, lbl, q in e.get("links") or []:
        note += f" <a href=\"{u}\" {A}>{e_(lbl)}</a>: &ldquo;{e_(q)}&rdquo;"
    note += tail
    s = {"ticker": e["t"], "date": day, "fda_action_date": fda if fda != day else None, "outcome": "Approved",
         "no_prices": True, "drug": e_(e["drug"]), "indication": e_(e["indication"]),
         "company": e_(e["company"]), "cap": e["cap"], "headline": e_(head),
         "h1": f'{e_(e["drug"])} <span class="g">{e_(e["h1g"])}</span>: {short(fda)}',
         "pdufa_note": note, "source": e["src"], "source_label": e_(e["label"])}
    if not s["fda_action_date"]:
        s.pop("fda_action_date")
    return s


def h1_text(e):
    return f'{e["drug"]} {e["h1g"]}: {short(e["fda"])}'


def main():
    import build_decision_page as bdp
    px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
    # 2027-01-02: nine of the ten are carried by PR 1097 (BiopharmCatalyst check thread); only SCPH stays here.
    D[:] = [e for e in D if e["t"] == "SCPH"]
    assert len({(e["t"], e["day"]) for e in D}) == len(D) == 1
    for e in D:   # build_breadcrumbs.py falls back to the slug for an h1 over 110 characters
        assert len(h1_text(e)) <= 110, (e["t"], e["day"], len(h1_text(e)))
    specs = []
    for e in D:
        s = spec(e)
        specs.append(s)
        slug = f"{e['t']}-{e['day']}"
        if not os.path.exists(os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")):
            bdp.build(s, px)
        else:
            print(f"  = /fda-decision/{slug}: page exists")
    io.open(os.path.join(HERE, SPEC), "w", encoding="utf-8").write(json.dumps(specs, indent=1, ensure_ascii=False)
                                                                   + "\n")

    # A release issued after the 4:00 PM ET close: the Announced key fact says so, the way INO-2026-10-30,
    # NVO-2026-03-26 and apply_1224zd_after_close_labels.py's pages do, and sync_decision_runup_chip.py then says the
    # move on that day's close does not include the reaction to the news.
    for e in D:
        if not e.get("after"):
            continue
        p = os.path.join(HERE, "pdufa_site_src", "fda-decision", f"{e['t']}-{e['day']}", "index.html")
        doc = io.open(p, encoding="utf-8").read()
        ann = f'<div class="kv"><span>Announced</span><b>{e["day"]}, {e["after"]}</b></div>'
        if ann in doc:
            continue
        m = re.search(r'<div class="kv"><span>Announced</span><b>[^<]*</b></div>', doc)
        if m:
            doc = doc[:m.start()] + ann + doc[m.end():]
        else:
            m = re.search(r'<div class="kv"><span>FDA decision date</span><b>[^<]*</b></div>', doc)
            assert m, e["t"]
            doc = doc[:m.end()] + ann + doc[m.end():]
        io.open(p, "w", encoding="utf-8", newline="").write(doc)
        print(f"  /fda-decision/{e['t']}-{e['day']}: announced {e['after']}")

    # /decisions rows, into the 2025 block (fix_decisions_order.py sorts each year block and recounts it)
    dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
    dh = io.open(dpath, encoding="utf-8").read()
    added = 0
    for e in D:
        slug = f"{e['t']}-{e['day']}"
        if f'href="/fda-decision/{slug}"' in dh:
            m = re.search(r'(<a class="row" href="/fda-decision/' + re.escape(slug)
                          + r'">(?:(?!</a>).)*?<div class="d"><span class="ok">Approved</span>: )((?:(?!</a>).)*?)'
                          + r'(</div></a>)', dh)
            if m and m.group(2) != html.escape(e["row"]):
                dh = dh[:m.start(2)] + html.escape(e["row"]) + dh[m.end(2):]
                added += 1
            continue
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

    # The FDA's own action day for each page, as the archive records it (sync_archive_fda_dates.py keeps an entry
    # that carries a date and a basis).
    apath = os.path.join(HERE, "_fda_action_archive.json")
    arch = json.load(io.open(apath, encoding="utf-8"))
    na = 0
    for e in D:
        slug = f"{e['t']}-{e['day']}"
        cur = arch.get(slug) or {}
        if (cur.get("date") == e["fda"] and cur.get("basis") and cur.get("source_url") == e["letter"]
                and cur.get("name") == e["drug"] and cur.get("record") == e["record"]):
            continue
        cber = "CBER" in e["record"]
        arch[slug] = {"basis": (f"OMW {TODAY}: " + ("FDA CBER record read" if cber else "Drugs@FDA record read")
                                + f" ({ME})"),
                      "checked": TODAY, "date": e["fda"], "name": e["drug"], "oc": "Approved",
                      "record": e["record"], "source_url": e["letter"]}
        na += 1
    if na:
        arch = dict(sorted(arch.items()))
        io.open(apath, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False) + "\n")
        print(f"  _fda_action_archive.json: {na} FDA action days recorded")

    cpath = os.path.join(HERE, "_corrections.json")
    craw = io.open(cpath, encoding="utf-8").read()
    cor = json.loads(craw)
    n = 0
    for e in D:
        page = f"/fda-decision/{e['t']}-{e['day']}"
        brand = e["drug"].split(" (")[0]
        was = (f"The decision archive (/decisions, from January 2025) had no entry for the FDA's {long(e['fda'])} "
               f"approval of {brand} ({e['company']}), so /decisions and the 2025 counts left it out.")
        now = (f"Added: the FDA {e['verb']} {e['what']} on {long(e['fda'])} ({e['record']}); {e['label']}. "
               f"The decision has its own page at {page} and a row on /decisions.")
        source = (f"{e.get('letter_label') or 'Drugs@FDA'}: {e['letter']}; {e['label']}: {e['src']}"
                  + "".join(f"; {lbl}: {u}" for u, lbl, _ in e.get("links") or []))
        new = {"date": TODAY, "page": page, "was": was, "now": now, "source": source}
        old = [x for x in cor["entries"] if x.get("page") == page and "decision archive" in x.get("was", "")]
        if old:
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

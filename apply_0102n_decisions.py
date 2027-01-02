# -*- coding: utf-8 -*-
"""apply_0102n_decisions.py -- posts 12 FDA approvals of 2025 that the decision archive (/decisions, from Jan 2025)
never carried, each with its own /fda-decision page, its /decisions row, an _fda_action_archive.json entry and a
/corrections entry (idempotent). Built the same way as apply_0101e_decisions.py and apply_0102g_decisions.py.

They are the 2025 approvals runup_study_decision_sources.json holds with in_study true and no page. Each page is keyed
on the same day as its study row (the day the approval was public) and shows the FDA's own action day beside it. Drug,
indication and market-cap tier are the study's.

Every fact was read again at its source on 2027-01-02 Eastern (RULE 1: FDA action dates are calendar days as the FDA
prints them; release times are as the wire prints them):

  AZN   Calquence   NDA 210259 S-011 / 216387 S-005  FDA 2025-01-16  FDA notice Jan 16; AstraZeneca release Jan 17
  BVNRY Vimkunya    STN 125820/0 (CBER)              FDA 2025-02-14  Bavarian Nordic release Feb 14, 17:27 ET
  OPHLY Romvimza    NDA 219304 ORIG                  FDA 2025-02-14  Ono release Feb 14; the Business Wire copy on
                                                                     Ritzau is stamped Feb 15 00:50 CET = 6:50 PM ET
  SCNX  Arbli       NDA 218772 ORIG                  FDA 2025-03-13  Scienture Holdings 8-K ex 99.1, Mar 18
  FSNUY Conexxence / Bomyntra  BLA 761398 ORIG-1     FDA 2025-03-25  Fresenius Kabi release Mar 26
  GEHC  Optison     NDA 020899 S-025                 FDA 2025-05-09  GE HealthCare release May 13
  GEHC  Vizamyl     NDA 203137 S-024                 FDA 2025-06-23  GE HealthCare release Jun 24
  HKMPY Tyzavan     NDA 211962 S-017                 FDA 2025-06-27  Hikma release Jul 2
  AZN   Koselugo    NDA 213756 S-005                 FDA 2025-09-10  FDA notice Sep 10
  AZN   Airsupra    NDA 214070 S-001                 FDA 2025-09-15  AstraZeneca release Sep 18 (the letter was
                                                                     corrected Sep 16; effective date stays Sep 15)
  HKMPY Enoby / Xtrenbo  BLA 761439 ORIG-1           FDA 2025-09-26  Hikma and Richter release Sep 29
  GRFS  Fesilty     STN 125833/0 (CBER)              FDA 2025-12-16  Grifols release Dec 19

Held: Furoscix in chronic kidney disease (SCPH-2025-03-06, NDA 209988 S-003). scPharmaceuticals was bought by MannKind
and no longer trades, and only companies that trade get a new page. The two Rexulti PTSD complete response letters
(HLUYY- and OTSKY-2025-09-22) need tests/test_crl_company_announced.py's PINNED list changed; no test is changed here.

Still trading (checked 2027-01-02, quotes of Dec 31, 2026): all eight companies. BVNRY, OPHLY, FSNUY and HKMPY are
over-the-counter ADRs, as OPHLY-2026-12-03 already is in the archive.

Duplicates checked: no page of the same ticker within 45 days names the same drug (AZN-2025-01-17 is Datroway,
AZN-2025-01-27 is Enhertu; AZN-2025-11-20 is Koselugo's separate approval in adults, 71 days after this one), and no
dataset PDUFA row carries these decisions, so no early or late margin is given. Built with no_prices. Facts only; not
investment advice.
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
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
TODAY = "2027-01-02"   # the Eastern day these pages were made (RULE 1)
ME = "apply_0102n_decisions.py"
SPEC = "decision_pages_0102n_missed_2025.json"


def long(d):
    return f"{MONTHS[int(d[5:7])]} {int(d[8:10])}, {d[:4]}"


def short(d):
    return f"{MONTHS[int(d[5:7])][:3]} {int(d[8:10])}, {d[:4]}"


# key = run-up study row (ticker, public day). drug / indication are the study row's, verbatim.
D = [
    dict(t="AZN", day="2025-01-16", fda="2025-01-16", company="AstraZeneca", cap="Large",
         drug="Calquence (acalabrutinib)",
         indication="Previously untreated mantle cell lymphoma, with bendamustine and rituximab, transplant-ineligible adults",
         verb="approved", what="CALQUENCE (acalabrutinib) with bendamustine and rituximab for adults with previously untreated "
                              "mantle cell lymphoma who are ineligible for autologous hematopoietic stem cell "
                              "transplantation",
         h1g="FDA approval, first-line mantle cell", row="CALQUENCE (acalabrutinib), previously untreated mantle cell "
                                                         "lymphoma",
         record="NDA 210259 supplement 11 and NDA 216387 supplement 5",
         letter=L25 + "210259Orig1s011;216387Orig1s005ltr.pdf",
         src="https://www.fda.gov/drugs/resources-information-approved-drugs/fda-approves-acalabrutinib-bendamustine-and-rituximab-previously-untreated-mantle-cell-lymphoma",
         label="FDA notice, January 16, 2025",
         quotes=["On January 16, 2025, the Food and Drug Administration granted traditional approval to acalabrutinib "
                 "(Calquence, AstraZeneca)"],
         ann_src="https://www.businesswire.com/news/home/20250117223765/en/",
         ann_label="AstraZeneca release (Business Wire), January 17, 2025",
         ann_quote="additionally converts CALQUENCE\u2019s accelerated approval to a full approval",
         extra="That conversion covers adults with mantle cell lymphoma who have had at least one prior therapy, an "
               "accelerated approval first granted in October 2017."),
    dict(t="BVNRY", day="2025-02-14", fda="2025-02-14", company="Bavarian Nordic A/S", cap="Small",
         drug="Vimkunya (Chikungunya Vaccine, Recombinant)",
         indication="Prevention of chikungunya disease, 12 years and older",
         verb="approved", what="VIMKUNYA (Chikungunya Vaccine, Recombinant) for the prevention of disease caused by "
                              "chikungunya virus in people 12 years of age and older",
         h1g="FDA approval from age 12", row="VIMKUNYA (Chikungunya Vaccine, Recombinant), ages 12 and older",
         record="STN 125820/0, a CBER original BLA approval", letter=CBER25,
         letter_label="FDA CBER, 2025 biological license application approvals",
         src="https://www.globenewswire.com/news-release/2025/02/14/3026914/0/en/Bavarian-Nordic-Receives-U-S-FDA-Approval-of-Chikungunya-Vaccine-for-Persons-Aged-12-and-Older.html",
         label="Bavarian Nordic release (GlobeNewswire), February 14, 2025, 17:27 ET",
         after="5:27 PM ET, after the close",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved VIMKUNYA\u2122 (Chikungunya Vaccine, "
                 "Recombinant) for injection",
                 "A Tropical Disease Priority Review Voucher was awarded to the Company upon approval."],
         extra="The release was issued after the US market close."),
    dict(t="OPHLY", day="2025-02-14", fda="2025-02-14", company="Ono Pharmaceutical Co., Ltd.", cap="Mid",
         drug="Romvimza (vimseltinib)",
         indication="Adults with symptomatic tenosynovial giant cell tumor (TGCT)",
         verb="approved", what="ROMVIMZA (vimseltinib) capsules for adults with symptomatic tenosynovial giant cell tumor for "
                              "which surgical resection will potentially cause worsening functional limitation or "
                              "severe morbidity",
         h1g="FDA approval in TGCT", row="ROMVIMZA (vimseltinib), symptomatic tenosynovial giant cell tumor",
         record="NDA 219304 original application", letter=L25 + "219304Orig1s000ltr.pdf",
         src="https://www.businesswire.com/news/home/20250214768549/en/",
         label="Ono Pharmaceutical release (Business Wire), February 14, 2025",
         after="6:50 PM ET, after the close",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved ROMVIMZA\u2122 (vimseltinib), a kinase "
                 "inhibitor"],
         extra="ROMVIMZA was developed by Deciphera Pharmaceuticals, a wholly owned subsidiary of Ono, and the FDA's "
               "letter is addressed to Deciphera. The release's copy on the Ritzau newswire is stamped 00:50 Central "
               "European Time on February 15, which is 6:50 PM ET on February 14, after the US market close."),
    dict(t="SCNX", day="2025-03-18", fda="2025-03-13", company="Scienture Holdings, Inc.", cap="Nano",
         drug="Arbli (losartan potassium) oral suspension",
         indication="Hypertension in adults and children over 6; stroke risk reduction in hypertension with left ventricular hypertrophy; diabetic nephropathy",
         verb="approved", what="ARBLI (losartan potassium) oral suspension, 10 mg/mL, for hypertension in adults and children "
                              "over 6, stroke risk reduction in hypertension with left ventricular hypertrophy, and "
                              "diabetic nephropathy in certain patients with type 2 diabetes",
         h1g="FDA approval as an oral suspension", row="ARBLI (losartan potassium) oral suspension, 10 mg/mL",
         record="NDA 218772 original application", letter=L25 + "218772Orig1s000ltr.pdf",
         src="https://www.sec.gov/Archives/edgar/data/1382574/000149315225011152/ex99-1.htm",
         label="Scienture Holdings release (SEC 8-K Exhibit 99.1), March 18, 2025", head_name="Scienture Holdings release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved SCN-102, one of the products being developed "
                 "by Scienture, LLC"]),
    dict(t="FSNUY", day="2025-03-26", fda="2025-03-25", company="Fresenius SE & Co. KGaA", cap="Large",
         drug="Conexxence / Bomyntra (denosumab-bnht)",
         indication="Osteoporosis and bone-loss uses (Conexxence); skeletal-related events, giant cell tumor of bone, hypercalcemia of malignancy (Bomyntra)",
         verb="approved", what="Conexxence (denosumab-bnht) and Bomyntra (denosumab-bnht) as biosimilars to Prolia and "
                              "Xgeva",
         h1g="FDA biosimilar approvals", row="Conexxence and Bomyntra (denosumab-bnht), biosimilars to Prolia and Xgeva",
         record="BLA 761398 original application", letter=L25 + "761398Orig1s000ltr.pdf",
         src="https://www.fresenius-kabi.com/news/fda-approval-for-denosumab-biosimilars",
         label="Fresenius Kabi release, March 26, 2025", head_name="Fresenius Kabi release",
         quotes=["are approved for all indications of the reference products"],
         extra="Fresenius Kabi is the Fresenius company that holds the license."),
    dict(t="GEHC", day="2025-05-13", fda="2025-05-09", company="GE HealthCare Technologies Inc.", cap="Large",
         drug="Optison (perflutren protein-type A microspheres)",
         indication="Ultrasound enhancing agent for echocardiography, pediatric patients added",
         verb="approved", what="an expansion of the OPTISON (perflutren protein-type A microspheres) indication to include "
                              "pediatric patients",
         h1g="FDA approval for children", row="OPTISON (perflutren protein-type A microspheres), pediatric patients "
                                              "added",
         record="NDA 020899 supplement 25", letter=L25 + "020899Orig1s025ltr.pdf",
         src="https://www.gehealthcare.com/about/newsroom/press-releases/ge-healthcare-announces-fda-approval-of-pediatric-indication-for-optison-ultrasound-enhancing-agent",
         label="GE HealthCare release, May 13, 2025", head_name="GE HealthCare release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved a pediatric indication for the "
                 "company\u2019s Optison\u2122"]),
    dict(t="GEHC", day="2025-06-24", fda="2025-06-23", company="GE HealthCare Technologies Inc.", cap="Large",
         drug="Vizamyl (flutemetamol F 18)",
         indication="PET imaging of amyloid; selection of patients for amyloid beta-directed therapy",
         verb="approved", what="a Vizamyl (flutemetamol F 18) label update that adds the selection of patients for amyloid "
                              "beta-directed therapy, adds quantitative image analysis and removes the limitations of "
                              "use",
         h1g="FDA label update with a new use", row="Vizamyl (flutemetamol F 18), label update for selecting patients "
                                                    "for therapy",
         record="NDA 203137 supplement 24", letter=L25 + "203137Orig1s024ltr.pdf",
         src="https://investor.gehealthcare.com/node/11231/pdf",
         label="GE HealthCare release, June 24, 2025", head_name="GE HealthCare release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved an updated label"]),
    dict(t="HKMPY", day="2025-07-02", fda="2025-06-27", company="Hikma Pharmaceuticals PLC", cap="Mid",
         drug="Tyzavan (vancomycin injection)",
         indication="Septicemia, infective endocarditis, skin and skin structure, bone and lower respiratory tract infections, adults and pediatric patients 1 month and older",
         verb="approved", what="TYZAVAN (vancomycin injection), a reformulated ready-to-infuse vancomycin, for septicemia, "
                              "infective endocarditis and skin, bone and lower respiratory tract infections in adults "
                              "and children 1 month and older",
         h1g="FDA approval of a new formulation", row="TYZAVAN (vancomycin injection), reformulated ready-to-infuse "
                                                      "vancomycin",
         record="NDA 211962 supplement 17", letter=L25 + "211962Orig1s017ltr.pdf",
         src="https://www.hikma.com/news/hikma-receives-fda-approval-for-tyzavan-vancomycin-injection-usp-in-the-us/",
         label="Hikma release, July 2, 2025", head_name="Hikma release",
         quotes=["Hikma receives FDA approval for TYZAVAN\u2122 (Vancomycin Injection, USP) in the US"],
         extra="The FDA's letter says the supplement \u201cprovides for a reformulation of the drug product\u201d, "
               "removing the excipient polyethylene glycol 400."),
    dict(t="AZN", day="2025-09-10", fda="2025-09-10", company="AstraZeneca", cap="Large",
         drug="Koselugo (selumetinib)",
         indication="Pediatric patients 1 year and older with NF1 with symptomatic, inoperable plexiform neurofibromas",
         verb="approved", what="KOSELUGO (selumetinib) granules and capsules for pediatric patients 1 year of age and older "
                              "with neurofibromatosis type 1 who have symptomatic, inoperable plexiform neurofibromas",
         h1g="FDA approval from age 1", row="KOSELUGO (selumetinib), NF1 plexiform neurofibromas, ages 1 and older",
         record="NDA 213756 supplement 5", letter=L25 + "213756Orig1s005ltr.pdf",
         src="https://www.fda.gov/drugs/resources-information-approved-drugs/fda-approves-selumetinib-pediatric-patients-1-year-age-and-older-neurofibromatosis-type-1",
         label="FDA notice, September 10, 2025",
         quotes=["On September 10, 2025, the Food and Drug Administration approved selumetinib (KOSELUGO, AstraZeneca "
                 "Pharmaceuticals LP) granules and capsules for pediatric patients 1 year of age and older"]),
    dict(t="AZN", day="2025-09-18", fda="2025-09-15", company="AstraZeneca", cap="Large",
         drug="Airsupra (albuterol and budesonide)",
         indication="As-needed treatment or prevention of bronchoconstriction and to reduce the risk of exacerbations in asthma, age 18 and older (unchanged)",
         verb="approved", what="a label update for AIRSUPRA (albuterol and budesonide), an as-needed asthma inhaler, that "
                              "adds the results of the BATURA trial against albuterol",
         h1g="FDA label update with BATURA data", row="AIRSUPRA (albuterol and budesonide), label update with BATURA "
                                                      "trial results",
         record="NDA 214070 supplement 1", letter=L25 + "214070Orig1s001correctedltr.pdf",
         src="https://www.businesswire.com/news/home/20250918003238/en",
         label="AstraZeneca release (Business Wire), September 18, 2025", head_name="AstraZeneca release",
         quotes=["The US Food and Drug Administration (FDA) has approved a supplemental new drug application (sNDA) for "
                 "AIRSUPRA"],
         extra="The approved use is unchanged. The FDA reissued its letter on September 16 to correct an error and "
               "says \u201cThe effective date will remain September 15, 2025, the date of the original letter.\u201d"),
    dict(t="HKMPY", day="2025-09-29", fda="2025-09-26", company="Hikma Pharmaceuticals PLC", cap="Mid",
         drug="Enoby / Xtrenbo (denosumab-qbde)",
         indication="Denosumab biosimilars referencing Prolia and Xgeva",
         verb="approved", what="Enoby (denosumab-qbde) and Xtrenbo (denosumab-qbde) as biosimilars to Prolia and Xgeva",
         h1g="FDA biosimilar approvals", row="Enoby and Xtrenbo (denosumab-qbde), biosimilars to Prolia and Xgeva",
         record="BLA 761439 original application", letter=L25 + "761439Orig1s000ltr.pdf",
         src="https://www.hikma.com/news/hikma-and-richter-receive-fda-approval-for-denosumab-biosimilars-enobytm-denosumab-qbde-and-xtrenbotm-denosumab-qbde-referencing-prolia-and-xgeva-respectively/",
         label="Hikma and Gedeon Richter release, September 29, 2025", head_name="Hikma and Gedeon Richter release",
         quotes=["the U.S. Food and Drug Administration (FDA) has granted approval for the Biologics License "
                 "Applications (BLA) of their biosimilar denosumab products"],
         extra="The FDA's letter is addressed to Hikma Pharmaceuticals USA Inc."),
    dict(t="GRFS", day="2025-12-19", fda="2025-12-16", company="Grifols SA", cap="Mid",
         drug="Fesilty (fibrinogen, human-chmt)",
         indication="Acute bleeding episodes in congenital fibrinogen deficiency, adults and children",
         verb="approved", what="FESILTY (fibrinogen, human-chmt) for acute bleeding episodes in pediatric and adult patients "
                              "with congenital fibrinogen deficiency",
         h1g="FDA approval in fibrinogen deficiency", row="FESILTY (fibrinogen, human-chmt), congenital fibrinogen "
                                                         "deficiency",
         record="STN 125833/0, a CBER original BLA approval", letter="https://www.fda.gov/media/190222/download",
         letter_label="FDA CBER approval letter, December 16, 2025",
         src="https://www.grifols.com/de/view-news/-/news/grifols-receives-us-fda-approval-for-new-fibrinogen-concentrate-fesiltytm-fibrinogen-human-chmt",
         label="Grifols release, December 19, 2025", head_name="Grifols release",
         quotes=["has been approved by the U.S. Food and Drug Administration for the treatment of acute bleeding "
                 "episodes in pediatric and adult patients with congenital fibrinogen deficiency (CFD)"]),
]


def quotes(e):
    e_ = html.escape
    return " ".join(f"&ldquo;{e_(x)}&rdquo;" + ("" if x.endswith(".") else ".") for x in e["quotes"])


def spec(e):
    e_ = html.escape
    day, fda = e["day"], e["fda"]
    src_a = f"<a href=\"{e['src']}\" {A}>{e_(e['label'])}</a>"
    tail = (" No PDUFA goal date for this application was on pdufa.bio's calendar, so no early or late margin is "
            "given. This decision was added to the decision archive after the fact (see "
            "<a href=\"/corrections\">corrections</a>).")
    lead = f"The FDA {e['verb']} {e['what']} on {long(fda)}"
    if day != fda:
        name = e.get("head_name") or e["label"].split(",")[0].split(" (")[0]
        head = f"{lead}; the {name} of {long(day)} announced it."
    else:
        head = f"{lead}."
    lt = e.get("letter_label") or "Drugs@FDA"
    note = (f"{e_(lead)} ({e_(e['record'])}, FDA action date {long(fda)}: <a href=\"{e['letter']}\" {A}>{e_(lt)}</a>)"
            f". {src_a}: {quotes(e)}")
    if e.get("ann_src"):
        note += f" <a href=\"{e['ann_src']}\" {A}>{e_(e['ann_label'])}</a>: &ldquo;{e_(e['ann_quote'])}&rdquo;"
    if e.get("extra"):
        note += " " + e_(e["extra"])
    note += tail
    s = {"ticker": e["t"], "date": day, "fda_action_date": fda if fda != day else None, "outcome": "Approved",
         "no_prices": True, "drug": e_(e["drug"]), "indication": e_(e["indication"]),
         "company": e_(e["company"]), "cap": e["cap"], "headline": e_(head),
         "h1": f'{e_(e["drug"])} <span class="g">{e_(e["h1g"])}</span>: {short(fda)}',
         "pdufa_note": note, "source": e["src"], "source_label": e_(e["label"])}
    if not s["fda_action_date"]:
        s.pop("fda_action_date")
    return s


def main():
    import build_decision_page as bdp
    px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
    assert len({(e["t"], e["day"]) for e in D}) == len(D) == 12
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
        arch[slug] = {"basis": (f"{TODAY}: " + ("FDA CBER record read" if cber else "Drugs@FDA record read")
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
                  + (f"; {e['ann_label']}: {e['ann_src']}" if e.get("ann_src") else ""))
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

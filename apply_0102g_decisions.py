# -*- coding: utf-8 -*-
"""apply_0102g_decisions.py -- posts 8 FDA approvals of 2026 that the decision archive (/decisions, from Jan 2025)
never carried, each with its own /fda-decision page, its /decisions row, an _fda_action_archive.json entry and a
/corrections entry (idempotent).

Found 2027-01-02 Eastern by the OMW decisions pass, which compared the FDA's own 2026 lists and the run-up study's
sourced decisions with the archive:
  * CDER's Novel Drug Approvals for 2026 (_fda_novel_approvals.json, read 2027-01-02, FDA content current as of
    2026-12-21): all 61 checked. Every one with a US-traded sponsor has a page. The 8 without one have no US-listed
    sponsor on the FDA's action day: Adquey (Acrotech Biopharma), Loargys (Immedica Pharma AB), Zaynich (Wockhardt Bio
    AG), Cypsedo (Haisco), Lyrfigtu (Elevar; Relay Therapeutics is the licensor, as MRUS-2026-05-08 Bizengri was left
    out for a private commercial partner), Emcitate (Rare Thyroid, an Egetis Therapeutics subsidiary listed on Nasdaq
    Stockholm; ANI's offer for Egetis came Nov 5, 2026, after the Sep 28 approval and is not closed), Hovilpri
    (Aicuris, owned by Asahi Kasei since Apr 20, 2026; Tokyo-listed, no ticker on pdufa.bio) and Lembaz (Mandos).
    AQNEURSA's ataxia-telangiectasia supplement (Sep 18, 2026) was IntraBio's, private then (Shionogi agreed to buy it
    Oct 5, 2026).
  * CBER's 2026 Biological License Application Approvals (content current as of 11/30/2026): 11 rows; every US-listed
    sponsor's approval has a page except EZPLAZ (Teleflex), posted here. Orca Bio (TREGZI) and Care Plasma are
    private; Grifols' Procleix Plasmodium Assay is a donor-screening test, not a PDUFA decision.
  * CBER's 2026 noteworthy BLA supplement approvals (15 rows): each US-listed sponsor's new use has a page; the rest
    are label updates the run-up study already read and left out (runup_study_decision_sources.json, in_study false).
  * runup_study_decision_sources.json: the 2026 decisions it holds with in_study true and no page. Kenvue's Tylenol
    with Naproxen (KVUE-2026-07-24) is not posted: Kimberly-Clark completed its purchase of Kenvue on Nov 2, 2026 and
    KVUE "ceased trading as of the market opening on November 2, 2026" (Kimberly-Clark 8-K Exhibit 99.1,
    https://www.sec.gov/Archives/edgar/data/0000055785/000110465926120990/tm2628636d1_ex99-1.htm). The two CRLs
    (SWOBY-2026-06-26 NASP, RDY-2026-12-21 DRL_AB) are records in crl_company_announced.json, so posting them needs
    tests/test_crl_company_announced.py's PINNED list changed; held, with no test changed.

Each page is keyed on the same day as its run-up study row (the day the approval was public, the way the archive keys
every page) and shows the FDA's own action day beside it. Drug and indication are written exactly as the study row
(pdufa_runup_bifrost_v2.csv) carries them, so the page and the study agree.

Every fact below was read at its source on 2027-01-02 Eastern (RULE 1: Drugs@FDA and CBER action dates are calendar
days as the FDA prints them; letter signature times are the FDA's, no zone printed; release times are as the wire
prints them, ET):

  TFX   EZPLAZ         STN 125702/0 (CBER)  FDA 2026-07-29  Teleflex release Jul 29, 2026 (Business Wire); FDA press
                                                           announcement Jul 29, 2026 (license to Vascular Solutions,
                                                           LLC, a subsidiary of Teleflex)
  UCBJY Zilbrysq       NDA 216834 S-015     FDA 2026-10-15  UCB release Oct 16, 2026 07:00 ET (PR Newswire; its body
                                                           dateline reads Oct. 20, 2026, and NeurologyLive's Oct 16,
                                                           2026 report cites UCB's release of Oct 16, 2026)
  ALC   Brytly         NDA 220341 ORIG      FDA 2026-10-16  Alcon release Oct 16, 2026 (Business Wire)
  FMS   Cienby         NDA 219455 ORIG      FDA 2026-10-19  Fresenius Medical Care release Oct 21, 2026 18:10 ET
  NVO   Awiqli         BLA 761326 S-001     FDA 2026-10-23  Novo Nordisk release Oct 23, 2026 14:21 ET
  NVO   Sogroya        BLA 761156 S-016     FDA 2026-11-20  Novo Nordisk release Nov 20, 2026 11:47 ET (S-017, same
                                                           letter, updates Section 14.1 only)
  NVO   Ozempic tabs   NDA 213051 S-032     FDA 2026-12-02  Novo Nordisk release Dec 2, 2026 18:27 ET (S-035, same
                                                           letter, renames the labeling from Rybelsus)
  SNY   Cablivi        BLA 761112 S-022     FDA 2026-12-18  Sanofi release Dec 22, 2026 08:00 ET (letter to Ablynx NV)

Still trading (checked 2027-01-02): none of the six is a target of a closed deal in acquisitions.json (Sanofi's
pending deal is as buyer of Insmed); Teleflex reported third quarter 2026 results and presented at the Piper Sandler
healthcare conference in December 2026. UCB (UCBJY) is an over-the-counter ADR, as UCBJY-2025-11-04 already is in the
archive.

Two releases came after the 4:00 PM ET close (Fresenius Medical Care 18:10 ET Oct 21; Novo Nordisk 18:27 ET Dec 2):
their pages' Announced key fact says "after the close", as NVO-2026-03-26 and the pages of
apply_1224zd_after_close_labels.py do, so the move row says it does not include the reaction.

Duplicates checked: no page of the same ticker within 45 days names the same drug (NVO-2026-03-26 is Awiqli's
original adult approval; NVO-2026-02-27 is a different Sogroya supplement; NVO-2026-12-17 is Glemway; SNY-2026-11-18
is Infilbray), and no dataset PDUFA row carries these decisions, so no early or late margin is given. Built with
no_prices (FMP over its allowance). Facts only; not investment advice.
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
L26 = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
CBER26 = ("https://www.fda.gov/vaccines-blood-biologics/development-approval-process-cber/"
          "2026-biological-license-application-approvals")
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
TODAY = "2027-01-02"   # the Eastern day these pages were made (RULE 1)
ME = "apply_0102g_decisions.py"
SPEC = "decision_pages_0102g_missed_2026.json"


def long(d):
    return f"{MONTHS[int(d[5:7])]} {int(d[8:10])}, {d[:4]}"


def short(d):
    return f"{MONTHS[int(d[5:7])][:3]} {int(d[8:10])}, {d[:4]}"


# key = run-up study row (ticker, public day). drug / indication are the study row's, verbatim.
D = [
    dict(t="TFX", day="2026-07-29", fda="2026-07-29", company="Teleflex Incorporated", cap="Mid",
         drug="EZPLAZ (freeze dried plasma)",
         indication="Transfusion in adults when plasma is needed and other plasma products are unavailable",
         verb="licensed", what="EZPLAZ Freeze Dried Plasma, the first freeze-dried plasma product licensed in the US, "
                               "for transfusion in adults when plasma is required and other plasma products are not "
                               "available",
         h1g="FDA approval, first US freeze-dried plasma", row="EZPLAZ Freeze Dried Plasma, first US-licensed "
                                                               "freeze-dried plasma",
         record="STN 125702/0, a CBER original BLA approval", letter=CBER26,
         letter_label="FDA CBER, 2026 biological license application approvals",
         src="https://www.businesswire.com/news/home/20260729569808/en/",
         label="Teleflex release (Business Wire), July 29, 2026", head_name="Teleflex release",
         quotes=["today announced it has received Biologics License Application (BLA) approval for EZPLAZ\u2122 "
                 "Freeze Dried Plasma"],
         ann_src="https://fda.gov/news-events/press-announcements/fda-licenses-first-ever-freeze-dried-plasma-product-us",
         ann_label="FDA press announcement, July 29, 2026",
         ann_quote="The FDA granted the biologics license to Vascular Solutions, LLC, a subsidiary of Teleflex."),
    dict(t="UCBJY", day="2026-10-16", fda="2026-10-15", company="UCB S.A.", cap="Large",
         drug="Zilbrysq (zilucoplan)",
         indication="Generalized myasthenia gravis, AChR antibody-positive adults (existing use)",
         verb="approved", what="a single-dose prefilled autoinjector presentation of ZILBRYSQ (zilucoplan), the first "
                              "self-administered once-daily autoinjector option for generalized myasthenia gravis",
         h1g="FDA approval of a self-injected autoinjector", row="ZILBRYSQ (zilucoplan), single-dose prefilled "
                                                                 "autoinjector for self-administration",
         record="NDA 216834 supplement 15", letter=L26 + "216834Orig1s015ltr.pdf",
         src="https://www.prnewswire.com/news-releases/ucb-announces-us-fda-approval-for-zilbrysq-zilucoplan-autoinjector-self-administration-for-adults-living-with-generalized-myasthenia-gravis-302911160.html",
         label="UCB release (PR Newswire), October 16, 2026, 07:00 ET", head_name="UCB release",
         quotes=["the U.S. Food and Drug Administration (FDA) has approved the first self-administered once-daily "
                 "autoinjector"],
         extra=("The FDA's letter, signed October 15, 2026, says the supplement \u201cprovides for a new presentation "
                "of a single-dose prefilled autoinjector\u201d; the use, adults with anti-acetylcholine receptor "
                "antibody-positive generalized myasthenia gravis, is unchanged.")),
    dict(t="ALC", day="2026-10-16", fda="2026-10-16", company="Alcon Inc.", cap="Large",
         drug="Brytly (apraclonidine)", indication="Eye redness due to minor eye irritations, OTC",
         verb="approved", what="BRYTLY (apraclonidine) ophthalmic solution, 0.125%, for nonprescription use to relieve "
                              "redness of the eye due to minor eye irritations",
         h1g="FDA approval as an over-the-counter eye drop", row="BRYTLY (apraclonidine) 0.125%, over-the-counter "
                                                                 "eye redness relief",
         record="NDA 220341 original application", letter=L26 + "220341Orig1s000ltr.pdf",
         src="https://www.businesswire.com/news/home/20261016454136/en/",
         label="Alcon release (Business Wire), October 16, 2026",
         quotes=["today announced that the U.S. Food and Drug Administration (FDA) has approved BRYTLY\u00ae Redness "
                 "Reliever Eye Drops."]),
    dict(t="FMS", day="2026-10-21", fda="2026-10-19", company="Fresenius Medical Care AG", cap="Large",
         drug="Cienby (sodium citrate)",
         indication="Regional citrate anticoagulation during continuous kidney replacement therapy, >=40 kg",
         verb="approved", what="Cienby (sodium citrate solution) for regional citrate anticoagulation during continuous "
                              "venovenous hemodialysis or hemodiafiltration in adults and pediatric patients weighing "
                              "at least 40 kg",
         h1g="FDA approval for citrate anticoagulation in CKRT", row="Cienby (sodium citrate solution), regional "
                                                                     "citrate anticoagulation in CKRT",
         record="NDA 219455 original application", letter=L26 + "219455Orig1s000ltr.pdf",
         src="https://www.prnewswire.com/news-releases/fresenius-medical-care-brings-kidney-care-innovation-to-critical-care-patients-with-us-launch-of-multifiltratepro-302916083.html",
         label="Fresenius Medical Care release (PR Newswire), October 21, 2026, 18:10 ET",
         head_name="Fresenius Medical Care release", after="6:10 PM ET, after the close",
         quotes=["On October 19, 2026, the U.S. Food and Drug Administration (FDA) cleared the multiFiltratePRO System "
                 "and approved Cienby"],
         extra="The release was issued after the US market close."),
    dict(t="NVO", day="2026-10-23", fda="2026-10-23", company="Novo Nordisk A/S", cap="Large",
         drug="Awiqli (insulin icodec-abae)", indication="Type 2 diabetes, pediatric patients 10 years and older",
         verb="approved", what="an expansion of the AWIQLI (insulin icodec-abae) indication to pediatric patients 10 "
                              "years of age and older with type 2 diabetes mellitus",
         h1g="FDA approval for children 10 and older", row="AWIQLI (insulin icodec-abae), type 2 diabetes in "
                                                           "children 10 and older",
         record="BLA 761326 supplement 1", letter=L26 + "761326Orig1s001ltr.pdf",
         src="https://www.prnewswire.com/news-releases/novos-awiqli-receives-fda-approval-as-the-first-and-only-once-weekly-insulin-for-children-10-years-of-age-and-older-with-type-2-diabetes-302918384.html",
         label="Novo Nordisk release (PR Newswire), October 23, 2026, 14:21 ET",
         quotes=["Novo Nordisk today announced that the US Food and Drug Administration (FDA) has approved Awiqli\u00ae",
                 "in children 10 years of age and older with type 2 diabetes"]),
    dict(t="NVO", day="2026-11-20", fda="2026-11-20", company="Novo Nordisk A/S", cap="Large",
         drug="Sogroya (somapacitan-beco)", indication="Growth failure in Turner syndrome, 2.5 years and older",
         verb="approved", what="SOGROYA (somapacitan-beco) for pediatric patients aged 2.5 years and older with growth "
                              "failure associated with Turner syndrome",
         h1g="FDA approval in Turner syndrome", row="SOGROYA (somapacitan-beco), growth failure in Turner syndrome, "
                                                    "ages 2.5 and older",
         record="BLA 761156 supplement 16", letter=L26 + "761156Orig1s016,s017ltr.pdf",
         src="https://www.prnewswire.com/news-releases/novos-sogroya-receives-fda-approval-as-the-first-and-only-once-weekly-long-acting-growth-hormone-for-children-with-turner-syndrome-ts-302947192.html",
         label="Novo Nordisk release (PR Newswire), November 20, 2026, 11:47 ET",
         quotes=["the US Food and Drug Administration (FDA) approved once-weekly Sogroya\u00ae (somapacitan-beco) "
                 "injection", "for children aged 2.5 years and older with growth failure associated with Turner "
                              "Syndrome (TS)"],
         extra="The same FDA letter approves supplement 17, which updates the label's clinical studies section with "
               "completed trial data."),
    dict(t="NVO", day="2026-12-02", fda="2026-12-02", company="Novo Nordisk A/S", cap="Large",
         drug="Ozempic tablets (oral semaglutide)",
         indication="Type 2 diabetes in adults (existing use); higher 25 mg dose",
         verb="approved", what="a 25 mg maintenance dose of OZEMPIC (semaglutide) tablets for adults with type 2 "
                              "diabetes",
         h1g="FDA approval of a 25 mg dose", row="OZEMPIC (semaglutide) tablets, 25 mg maintenance dose, type 2 "
                                                 "diabetes",
         record="NDA 213051 supplement 32", letter=L26 + "213051Orig1s032,%20213051Orig1s035ltr.pdf",
         src="https://www.prnewswire.com/news-releases/novos-ozempic-pill-the-only-glp-1-peptide-pill-for-adults-with-type-2-diabetes-now-fda-approved-in-higher-25-mg-dose-302956036.html",
         label="Novo Nordisk release (PR Newswire), December 2, 2026, 18:27 ET", after="6:27 PM ET, after the close",
         quotes=["the US Food and Drug Administration (FDA) has approved Ozempic\u00ae (semaglutide) tablets 25 mg"],
         extra=("The FDA's letter also approves supplement 35, labeling for Ozempic (semaglutide) tablets, and says the "
                "Rybelsus name \u201cwould be generally removed from the product labeling\u201d. The release was "
                "issued after the US market close.")),
    dict(t="SNY", day="2026-12-22", fda="2026-12-18", company="Sanofi", cap="Large",
         drug="Cablivi (caplacizumab-yhdp)",
         indication="Adults with acquired thrombotic thrombocytopenic purpura, with immunosuppressive therapy, with or "
                    "without plasma exchange",
         verb="approved", what="an expanded CABLIVI (caplacizumab-yhdp) indication for adults with acquired thrombotic "
                              "thrombocytopenic purpura, with immunosuppressive therapy, with or without plasma "
                              "exchange",
         h1g="FDA approval with or without plasma exchange", row="CABLIVI (caplacizumab-yhdp), aTTP with or without "
                                                                 "plasma exchange",
         record="BLA 761112 supplement 22", letter=L26 + "761112Orig1s022ltr.pdf",
         src="https://www.prnewswire.com/news-releases/sanofis-cablivi-approved-in-the-us-for-attpittp-with-or-without-plasma-exchange-in-adults-302973110.html",
         label="Sanofi release (PR Newswire), December 22, 2026, 08:00 ET", head_name="Sanofi release",
         quotes=["The US Food and Drug Administration (FDA) has approved the supplemental biologic license application "
                 "for CABLIVI", "with or without plasma exchange."],
         extra="The FDA's letter is addressed to Ablynx NV, the Sanofi company that holds the license."),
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
    assert len({(e["t"], e["day"]) for e in D}) == len(D) == 8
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

    # /decisions rows, into the 2026 block (fix_decisions_order.py sorts each year block and recounts it)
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
        i = dh.find('<div class="mhead">2026 &middot; ')
        assert i > 0, "2026 block missing"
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
               f"approval of {brand} ({e['company']}), so /decisions and the 2026 counts left it out.")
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

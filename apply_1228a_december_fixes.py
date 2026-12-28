# -*- coding: utf-8 -*-
"""apply_1228a_december_fixes.py -- OMW Dec 28, 2026: the December FDA decisions audit (idempotent).

Leads came from the OMW audit of FDA decisions dated Dec 1-27, 2026; every fact below was re-read at its source on
2026-12-28 (UTC) before it was written. RULE 1: FDA letters carry an e-signature time with no zone, so the site prints
calendar days only. Facts only; not investment advice.

1. NEW DECIDED ROW: VELEXBRU (tirabrutinib), Ono Pharmaceutical (OPHLY, its US OTC ADR) through Deciphera.
   Row pdufa_ophly_2026-12-18, goal Dec 18, 2026, Decided / Approved, dcd 2026-12-03, page /fda-decision/OPHLY-2026-12-03.
   Goal date. Deciphera release on the NDA's acceptance (Business Wire, February 17, 2026; the page prints no date, the
     URL and the trade press carry Feb 17):
       "The FDA has set an action date of December 18, 2026, under the Prescription Drug User Fee Act (PDUFA)."
       App type and filed indication, same sentence: "has accepted for filing the New Drug Application (NDA) under the
       accelerated approval pathway for tirabrutinib" ... "for the treatment of relapsed or refractory primary central
       nervous system lymphoma (R/R PCNSL)."
   FDA action day. FDA approval letter, NDA 219758, applicant Deciphera Pharmaceuticals, LLC, e-signed
     "12/03/2026 09:45:29 AM": "It is approved under accelerated approval pursuant to section 506(c) of the Federal Food,
     Drug, and Cosmetic Act". FDA Novel Drug Approvals for 2026, row "58. | Velexbru | tirabrutinib | 12/3/2026 | To
     treat adults with primary central nervous system lymphoma". FDA news release, December 03, 2026: "The U.S. Food and
     Drug Administration today granted accelerated approval to Velexbru (tirabrutinib)"; "The approval was granted to
     Deciphera Pharmaceuticals, LLC." Drugs@FDA via openFDA (_fda_approvals_months.json): NDA219758 ORIG-1, Type 1 New
     Molecular Entity, review priority STANDARD, 2026-12-03.
   Announcement. Deciphera release, "December 3, 2026 at 12:12 PM EST" (deciphera.com): the FDA "has granted
     accelerated approval to VELEXBRU(TM) (tirabrutinib)"; "VELEXBRU is a kinase inhibitor indicated for the treatment
     of adult patients with primary central nervous system lymphoma (PCNSL) who have received at least 1 prior line of
     therapy, including a high-dose methotrexate-based regimen."; "This indication is approved under accelerated
     approval based on response rate and durability of response."; Deciphera is "a member of Ono Pharmaceutical Co.,
     Ltd."
   The FDA acted 15 days before the goal. Ticker: Deciphera is not listed; OPHLY is Ono's US OTC ADR, the same kind of
   ticker the site uses for Otsuka (OTSKY), Shionogi (SGIOY) and Roche (RHHBY). Cap tier Mid: Ono's market cap was
   about JPY 1.18 trillion in October 2026 (stockanalysis.com), under the $10B Large line at any recent yen rate.
   Also: the /decisions row, the approvals ledger (_drug_approvals_confirmed.json), FAQ, decision page spec and page
   (built with no_prices, as for the other OTC ADR pages), and a /corrections entry.

2. STALE DATASET TEXT (public API /api/v1 only; no rendered date or outcome changes):
   PRAX pdufa_prax_2026-12-27. decision_source is the FDA's CRL (link_crl_letters.py sets it on every rebuild, so it
     stays), but decision_quote was Praxis's wording from its Dec 15, 2026 release (GlobeNewswire, 18:00 ET). The quote
     is now the letter's own words (download.open.fda.gov CRL_NDA221226_20261214.pdf, e-signed 12/14/2026): "We have
     concluded that this study is not an adequate and well-controlled study (21 CFR 314.126) capable of providing
     evidence of effectiveness of relutrigine in this population". Praxis's words move to announcement_quote, beside
     the row's announcement_url (the Praxis release). decision_note said the FDA action day "was not read"; it now gives
     the letter's day, December 14, 13 days before the December 27 goal (the page already says so).
   NVS pdufa_nvs_2026-12-15_khondaya_sjogrens. date_note ("neither names the FDA's action day") and decision_note
     ("Neither says on which day the FDA acted") now give the FDA's Novel Drug Approvals for 2026 day: "59. | Khondaya |
     ianalumab-bdux | 12/14/2026 |", the row's own fda_action_date.
   LLY pdufa_lly_2026-12-11_foundayo_t2d. date_note ("not an FDA-recorded action day") and decision_note ("not posted")
     now cite the FDA letter for NDA 220934 S-002 and S-008, e-signed "12/11/2026 02:32:02 PM".
   BMRN pdufa_bmrn_2026-12-11_pombiliti_adolescents. date_note and decision_note ("not found posted") now cite the FDA
     letter for NDA 215211 S-006 (Opfolda), e-signed "12/11/2026 02:20:08 PM".
   RHHBY pdufa_rhhby_2026-12-31_sle. decision_note ("the day will be taken from Drugs@FDA when the supplement posts")
     now gives Drugs@FDA, BLA 125486: "12/04/2026 | SUPPL-42 | ... Efficacy-New Indication".
   Each gets a /corrections entry dated 2026-12-28 under its decision page, worded as a fix to the published dataset.

3. /corrections entries for the /fda-approvals month pages that printed a blank product name ("the FDA approved ,
   Seasons Biotechnology (Taizhou) Co Ltd, NDA218328 ORIG-1"; Oct 2025: "the FDA approved , Merck Sharp And Dohme
   Llc, BLA761495 ORIG-1"). The builder fix is in build_fda_approvals_months.py (sentence()), guarded by
   tests/test_fda_approvals_month_names.py; the pages are rewritten by the next rebuild.

    python apply_1228a_december_fixes.py
"""
import datetime as dt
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
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DAY = "2026-12-28"

# ---------------------------------------------------------------- 1. VELEXBRU
SLUG, RID = "OPHLY-2026-12-03", "pdufa_ophly_2026-12-18"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/219758Orig1s000ltr.pdf"
NOVEL = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"
FDA_NR = ("https://www.fda.gov/news-events/press-announcements/"
          "fda-approval-delivers-new-treatment-option-adults-rare-brain-cancer")
REL = ("https://www.deciphera.com/news/us-fda-approves-deciphera-and-ono-pharmas-velexbrutm-tirabrutinib-treatment-"
       "primary-central")
GOAL = ("https://www.businesswire.com/news/home/20260217277627/en/Deciphera-Pharmaceuticals-Announces-U.S.-Food-and-"
        "Drug-Administration-Acceptance-for-Filing-of-New-Drug-Application-for-Tirabrutinib-in-Patients-with-Relapsed-"
        "or-Refractory-PCNSL")
NAME = "VELEXBRU (tirabrutinib) - primary central nervous system lymphoma (NDA, accelerated approval)"
IND = ("Adults with primary central nervous system lymphoma (PCNSL) who have received at least 1 prior line of therapy, "
       "including a high-dose methotrexate-based regimen (accelerated approval)")
IND_Q = ("VELEXBRU is a kinase inhibitor indicated for the treatment of adult patients with primary central nervous system "
         "lymphoma (PCNSL) who have received at least 1 prior line of therapy, including a high-dose methotrexate-based "
         "regimen.")
SEO = ("The FDA granted accelerated approval to VELEXBRU (tirabrutinib) on Dec 3, 2026 for adults with previously treated "
       "primary CNS lymphoma, 15 days before its Dec 18 goal date. Source: FDA.")


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")


def load_rows():
    src = io.open(P, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    return src, i, j, rows, src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)


def save_rows(src, i, j, rows, asc):
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])


src, i, j, rows, asc = load_rows()
if not any(r["id"] == RID for r in rows):
    rows.append({
        "id": RID, "t": "OPHLY", "company": "Ono Pharmaceutical Co., Ltd.", "d": "2026-12-18", "dp": "day",
        "name": NAME, "type": "PDUFA", "ta": "Oncology", "cap": "Mid", "st": "Decided", "oc": "Approved",
        "dcd": "2026-12-03", "url": f"/fda-decision/{SLUG}", "ua": NOW,
        "_d": {"indication": IND, "brand": "VELEXBRU", "inn": "tirabrutinib",
               "sponsor_of_record": "Deciphera Pharmaceuticals, LLC (a member of Ono Pharmaceutical Co., Ltd.)",
               "ticker_note": ("Deciphera is not listed. OPHLY is the US over-the-counter ADR of Ono Pharmaceutical "
                               "(Tokyo 4528); Deciphera describes itself as a member of Ono Pharmaceutical Co., Ltd."),
               "app_type": "NDA", "app_number": "NDA 219758", "review_type": "Standard",
               "app_type_quote": ("has accepted for filing the New Drug Application (NDA) under the accelerated approval "
                                  "pathway for tirabrutinib"),
               "filed_indication": "Relapsed or refractory primary central nervous system lymphoma (R/R PCNSL)",
               "indication_quote": "for the treatment of relapsed or refractory primary central nervous system lymphoma (R/R PCNSL)",
               "approved_use": "To treat adults with primary central nervous system lymphoma",
               "approved_use_source_url": NOVEL,
               "source": "Deciphera release, February 17, 2026 (Business Wire, NDA accepted)", "source_url": GOAL,
               "source_quote": ("The FDA has set an action date of December 18, 2026, under the Prescription Drug User "
                                "Fee Act (PDUFA)."),
               "verified_at": DAY,
               "decision_source": "FDA approval letter, NDA 219758 (accelerated approval)", "decision_source_url": LETTER,
               "decision_quote": ("It is approved under accelerated approval pursuant to section 506(c) of the Federal "
                                  "Food, Drug, and Cosmetic Act"),
               "announcement": "Deciphera release, December 3, 2026 (12:12 PM ET)", "announcement_url": REL,
               "announcement_quote": "This indication is approved under accelerated approval based on response rate and durability of response.",
               "fda_news_release": "FDA news release, December 03, 2026", "fda_news_release_url": FDA_NR,
               "fda_action_date": "2026-12-03", "fda_action_source_url": LETTER,
               "fda_action_record": "NDA 219758 ORIG-1",
               "decision_date_note": ("The FDA's action date, December 3, 2026, is from its approval letter (NDA 219758) "
                                      "and its Novel Drug Approvals for 2026 list (no. 58). The FDA and Deciphera "
                                      "announced it the same day."),
               "decision_note": ("Accelerated approval on December 3, 2026, 15 days before the December 18, 2026 PDUFA "
                                 "action date Deciphera gave when the FDA accepted the application (February 17, 2026). "
                                 "First US approval of tirabrutinib (FDA Novel Drug Approvals for 2026, no. 58)."),
               "seo_desc": SEO}})
    save_rows(src, i, j, rows, asc)
    print(f"  {RID}: decided row added -> /fda-decision/{SLUG}")

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "velexbru" and a.get("date") == "2026-12-03" for a in c["approvals"]):
    c["approvals"].append({"slug": "velexbru", "date": "2026-12-03", "brand": "VELEXBRU", "source": LETTER,
                           "by": "apply_1228a_december_fixes.py"})
    jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
want_faq = [
    ["Is VELEXBRU (tirabrutinib) FDA approved?",
     "Yes. The FDA granted accelerated approval to VELEXBRU (tirabrutinib) on December 3, 2026 (NDA 219758) for adults "
     "with primary central nervous system lymphoma (PCNSL) who have received at least one prior line of therapy, "
     "including a high-dose methotrexate-based regimen. The approval was granted to Deciphera Pharmaceuticals, a member "
     "of Ono Pharmaceutical."],
    ["Was VELEXBRU approved before its PDUFA date?",
     "Yes. Deciphera gave a PDUFA action date of December 18, 2026 when the FDA accepted the application (February 17, "
     "2026). The FDA acted on December 3, 2026, 15 days earlier, and the FDA and Deciphera announced it that day."],
    ["Why is VELEXBRU listed under OPHLY?",
     "Deciphera Pharmaceuticals, which holds the application, is a member of Ono Pharmaceutical and is not listed itself. "
     "OPHLY is the US over-the-counter ADR of Ono Pharmaceutical, which trades in Tokyo as 4528."]]
if faq.get(SLUG) != want_faq:
    faq[SLUG] = want_faq
    jsave("_decision_extra_faq.json", faq)

lead = ("The FDA granted accelerated approval to VELEXBRU (tirabrutinib), from Deciphera Pharmaceuticals, a member of "
        "Ono Pharmaceutical, on December 3, 2026 for adults with primary central nervous system lymphoma (PCNSL) who "
        "have received at least one prior line of therapy, including a high-dose methotrexate-based regimen")
spec = {"ticker": "OPHLY", "date": "2026-12-03", "outcome": "Approved", "no_prices": True,
        "fda_action_date": "2026-12-03", "drug": "VELEXBRU (tirabrutinib)",
        "indication": "Primary central nervous system lymphoma (PCNSL), after at least one prior line of therapy",
        "company": "Ono Pharmaceutical", "cap": "Mid",
        "headline": lead + ", 15 days before its December 18, 2026 PDUFA date.",
        "h1": ('VELEXBRU (tirabrutinib) <span class="g">FDA accelerated approval for primary CNS lymphoma</span>: '
               'Dec 3, 2026'),
        "pdufa_note": (f'{html.escape(lead)} (<a href="{LETTER}" {A}>FDA letter, NDA 219758</a>; <a href="{FDA_NR}" {A}>'
                       f'FDA news release, December 3, 2026</a>; <a href="{NOVEL}" {A}>FDA Novel Drug Approvals for '
                       f'2026</a>). Deciphera gave a PDUFA action date of December 18, 2026 when the FDA accepted the '
                       f'application (<a href="{GOAL}" {A}>Deciphera, February 17, 2026</a>), so the FDA acted 15 days '
                       f'early. Deciphera announced the approval the same day (<a href="{REL}" {A}>Deciphera, December 3, '
                       f'2026</a>): &ldquo;This indication is approved under accelerated approval based on response rate '
                       f'and durability of response.&rdquo; Deciphera is not listed; OPHLY is the US over-the-counter ADR '
                       f'of its parent, Ono Pharmaceutical.'),
        "source": LETTER, "source_label": "FDA approval letter, NDA 219758"}
SPEC_FILE = "decision_pages_2026_12_03_ophly.json"
page_p = os.path.join(HERE, "pdufa_site_src", "fda-decision", SLUG, "index.html")
if jload(SPEC_FILE) != [spec] or not os.path.exists(page_p):
    jsave(SPEC_FILE, [spec])
    import build_decision_page as bdp  # noqa: E402
    bdp.build(spec, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
    print(f"  built /fda-decision/{SLUG}")
# the shared builder's og:title carries a dash separator (the rebuild rewrites that title anyway); write none here
_doc = io.open(page_p, encoding="utf-8").read()
_new = _doc.replace(" \u2014 Approved\"", ": Approved\"")
if _new != _doc:
    io.open(page_p, "w", encoding="utf-8", newline="").write(_new)

dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
if f'href="/fda-decision/{SLUG}"' not in dh:
    anchor = '<a class="row" href="/fda-decision/'
    k = dh.index(anchor)
    row = (f'<a class="row" href="/fda-decision/{SLUG}"><div class="t">OPHLY \u00b7 2026-12-03 <span class="ok">\u2713'
           f'</span></div><div class="d"><span class="ok">Approved</span>: VELEXBRU (tirabrutinib)</div></a>')
    io.open(dpath, "w", encoding="utf-8").write(dh[:k] + row + dh[k:])
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    bak = dpath + ".bak_order"
    if os.path.exists(bak):
        os.remove(bak)

# ---------------------------------------------------------------- 2. stale dataset text
CRL = "https://download.open.fda.gov/crl/CRL_NDA221226_20261214.pdf"
PRAX_REL = ("https://www.globenewswire.com/news-release/2026/12/15/3422233/0/en/praxis-precision-medicines-provides-"
            "regulatory-and-clinical-update.html")
PRAX_OLD_Q = ("FDA has issued a complete response letter for the relutrigine New Drug Application for SCN2A and SCN8A DEEs "
              "indicating that EMBOLD could not serve as an adequate and well-controlled study, particularly in relation "
              "to its design and analysis, and that EMERALD might be able to serve as such evidence upon resubmission.")
LLY_L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/220934Orig1s002,%20s008ltr.pdf"
BMRN_L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/215211Orig1s006ltr.pdf"
DAF = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=125486"

EDITS = {
    "pdufa_prax_2026-12-27": {
        "_expect": {"fda_action_date": "2026-12-14", "decision_source_url": CRL, "announcement_url": PRAX_REL},
        "decision_quote": ("We have concluded that this study is not an adequate and well-controlled study (21 CFR "
                           "314.126) capable of providing evidence of effectiveness of relutrigine in this population"),
        "announcement_quote": PRAX_OLD_Q,
        "decision_note": ("The FDA's complete response letter (NDA 221226) is dated December 14, 2026, 13 days before the "
                          "December 27, 2026 goal date Praxis disclosed. Praxis announced it on December 15, 2026 at "
                          "6:00 PM ET."),
    },
    "pdufa_nvs_2026-12-15_khondaya_sjogrens": {
        "_expect": {"fda_action_date": "2026-12-14"},
        "date_note": ("Novartis stated no PDUFA goal date for this application. The row's date is the day the FDA and "
                      "Novartis announced the approval; the FDA's Novel Drug Approvals for 2026 list dates the action "
                      "December 14, 2026. With no goal date, no early or late margin is computed."),
        "decision_note": ("The FDA's news release and Novartis's 6-K are both dated December 15, 2026. The FDA's Novel "
                          "Drug Approvals for 2026 list (no. 59) records the approval on December 14, 2026, the day "
                          "before."),
    },
    "pdufa_lly_2026-12-11_foundayo_t2d": {
        "_expect": {"fda_action_date": "2026-12-11", "fda_action_source_url": LLY_L},
        "date_note": ("Lilly stated no PDUFA goal date for this application. The row's date is the day Lilly announced "
                      "the approval, which is also the date of the FDA's approval letter (NDA 220934 S-002 and S-008); "
                      "with no goal date, no early or late margin is computed."),
        "decision_note": ("Lilly announced the approval on December 11, 2026. The FDA's approval letter for NDA 220934 "
                          "S-002 and S-008 is dated the same day."),
    },
    "pdufa_bmrn_2026-12-11_pombiliti_adolescents": {
        "_expect": {"fda_action_date": "2026-12-11", "fda_action_source_url": BMRN_L},
        "date_note": ("BioMarin stated no PDUFA goal date for these supplemental applications. The row's date is the day "
                      "BioMarin announced the approval, which is also the date of the FDA's approval letter for NDA "
                      "215211 S-006 (Opfolda); with no goal date, no early or late margin is computed."),
        "decision_note": ("BioMarin announced the approval on December 11, 2026. The FDA's approval letter for NDA 215211 "
                          "S-006 (Opfolda) is dated the same day."),
    },
    "pdufa_rhhby_2026-12-31_sle": {
        "_expect": {"fda_action_date": "2026-12-04", "fda_action_source_url": DAF},
        "decision_note": ("Roche's and Genentech's releases are dated December 4, 2026. Drugs@FDA records the approval of "
                          "BLA 125486 S-042 (new indication) on December 4, 2026, the same day. The goal was guided only "
                          "to December 2026, so no early or late margin is stated."),
    },
}
src, i, j, rows, asc = load_rows()
by = {r["id"]: r for r in rows}
changed = []
for rid, ed in EDITS.items():
    r = by[rid]
    d = r["_d"]
    for k, v in ed["_expect"].items():
        assert d.get(k) == v, f"{rid}: {k} is {d.get(k)!r}, expected {v!r}; re-verify before editing"
    assert r.get("st") == "Decided", rid
    for k, v in ed.items():
        if k != "_expect" and d.get(k) != v:
            d[k] = v
            changed.append(f"{rid}.{k}")
if changed:
    save_rows(src, i, j, rows, asc)
print(f"  dataset text: {len(changed)} field(s) rewritten" + (": " + ", ".join(changed) if changed else ""))

# ---------------------------------------------------------------- corrections
CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
NEW = [
    {"date": DAY, "page": f"/fda-decision/{SLUG}",
     "was": ("The archive had no decision for VELEXBRU (tirabrutinib), the FDA's December 3, 2026 accelerated approval for "
             "Deciphera Pharmaceuticals, a member of Ono Pharmaceutical; it appeared only on the openFDA-built December "
             "approvals page, and its December 18, 2026 PDUFA date was not on the site."),
     "now": ("The FDA granted accelerated approval to VELEXBRU on December 3, 2026 (NDA 219758), 15 days before the "
             "December 18, 2026 PDUFA date Deciphera gave on February 17, 2026. It is filed under OPHLY, Ono "
             "Pharmaceutical's US over-the-counter ADR, at /fda-decision/" + SLUG + "."),
     "source": LETTER},
    {"date": DAY, "page": "/fda-decision/PRAX-2026-12-15",
     "was": ("The published dataset (api/v1) row for this decision named the FDA's complete response letter as the source "
             "of a quote that is Praxis's wording from its December 15, 2026 release, and its note said the FDA's action "
             "day had not been read."),
     "now": ("The row's decision quote is now the letter's own words, and Praxis's wording is kept as the announcement's "
             "quote beside the Praxis release. The note gives the letter's date, December 14, 2026, 13 days before the "
             "December 27 goal date. The page's dates and outcome are unchanged."),
     "source": CRL},
    {"date": DAY, "page": "/fda-decision/NVS-2026-12-15",
     "was": ("The published dataset (api/v1) row for Khondaya said neither the FDA's release nor Novartis's 6-K names the "
             "FDA's action day, beside its own FDA action date of December 14, 2026."),
     "now": ("The row's notes now say the FDA's Novel Drug Approvals for 2026 list dates the approval December 14, 2026, "
             "the day before the December 15 announcement. The page already gave December 14."),
     "source": NOVEL},
    {"date": DAY, "page": "/fda-decision/LLY-2026-12-11",
     "was": ("The published dataset (api/v1) row for Foundayo in type 2 diabetes said the FDA's own record of the action "
             "day was not posted, beside its own FDA action date of December 11, 2026."),
     "now": ("The row's notes now cite the FDA's approval letter for NDA 220934 S-002 and S-008, dated December 11, 2026, "
             "the day Lilly announced it. The page's dates are unchanged."),
     "source": LLY_L},
    {"date": DAY, "page": "/fda-decision/BMRN-2026-12-11",
     "was": ("The published dataset (api/v1) row for POMBILITI + OPFOLDA in adolescents said the FDA's own record of the "
             "action day was not found, beside its own FDA action date of December 11, 2026."),
     "now": ("The row's notes now cite the FDA's approval letter for NDA 215211 S-006 (Opfolda), dated December 11, 2026, "
             "the day BioMarin announced it. The page's dates are unchanged."),
     "source": BMRN_L},
    {"date": DAY, "page": "/fda-decision/RHHBY-2026-12-04",
     "was": ("The published dataset (api/v1) row for Gazyva in lupus said the FDA's action day would be taken from "
             "Drugs@FDA when the supplement posted, though the row already carried it."),
     "now": ("The row's note now says Drugs@FDA records the approval of BLA 125486 S-042 on December 4, 2026, the day Roche "
             "and Genentech announced it. The page's dates are unchanged."),
     "source": DAF},
    {"date": DAY, "page": "/fda-approvals/2026/december",
     "was": ("The December 18 line read \"the FDA approved , Seasons Biotechnology (Taizhou) Co Ltd, NDA218328 ORIG-1\", "
             "with the product name blank, because openFDA's record gives none."),
     "now": ("A record with no product name is now named by its application and submission (NDA218328 ORIG-1), and the "
             "line says openFDA gives no product name for it."),
     "source": "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=218328"},
    {"date": DAY, "page": "/fda-approvals/2025/october",
     "was": ("The October 15 line read \"the FDA approved , Merck Sharp And Dohme Llc, BLA761495 ORIG-1\", with the product "
             "name blank, because openFDA's record gives none."),
     "now": ("The line now names the record by its application and submission (BLA761495 ORIG-1) and says openFDA gives "
             "no product name for it."),
     "source": "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761495Orig1s000ltr.pdf"},
]
added = 0
for e in NEW:
    if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
        cor["entries"].append(e)
        added += 1
if added:
    io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
        json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
print(f"  corrections: {added} entr{'y' if added == 1 else 'ies'} added")

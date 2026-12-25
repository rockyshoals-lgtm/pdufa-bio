# -*- coding: utf-8 -*-
"""apply_1225zg_otsky_voyxact_aa.py -- posts the FDA's Nov 25, 2025 accelerated approval of Otsuka's VOYXACT
(sibeprenlimab-szsi, BLA 761434) for IgA nephropathy, which the decision archive (from Jan 2025) never carried.

Found 2026-12-25 by the search thread: /drug/voyxact said "No FDA decision for VOYXACT (sibeprenlimab-szsi) is in
pdufa.bio's decision archive, which begins in Jan 2025", while the FDA approved it on Nov 25, 2025. The open row
(pdufa_otsky_2027-04-06) is Otsuka's later sBLA for traditional approval and is correct.

Primary sources, read 2026-12-25 (RULE 1: dates are calendar days as the sources print them):
  FDA, "FDA approves new treatment for primary immunoglobulin A nephropathy" (fda.gov, posted 11/25/2025): FDA "granted
    accelerated approval" to Voyxact (sibeprenlimab-szsi) injection "to reduce proteinuria (protein in the urine) in
    adults with primary immunoglobulin A nephropathy" at risk of disease progression.
  Drugs@FDA (_fda_approvals_months.json, fetched by the rebuild): BLA761434 ORIG-1, Voyxact, sibeprenlimab, Otsuka
    Pharm Co Ltd, new application, Type 1 NME, priority, action date 2025-11-25, letter 761434Orig1s000ltr.pdf.
  Otsuka release, PRINCETON, N.J. and TOKYO, November 25, 2025: "VOYXACT is indicated to reduce proteinuria in adults
    with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression." "This indication is approved by
    the FDA under the accelerated approval pathway based on reduction of proteinuria." Continued approval "may be
    contingent upon verification and description of clinical benefit" in the Phase 3 VISIONARY study.
  Goal date: Otsuka release, May 27, 2025: "The FDA target action date (PDUFA date) is set for November 28, 2025".
  Otsuka release, December 4, 2026 (the open row's source): "VOYXACT was granted accelerated approval by the U.S. FDA
    on November 25, 2025."
Built with no_prices (FMP over its allowance). Facts only; not investment advice. Idempotent.
"""
import datetime as dt
import html
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
RID = "pdufa_otsky_2025-11-28"
GOAL_DAY = "2025-11-28"
DAY = "2025-11-25"
SLUG = f"OTSKY-{DAY}"
PAGE_URL = f"/fda-decision/{SLUG}"
FDA = "https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-new-treatment-primary-immunoglobulin-nephropathy"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761434Orig1s000ltr.pdf"
OTS = ("https://www.otsuka-us.com/news/otsuka-receives-fda-accelerated-approval-voyxactr-sibeprenlimab-szsi-"
       "reduction-proteinuria")
GOAL_SRC = "https://otsuka-us.com/news/otsuka-announces-fda-acceptance-and-priority-review-biologics-license-application-bla"
GOAL_Q = "The FDA target action date (PDUFA date) is set for November 28, 2025"
LABEL = "FDA, November 25, 2025"
OLABEL = "Otsuka release, November 25, 2025"
IND_Q = ("VOYXACT is indicated to reduce proteinuria in adults with primary immunoglobulin A nephropathy (IgAN) at risk "
         "for disease progression.")
AA_Q = "This indication is approved by the FDA under the accelerated approval pathway based on reduction of proteinuria."
IND = "Reduce proteinuria in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
ROW = {
    "id": RID, "t": "OTSKY", "company": "Otsuka Pharmaceutical",
    "d": GOAL_DAY, "dp": "day",
    "name": "VOYXACT (sibeprenlimab-szsi) - IgA nephropathy (BLA, accelerated approval, priority review)",
    "type": "PDUFA", "ta": "Nephrology", "cap": "Large",
    "st": "Decided", "oc": "Approved", "dcd": DAY, "url": PAGE_URL, "ua": NOW,
    "_d": {"indication": IND, "brand": "VOYXACT", "inn": "sibeprenlimab-szsi",
           "app_type": "BLA", "app_number": "BLA 761434", "review_type": "priority",
           "approval_pathway": "accelerated approval",
           "goal_note": ("Goal date November 28, 2025 from Otsuka's release of May 27, 2025; the FDA's letter for "
                         "BLA 761434 is dated November 25, 2025, three days before it."),
           "source": "Otsuka release 2025-05-27 (BLA accepted, priority review)", "source_url": GOAL_SRC,
           "source_quote": GOAL_Q,
           "fda_action_date": DAY, "fda_action_source_url": LETTER, "fda_action_record": "BLA 761434 ORIG-1",
           "decision_source": LABEL, "decision_source_url": FDA,
           "decision_quote": "granted accelerated approval",
           "announcement": OLABEL, "announcement_url": OTS,
           "decision_note": ("The FDA granted accelerated approval on November 25, 2025, based on reduction of "
                             "proteinuria. Continued approval may depend on the Phase 3 VISIONARY study; Otsuka's "
                             "application for traditional approval has a PDUFA goal date of April 6, 2027."),
           "seo_desc": ("The FDA granted accelerated approval to Otsuka's VOYXACT (sibeprenlimab-szsi) for IgA "
                        "nephropathy on Nov 25, 2025, before its Nov 28 goal date. Sources: FDA and Otsuka."),
           "red_team": "2026-12-25: FDA page, Drugs@FDA record and both Otsuka releases read at source."}}
FAQ = [
    ["Is VOYXACT (sibeprenlimab) approved by the FDA?",
     "Yes. The FDA granted accelerated approval to VOYXACT (sibeprenlimab-szsi) on November 25, 2025, to reduce "
     "proteinuria in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression. "
     "Continued approval may depend on confirming clinical benefit in the Phase 3 VISIONARY study."],
    ["When was the VOYXACT PDUFA date?",
     "Otsuka gave a PDUFA goal date of November 28, 2025 (release of May 27, 2025). The FDA's approval letter for BLA "
     "761434 is dated November 25, 2025, three days before that goal date."],
    ["Is there another VOYXACT PDUFA date?",
     "Yes. Otsuka's supplemental application for traditional approval has a PDUFA goal date of April 6, 2027 (Otsuka "
     "release of December 4, 2026)."]]


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
if not any(r["id"] == RID for r in rows):
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    rows.append(ROW)
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    print(f"  {RID}: Decided / Approved (accelerated) {DAY}; goal {GOAL_DAY}")
else:
    print(f"  = {RID}: already present")

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "voyxact" and a.get("date") == DAY for a in c["approvals"]):
    c["approvals"].append({"slug": "voyxact", "date": DAY, "brand": "VOYXACT", "source": FDA,
                           "by": "apply_1225zg_otsky_voyxact_aa.py"})
    jsave("_drug_approvals_confirmed.json", c)

dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
if f'href="{PAGE_URL}"' not in dh:
    row = (f'<a class="row" href="{PAGE_URL}"><div class="t">OTSKY \u00b7 {DAY} <span class="ok">\u2713</span></div>'
           f'<div class="d"><span class="ok">Approved</span>: VOYXACT (accelerated approval)</div></a>')
    anchor = '<a class="row" href="/fda-decision/ARWR-2025-11-18">'
    assert anchor in dh, "anchor row missing"
    dh = dh.replace(anchor, row + anchor, 1)
    io.open(dpath, "w", encoding="utf-8").write(dh)
    import subprocess
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    print(f"  /decisions: row added for {SLUG}")

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = FAQ
jsave("_decision_extra_faq.json", faq)

lead = ("The FDA granted accelerated approval to Otsuka's VOYXACT (sibeprenlimab-szsi) on November 25, 2025, to reduce "
        "proteinuria in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression")
SPEC = {
    "ticker": "OTSKY", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": "VOYXACT (sibeprenlimab-szsi)", "indication": "IgA nephropathy (accelerated approval)",
    "company": "Otsuka Pharmaceutical", "cap": "Large",
    "headline": f"{lead}, three days before its November 28, 2025 goal date.",
    "h1": ('VOYXACT (sibeprenlimab) <span class="g">FDA accelerated approval for IgA nephropathy</span>: '
           'Nov 25, 2025'),
    "pdufa_note": (f'{html.escape(lead)} (<a href="{FDA}" {A}>{LABEL}</a>; FDA letter for BLA 761434, '
                   f'<a href="{LETTER}" {A}>Drugs@FDA</a>). Otsuka\'s release of the same day says: '
                   f'&ldquo;{html.escape(AA_Q)}&rdquo; and that continued approval may depend on confirming clinical '
                   f'benefit in the Phase 3 VISIONARY study (<a href="{OTS}" {A}>{OLABEL}</a>). Otsuka had given a '
                   f'PDUFA goal date of November 28, 2025 (<a href="{GOAL_SRC}" {A}>Otsuka, May 27, 2025</a>), so the '
                   f'FDA acted three days early. Otsuka\'s supplemental application for traditional approval has a '
                   f'PDUFA goal date of April 6, 2027 (<a href="/pdufa/OTSKY-voyxact">VOYXACT traditional approval '
                   f'PDUFA date</a>).'),
    "source": FDA, "source_label": LABEL,
}
jsave(f"decision_pages_{DAY.replace('-', '_')}_otsky.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))

CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
ENTRY = {
    "date": "2026-12-25", "page": "/drug/voyxact",
    "was": ("The page said \u201cNo FDA decision for VOYXACT (sibeprenlimab-szsi) is in pdufa.bio's decision archive, "
            "which begins in Jan 2025\u201d, and listed only the April 6, 2027 goal date for traditional approval."),
    "now": ("The FDA granted VOYXACT accelerated approval on November 25, 2025, to reduce proteinuria in adults with "
            "primary IgA nephropathy at risk for disease progression. The decision is in the archive at "
            f"{PAGE_URL}; the April 6, 2027 goal date is for Otsuka's traditional-approval application."),
    "source": (f"FDA, Nov 25, 2025: {FDA}; Drugs@FDA BLA 761434 letter: {LETTER}; Otsuka release, Nov 25, 2025: {OTS}")}
if not any(e.get("page") == "/drug/voyxact" and "accelerated approval on November 25, 2025" in e.get("now", "")
           for e in cor["entries"]):
    cor["entries"].append(ENTRY)
    io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
        json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
    print("  /corrections entry added")
print(f"  built {PAGE_URL}; ledger, FAQ, spec written.")

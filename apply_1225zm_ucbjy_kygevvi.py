# -*- coding: utf-8 -*-
"""apply_1225zm_ucbjy_kygevvi.py -- posts the FDA's November 3, 2025 approval of UCB's KYGEVVI (doxecitine and
doxribtimine) for thymidine kinase 2 deficiency, a 2025 novel approval of a company pdufa.bio tracks (UCBJY) that the
archive never carried (idempotent).

Found 2026-12-25 by the OMW pass that checked 2025 original approvals of new molecular entities and new BLAs in
Drugs@FDA (_fda_approvals_months.json) against the archive; of the misses, only this one is a novel approval by a sponsor
with a ticker on pdufa.bio (others: Medexus, Deciphera, Dizal, LEO, Boehringer Ingelheim, Stealth, Azurity, LIB and
biosimilar makers).

Primary sources, read 2026-12-25 (RULE 1: UCB's dateline is CET; 22:00 CET on Nov 3, 2025 = 4:00 PM ET, the US close,
since US clocks left daylight time on Nov 2):
  FDA approval letter, NDA 219792, applicant UCB, Inc., signed 11/03/2025: "Kygevvi (doxecitine and doxribtimine)
    powder, for oral solution", for TK2d in adults and pediatric patients with an age of symptom onset on or before 12.
  UCB release, "Brussels (Belgium) 03 November 2025, 22:00 (CET)": KYGEVVI "has been granted approval by the U.S. Food
    and Drug Administration (FDA)"; Orphan Drug, Breakthrough, Priority Review and Rare Pediatric Disease designations.
    No PDUFA goal date is stated, so the row stays out of the decision-timing census (goal_unsourced).
The announcement came at the US close, so the page is filed under Tuesday November 4, 2025, the first day the shares
could react (the AMRX-2025-09-05 convention); fda_action_date 2025-11-03. Built with no_prices. Facts only; not
investment advice.
"""
import datetime as dt
import io
import re
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
SLUG, RID = "UCBJY-2025-11-04", "pdufa_ucbjy_2025-11-04_kygevvi"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/219792Orig1000ltr.pdf"
REL = ("https://www.ucb.com/newsroom/press-releases/article/us-fda-approves-kygevvir-doxecitine-and-doxribtimine-the-"
       "first-and-only-treatment-for-adults-and-children-living-with-thymidine-kinase-2-deficiency-tk2d")
NAME = "KYGEVVI (doxecitine and doxribtimine) - thymidine kinase 2 deficiency (NDA)"
IND = ("Thymidine kinase 2 deficiency (TK2d) in adults and children with an age of symptom onset on or before 12 years")


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
if not any(r["id"] == RID for r in rows):
    rows.append({
        "id": RID, "t": "UCBJY", "company": "UCB SA", "d": "2025-11-04", "dp": "day", "name": NAME,
        "type": "PDUFA", "ta": "Rare disease", "cap": "Large", "st": "Decided", "oc": "Approved",
        "dcd": "2025-11-04", "url": f"/fda-decision/{SLUG}", "ua": NOW,
        "_d": {"indication": IND, "brand": "KYGEVVI", "inn": "doxecitine and doxribtimine",
               "app_type": "NDA (new molecular entity)", "app_number": "NDA 219792", "review_type": "Priority",
               "goal_unsourced": True,
               "date_note": ("UCB stated no PDUFA goal date. The row's date is the first trading day after UCB announced "
                             "the approval (Nov 3, 2025, 22:00 CET, the US close); the FDA's letter is dated Nov 3."),
               "census_note": "Not in the decision-timing census: no sponsor-stated goal date.",
               "source": "FDA approval letter, NDA 219792", "source_url": LETTER,
               "decision_source": "UCB release, November 3, 2025", "decision_source_url": REL,
               "decision_quote": "has been granted approval by the U.S. Food and Drug Administration (FDA)",
               "announcement": "UCB release, November 3, 2025, 22:00 CET (4:00 PM ET)", "announcement_url": REL,
               "fda_action_date": "2025-11-03", "fda_action_source_url": LETTER, "fda_action_record": "NDA 219792 ORIG-1",
               "decision_date_note": ("The FDA's action date, November 3, 2025, is from its approval letter (NDA 219792). "
                                      "UCB announced it at 22:00 CET (4:00 PM ET, the US close); 2025-11-04 is the "
                                      "first trading day after."),
               "seo_desc": ("UCB's KYGEVVI (doxecitine and doxribtimine) was approved on November 3, 2025 for thymidine "
                            "kinase 2 deficiency.")}})
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    print("  decided row added")

_SD = "UCB's KYGEVVI (doxecitine and doxribtimine) was approved on November 3, 2025 for thymidine kinase 2 deficiency."
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
for r in rows:
    if r["id"] == RID and r["_d"].get("seo_desc") != _SD:
        r["_d"]["seo_desc"] = _SD
        io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
        break

dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
if f'href="/fda-decision/{SLUG}"' not in dh:
    # the 2025 year block: fix_decisions_order sorts within a year block, never across blocks
    k = re.search(r'<a class="row" href="/fda-decision/[A-Z0-9.]{1,8}-2025-', dh).start()
    row = (f'<a class="row" href="/fda-decision/{SLUG}"><div class="t">UCBJY \u00b7 2025-11-04 <span class="ok">\u2713</span>'
           f'</div><div class="d"><span class="ok">Approved</span>: KYGEVVI (doxecitine and doxribtimine)</div></a>')
    dh = dh[:k] + row + dh[k:]
    io.open(dpath, "w", encoding="utf-8").write(dh)
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    bak = dpath + ".bak_order"
    if os.path.exists(bak):
        os.remove(bak)

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "kygevvi" and a.get("date") == "2025-11-03" for a in c["approvals"]):
    c["approvals"].append({"slug": "kygevvi", "date": "2025-11-03", "brand": "KYGEVVI", "source": LETTER,
                           "by": "apply_1225zm_ucbjy_kygevvi.py"})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = [
    ["Is KYGEVVI FDA approved?",
     "Yes. The FDA approved KYGEVVI (doxecitine and doxribtimine) powder for oral solution on November 3, 2025 (NDA "
     "219792) for thymidine kinase 2 deficiency in adults and children whose symptoms began at or before age 12."],
    ["When did UCB announce the KYGEVVI approval?",
     "UCB announced it on November 3, 2025 at 22:00 CET (4:00 PM ET, the US market close), so this page is filed under "
     "November 4, 2025, the first trading day after. UCB stated no PDUFA goal date."]]
jsave("_decision_extra_faq.json", faq)

import build_decision_page as bdp  # noqa: E402
px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
spec = {"ticker": "UCBJY", "date": "2025-11-04", "outcome": "Approved", "no_prices": True,
        "fda_action_date": "2025-11-03", "drug": "KYGEVVI (doxecitine and doxribtimine)", "indication": IND,
        "company": "UCB SA", "cap": "Large",
        "headline": ("The FDA approved UCB's KYGEVVI (doxecitine and doxribtimine) on November 3, 2025, the first "
                     "treatment for thymidine kinase 2 deficiency (TK2d) in adults and children whose symptoms began at "
                     "or before age 12."),
        "h1": 'KYGEVVI (doxecitine and doxribtimine) <span class="g">FDA approval for TK2 deficiency</span>: Nov 3, 2025',
        "pdufa_note": (f'The FDA approved KYGEVVI (doxecitine and doxribtimine) powder for oral solution on November 3, '
                       f'2025 (<a href="{LETTER}" {A}>FDA letter, NDA 219792</a>). UCB announced the approval that day at '
                       f'22:00 CET, 4:00 PM ET, the US market close (<a href="{REL}" {A}>UCB, November 3, 2025</a>), so '
                       f'this page is filed under November 4, 2025, the first trading day after. UCB says the product held '
                       f'Orphan Drug, Breakthrough, Priority Review and Rare Pediatric Disease designations; it stated no '
                       f'PDUFA goal date, so no early or late margin is given.'),
        "source": LETTER, "source_label": "FDA approval letter, NDA 219792"}
jsave("decision_pages_2025_11_04_ucbjy.json", [spec])
bdp.build(spec, px)
# #971 red team: state the announcement as a key fact (AMRX-2025-09-05 form), so generated sentences read it
_pp = os.path.join(HERE, "pdufa_site_src", "fda-decision", SLUG, "index.html")
_doc = io.open(_pp, encoding="utf-8").read()
_ann = ('<div class="kv"><span>Announced</span><b>2025-11-03, 4:00 PM ET (22:00 CET), at the US close</b></div>'
        '<div class="kv"><span>First US trading day</span><b>2025-11-04</b></div>')
_new = _doc
for _a in ('<div class="kv"><span>Announced</span><b>2025-11-04</b></div>',
           '<div class="kv"><span>Announced</span><b>2025-11-03</b></div>'):
    _new = _new.replace(_a, _ann)
if "<span>Announced</span>" not in _new:
    _k = '<div class="kv"><span>FDA decision date</span><b>2025-11-03</b></div>'
    _new = _new.replace(_k, _k + _ann, 1)
if _new != _doc:
    io.open(_pp, "w", encoding="utf-8", newline="").write(_new)

CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
if not any(x.get("page") == "/ticker/UCBJY" and "KYGEVVI" in x.get("now", "") for x in cor["entries"]):
    cor["entries"].append({
        "date": "2026-12-25", "page": "/ticker/UCBJY",
        "was": "UCB's page listed no FDA decision; its 2025 novel approval KYGEVVI was missing.",
        "now": ("The FDA approved KYGEVVI (doxecitine and doxribtimine) on November 3, 2025 (NDA 219792) for thymidine "
                "kinase 2 deficiency. The decision is at /fda-decision/" + SLUG + "."),
        "source": LETTER})
    io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
        json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
print("  /decisions row, ledger, FAQ, spec, page and correction written")

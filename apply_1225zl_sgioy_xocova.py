# -*- coding: utf-8 -*-
"""apply_1225zl_sgioy_xocova.py -- posts the FDA's May 29, 2026 approval of Shionogi's XOCOVA (ensitrelvir) for COVID-19
post-exposure prophylaxis, a 2026 novel approval of a company pdufa.bio tracks (SGIOY) that the archive never carried
(idempotent).

Found 2026-12-25 by the OMW pass that checked the FDA's Novel Drug Approvals for 2026 list (_fda_novel_approvals.json)
against the decision archive: 12 of 61 had no decision page; 10 sponsors have no ticker on pdufa.bio (Acrotech, Immedica,
Intercept, Wockhardt, Haisco, Elevar, Rare Thyroid, AiCuris, Mandos, Deciphera), and AbbVie's DECNUPAZ (May 27, 2026)
shares its archive day with the LINZESS page already filed as ABBV-2026-05-27, so it is left for a separate change.

Primary sources, read 2026-12-25 (RULE 1: the letter carries a calendar day; Shionogi's release is dated May 31, 2026):
  Drugs@FDA (_fda_approvals_months.json): NDA 220442 ORIG-1, XOCOVA (ensitrelvir), Shionogi, 2026-05-29, Type 1 New
    Molecular Entity, STANDARD review; letter 220442Orig1s000ltr.pdf.
  FDA Novel Drug Approvals for 2026, row 19: Xocova, ensitrelvir, 5/29/2026, "To use as post-exposure prophylaxis of
    coronavirus disease 2019 (COVID-19) following contact with an individual who has COVID-19".
  Shionogi release (Business Wire, 20260531335709): the FDA "has approved XOCOVA (ensitrelvir), an oral antiviral, for
    post-exposure prophylaxis (PEP) of COVID-19" in adults and adolescents 12 years and older; "The approval occurred ahead
    of the Prescription Drug User Fee Act (PDUFA) action date of June 16, 2026."
  Shionogi release (Business Wire, 20250902536554, Sep 2, 2025): "The FDA has set an action date of June 16, 2026 under
    the Prescription Drug User Fee Act (PDUFA)."
May 31, 2026 was a Sunday, so the page is filed under Monday June 1, the first day the shares could react (the convention
of CYTK-2026-11-16 and SMMT-2026-11-16); the FDA acted 18 days before its goal. Built with no_prices (FMP over its
allowance). Facts only; not investment advice.
"""
import datetime as dt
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
SLUG, RID = "SGIOY-2026-06-01", "pdufa_sgioy_2026-06-16"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/220442Orig1s000ltr.pdf"
REL = "https://www.businesswire.com/news/home/20260531335709/en/"
GOAL = ("https://www.businesswire.com/news/home/20250902536554/en/FDA-Accepts-Shionogis-Ensitrelvir-NDA-as-the-First-Oral-"
        "Therapy-for-the-Prevention-of-COVID-19-Following-Exposure")
NOVEL = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"
NAME = "XOCOVA (ensitrelvir) - COVID-19 post-exposure prophylaxis (NDA)"
IND = "Post-exposure prophylaxis of COVID-19 in adults and adolescents 12 years and older after contact with someone who has COVID-19"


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
        "id": RID, "t": "SGIOY", "company": "Shionogi & Co., Ltd.", "d": "2026-06-16", "dp": "day", "name": NAME,
        "type": "PDUFA", "ta": "Infectious disease", "cap": "Large", "st": "Decided", "oc": "Approved",
        "dcd": "2026-06-01", "url": f"/fda-decision/{SLUG}", "ua": NOW,
        "_d": {"indication": IND, "brand": "XOCOVA", "inn": "ensitrelvir", "app_type": "NDA (new molecular entity)",
               "app_number": "NDA 220442", "review_type": "Standard",
               "source": "Shionogi release, September 2, 2025 (Business Wire)", "source_url": GOAL,
               "source_quote": "The FDA has set an action date of June 16, 2026 under the Prescription Drug User Fee Act (PDUFA).",
               "decision_source": "Shionogi release, May 31, 2026 (Business Wire)", "decision_source_url": REL,
               "decision_quote": "The approval occurred ahead of the Prescription Drug User Fee Act (PDUFA) action date of June 16, 2026.",
               "announcement": "Shionogi release, May 31, 2026 (Business Wire)", "announcement_url": REL,
               "fda_action_date": "2026-05-29", "fda_action_source_url": LETTER, "fda_action_record": "NDA 220442 ORIG-1",
               "decision_date_note": ("The FDA's action date, May 29, 2026, is from its approval letter (NDA 220442) and "
                                      "its Novel Drug Approvals for 2026 list. Shionogi announced it on Sunday May 31; "
                                      "2026-06-01 is the first trading day after."),
               "decision_note": ("First approval of ensitrelvir in the US (FDA Novel Drug Approvals for 2026). The FDA "
                                 "acted on May 29, 18 days before the June 16, 2026 goal date."),
               "seo_desc": ("The FDA approved Shionogi's XOCOVA (ensitrelvir) on May 29, 2026 for COVID-19 post-exposure "
                            "prophylaxis in people 12 and older, 18 days before its June 16 goal date.")}})
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    print("  decided row added")

dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
if f'href="/fda-decision/{SLUG}"' not in dh:
    anchor = '<a class="row" href="/fda-decision/'
    k = dh.index(anchor)
    row = (f'<a class="row" href="/fda-decision/{SLUG}"><div class="t">SGIOY \u00b7 2026-06-01 <span class="ok">\u2713</span>'
           f'</div><div class="d"><span class="ok">Approved</span>: XOCOVA (ensitrelvir)</div></a>')
    dh = dh[:k] + row + dh[k:]
    io.open(dpath, "w", encoding="utf-8").write(dh)
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    bak = dpath + ".bak_order"
    if os.path.exists(bak):
        os.remove(bak)

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "xocova" and a.get("date") == "2026-05-29" for a in c["approvals"]):
    c["approvals"].append({"slug": "xocova", "date": "2026-05-29", "brand": "XOCOVA", "source": LETTER,
                           "by": "apply_1225zl_sgioy_xocova.py"})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = [
    ["Is XOCOVA (ensitrelvir) FDA approved?",
     "Yes. The FDA approved XOCOVA (ensitrelvir) on May 29, 2026 (NDA 220442) for post-exposure prophylaxis of COVID-19 "
     "in adults and adolescents 12 years and older after contact with someone who has COVID-19."],
    ["Was XOCOVA approved before its PDUFA date?",
     "Yes. Shionogi gave a PDUFA action date of June 16, 2026; the FDA acted on May 29, 18 days earlier. Shionogi "
     "announced the approval on Sunday, May 31, 2026."]]
jsave("_decision_extra_faq.json", faq)

import build_decision_page as bdp  # noqa: E402
px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
spec = {"ticker": "SGIOY", "date": "2026-06-01", "outcome": "Approved", "no_prices": True,
        "fda_action_date": "2026-05-29", "drug": "XOCOVA (ensitrelvir)", "indication": IND,
        "company": "Shionogi & Co., Ltd.", "cap": "Large",
        "headline": ("The FDA approved Shionogi's XOCOVA (ensitrelvir) on May 29, 2026 for post-exposure prophylaxis of "
                     "COVID-19 in adults and adolescents 12 and older, 18 days before its June 16, 2026 PDUFA date; "
                     "Shionogi announced it on Sunday, May 31."),
        "h1": 'XOCOVA (ensitrelvir) <span class="g">FDA approval for COVID-19 post-exposure prophylaxis</span>: May 29, 2026',
        "pdufa_note": (f'The FDA approved XOCOVA (ensitrelvir), an oral antiviral, on May 29, 2026 (<a href="{LETTER}" {A}>FDA '
                       f'letter, NDA 220442</a>; <a href="{NOVEL}" {A}>FDA Novel Drug Approvals for 2026</a>). Shionogi\'s '
                       f'release of May 31, 2026 says the approval "occurred ahead of the Prescription Drug User Fee Act '
                       f'(PDUFA) action date of June 16, 2026" (<a href="{REL}" {A}>Shionogi, May 31, 2026</a>), the date it '
                       f'gave when the FDA accepted the application (<a href="{GOAL}" {A}>Shionogi, September 2, 2025</a>). '
                       f'May 31 was a Sunday, so this page is filed under Monday, June 1, the first trading day after the '
                       f'announcement.'),
        "source": LETTER, "source_label": "FDA approval letter, NDA 220442"}
jsave("decision_pages_2026_06_01_sgioy.json", [spec])
bdp.build(spec, px)
# #971 red team: the builder writes "Announced <slug day>"; Shionogi announced on Sunday May 31 (AMRX-2025-09-05 form)
_pp = os.path.join(HERE, "pdufa_site_src", "fda-decision", SLUG, "index.html")
_doc = io.open(_pp, encoding="utf-8").read()
_new = _doc.replace('<div class="kv"><span>Announced</span><b>2026-06-01</b></div>',
                    '<div class="kv"><span>Announced</span><b>2026-05-31, a Sunday</b></div>'
                    '<div class="kv"><span>First US trading day</span><b>2026-06-01</b></div>')
if _new != _doc:
    io.open(_pp, "w", encoding="utf-8", newline="").write(_new)

CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
if not any(x.get("page") == "/ticker/SGIOY" and "XOCOVA" in x.get("now", "") for x in cor["entries"]):
    cor["entries"].append({
        "date": "2026-12-25", "page": "/ticker/SGIOY",
        "was": "Shionogi's page listed no FDA decision for XOCOVA (ensitrelvir), a 2026 novel approval.",
        "now": ("The FDA approved XOCOVA (ensitrelvir) on May 29, 2026 (NDA 220442) for COVID-19 post-exposure "
                "prophylaxis, 18 days before its June 16, 2026 PDUFA date. The decision is at /fda-decision/" + SLUG + "."),
        "source": LETTER})
    io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
        json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
print("  /decisions row, ledger, FAQ, spec, page and correction written")

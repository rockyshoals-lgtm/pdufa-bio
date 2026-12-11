# -*- coding: utf-8 -*-
"""apply_1211h_foundayo_t2d.py -- Foundayo (orforglipron) approved for type 2 diabetes, announced by Lilly Dec 11, 2026.

Found 2026-12-11 ~22:20 UTC (5:20 PM Eastern, 2:20 PM Pacific; RULE 1) on Lilly's PR Newswire listing. No PDUFA row
existed (Lilly never stated a goal date for the type 2 diabetes application), so no watcher was armed and /drug/foundayo
showed only the April 1, 2026 obesity approval (NDA 220934 ORIG-1).

Primary source read itself:
  Eli Lilly and Company release, dateline "INDIANAPOLIS, Dec. 11, 2026", PR Newswire 15:44 ET: Lilly "today announced
    the U.S. Food and Drug Administration (FDA) approved Foundayo (orforglipron), a once-daily GLP-1 pill ... to improve
    blood sugar in adults with type 2 diabetes, along with diet and exercise." About section: "Foundayo is also
    FDA-approved to improve glycemic control in adults with type 2 diabetes, alongside diet and exercise." ACHIEVE-1:
    A1C lowered by an average of 1.3% (2.5 mg), 1.5% (9 mg) and 1.5% (17.2 mg) vs 0.3% with placebo.
  FDA record: Drugs@FDA NDA 220934 read 2026-12-11 shows only ORIG-1 (04/01/2026) and SUPPL-3 (08/04/2026); the
    December action is not posted yet. So the release does not give the FDA's action day and none is claimed: the page is
    keyed on the announcement day, and no early or late margin exists (no goal date was ever stated).
Prices: the FMP feed is over its data allowance (since Dec 9), so LLY closes after Oct 16 are not in the cache. The page
  is built with no_prices (no run-up chart or figure, stated plainly) and is rebuilt the normal way once closes load.
Facts only; not investment advice.
"""
import datetime as dt
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
DAY = "2026-12-11"
SLUG = f"LLY-{DAY}"
REL = ("https://www.prnewswire.com/news-releases/fda-approves-lillys-foundayo-orforglipron-a-once-daily-glp-1-pill-"
       "for-adults-with-type-2-diabetes-302964861.html")
FIRST = "/fda-decision/LLY-2026-04-01"
RID = "pdufa_lly_2026-12-11_foundayo_t2d"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
QUOTE = ("Eli Lilly and Company (NYSE: LLY), the maker of Mounjaro (tirzepatide) and Zepbound (tirzepatide), today "
         "announced the U.S. Food and Drug Administration (FDA) approved Foundayo (orforglipron)")
ROW = {
    "id": RID, "t": "LLY", "company": "ELI LILLY & Co",  # the dataset's one LLY spelling (test_company_names_canonical)
    "d": DAY, "dp": "day",
    "name": "Foundayo (orforglipron) - type 2 diabetes", "type": "PDUFA", "ta": "Metabolic", "cap": "Large",
    "st": "Decided", "oc": "Approved", "dcd": DAY, "url": f"/fda-decision/{SLUG}", "ua": NOW,
    "_d": {"indication": "Adults with type 2 diabetes, to improve glycemic control alongside diet and exercise",
           "brand": "Foundayo", "inn": "orforglipron", "trial": "ACHIEVE",
           "indication_short": "type 2 diabetes", "title_indication": "Type 2 Diabetes",
           "goal_unsourced": True, "decision_date_unsourced": True,
           "date_note": ("Lilly stated no PDUFA goal date for this application. The row's date is the day Lilly "
                         "announced the approval, not a goal date and not an FDA-recorded action day; no early or late "
                         "margin is computed."),
           "census_note": "Not in the decision-timing census: no sponsor-stated goal date.",
           "source": "Eli Lilly and Company release, December 11, 2026", "source_url": REL,
           "decision_source": "Eli Lilly and Company release, December 11, 2026", "decision_source_url": REL,
           "announcement": "Eli Lilly and Company release, December 11, 2026", "announcement_url": REL,
           "decision_quote": QUOTE,
           "decision_note": ("Lilly announced the approval on December 11, 2026. The FDA's own record of the action day "
                             "was not posted when this row was added, so the date shown is Lilly's announcement."),
           "seo_desc": ("Lilly announced on December 11, 2026 that the FDA approved Foundayo (orforglipron) for adults "
                        "with type 2 diabetes. Source: Lilly's release.")}}

SPEC = {
    "ticker": "LLY", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": "Foundayo (orforglipron)",
    "indication": "Adults with type 2 diabetes, to improve glycemic control alongside diet and exercise",
    "company": "Eli Lilly and Company", "cap": "Large",
    "headline": ("Lilly announced on December 11, 2026 that the FDA approved Foundayo (orforglipron), its once-daily "
                 "GLP-1 pill, to improve blood sugar in adults with type 2 diabetes, along with diet and exercise."),
    "h1": 'Foundayo (orforglipron) <span class="g">FDA approval for type 2 diabetes</span>: announced Dec 11, 2026',
    "pdufa_note": (f'Eli Lilly and Company announced on December 11, 2026 that the FDA approved Foundayo (orforglipron) '
                   f'to improve blood sugar (glycemic control) in adults with type 2 diabetes, along with diet and '
                   f'exercise (<a href="{REL}" {A}>Lilly, December 11, 2026</a>). Foundayo was first approved on '
                   f'April 1, 2026 for chronic weight management (<a href="{FIRST}">April 1, 2026 decision</a>). Per '
                   f'Lilly, the approval rests on the Phase 3 ACHIEVE program (ACHIEVE-1 to ACHIEVE-5, more than 6,000 '
                   f'people); in ACHIEVE-1, Foundayo lowered A1C by an average of 1.3% (2.5 mg), 1.5% (9 mg) and 1.5% '
                   f'(17.2 mg), against 0.3% with placebo. Lilly\'s release states no PDUFA goal date for this application '
                   f'and does not give the FDA\'s action day, so this page is dated by the announcement and '
                   f'no early or late margin is given.'),
    "source": REL, "source_label": "Eli Lilly and Company release, December 11, 2026",
}
FAQ = [
    ["Is Foundayo (orforglipron) approved for type 2 diabetes?",
     "Yes. Eli Lilly and Company announced on December 11, 2026 that the FDA approved Foundayo (orforglipron) to "
     "improve glycemic control in adults with type 2 diabetes, alongside diet and exercise."],
    ["When was Foundayo first approved?",
     "The FDA first approved Foundayo (orforglipron) on April 1, 2026, for chronic weight management. The type 2 "
     "diabetes approval was announced on December 11, 2026."],
    ["What did the ACHIEVE-1 trial show?",
     "Per Lilly, Foundayo lowered A1C by an average of 1.3% at 2.5 mg, 1.5% at 9 mg and 1.5% at 17.2 mg, against "
     "0.3% with placebo."]]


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
    rows.append(ROW)
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    print(f"  {RID}: Decided / Approved, announced {DAY} (FDA day not posted; no goal date; no margin)")

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "foundayo" and a.get("date") == DAY for a in c["approvals"]):
    c["approvals"].append({"slug": "foundayo", "date": DAY, "brand": "Foundayo", "source": REL})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = FAQ
jsave("_decision_extra_faq.json", faq)

jsave("decision_pages_2026_12_11_lly.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))

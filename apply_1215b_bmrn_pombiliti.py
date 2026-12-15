# -*- coding: utf-8 -*-
"""apply_1215b_bmrn_pombiliti.py -- POMBILITI + OPFOLDA approved for adolescents 12+ with late-onset Pompe disease,
announced by BioMarin Dec 11, 2026.

Lead: an outside daily audit David pasted on Dec 15 (a lead, not a source). No PDUFA row existed (BioMarin never stated
a goal date for these supplemental applications), so no watcher was armed and the decision was missing from Recently
decided.

Primary source read 2026-12-15 ~19:00 UTC (2:00 PM Eastern, 11:00 AM Pacific; RULE 1):
  BioMarin Pharmaceutical Inc. release, dateline "SAN RAFAEL, Calif., Dec. 11, 2026 /PRNewswire/": BioMarin "today
    announced that the U.S. Food and Drug Administration (FDA) has approved the supplemental regulatory applications to
    expand treatment with POMBILITI (cipaglucosidase alfa-atga) + OPFOLDA (miglustat) to include adolescents 12 years
    of age and older with late-onset Pompe disease (LOPD) who are not improving on their current enzyme replacement
    therapy (ERT)." Second paragraph: first approved by the FDA in 2023 for adults with LOPD not improving on current
    ERT, based on the Phase 3 PROPEL study in adults.
  FDA record: no supplement approval letter for BLA 761204 or NDA 215211 was found posted. The release does not give
    the FDA's action day, so the row and page are keyed on the announcement day, flagged decision_date_unsourced, and no
    early or late margin exists (no goal date was ever stated).
Not claimed: any weight criterion, trial name for the adolescent data, or application numbers for the supplements
  (the release names none of these).
Prices: the FMP feed is over its data allowance (since Dec 9), so the page is built with no_prices.
The row is inserted as text before the dataset's closing bracket, never re-serialised. Idempotent.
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
SLUG = f"BMRN-{DAY}"
REL = ("https://www.prnewswire.com/news-releases/biomarins-pombiliti-cipaglucosidase-alfa-atga--opfolda-miglustat-"
       "receive-us-food-and-drug-administration-approval-to-expand-treatment-to-adolescents-12-years-of-age-and-older-"
       "with-late-onset-pompe-disease-302964904.html")
RID = "pdufa_bmrn_2026-12-11_pombiliti_adolescents"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
QUOTE = ("the U.S. Food and Drug Administration (FDA) has approved the supplemental regulatory applications to expand "
         "treatment with POMBILITI (cipaglucosidase alfa-atga) + OPFOLDA (miglustat) to include adolescents 12 years of "
         "age and older with late-onset Pompe disease (LOPD) who are not improving on their current enzyme replacement "
         "therapy (ERT)")
IND = ("Adolescents 12 years of age and older with late-onset Pompe disease who are not improving on their current "
       "enzyme replacement therapy (label expansion; first approved in 2023 for adults)")
LABEL = "BioMarin Pharmaceutical Inc. release, December 11, 2026"
ROW = {
    "id": RID, "t": "BMRN", "company": "Biomarin Pharmaceutical Inc",  # the dataset's BMRN spelling
    "d": DAY, "dp": "day",
    "name": "POMBILITI (cipaglucosidase alfa-atga) + OPFOLDA (miglustat) - adolescents with late-onset Pompe disease",
    "type": "PDUFA", "ta": "Rare Disease", "cap": "Large",
    "st": "Decided", "oc": "Approved", "dcd": DAY, "url": f"/fda-decision/{SLUG}", "ua": NOW,
    "_d": {"indication": IND,
           "brand": "POMBILITI + OPFOLDA", "inn": "cipaglucosidase alfa-atga + miglustat",
           "indication_short": "late-onset Pompe disease, adolescents 12+",
           "title_indication": "Late-Onset Pompe Disease (Adolescents)",
           "goal_unsourced": True, "decision_date_unsourced": True,
           "date_note": ("BioMarin stated no PDUFA goal date for these supplemental applications. The row's date is the "
                         "day BioMarin announced the approval, not a goal date and not an FDA-recorded action day; no "
                         "early or late margin is computed."),
           "census_note": "Not in the decision-timing census: no sponsor-stated goal date.",
           "source": LABEL, "source_url": REL,
           "decision_source": LABEL, "decision_source_url": REL,
           "announcement": LABEL, "announcement_url": REL,
           "decision_quote": QUOTE,
           "decision_note": ("BioMarin announced the approval on December 11, 2026. The FDA's own record of the action "
                             "day was not found posted when this row was added, so the date shown is BioMarin's "
                             "announcement."),
           "seo_desc": ("BioMarin announced on December 11, 2026 that the FDA approved POMBILITI + OPFOLDA for "
                        "adolescents 12 and older with late-onset Pompe disease. Source: BioMarin's release.")}}

SPEC = {
    "ticker": "BMRN", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": "POMBILITI (cipaglucosidase alfa-atga) + OPFOLDA (miglustat)",
    "indication": IND,
    "company": "BioMarin Pharmaceutical Inc.", "cap": "Large",
    "headline": ("BioMarin announced on December 11, 2026 that the FDA approved POMBILITI (cipaglucosidase alfa-atga) + "
                 "OPFOLDA (miglustat) for adolescents 12 years of age and older with late-onset Pompe disease who are "
                 "not improving on their current enzyme replacement therapy."),
    "h1": ('POMBILITI + OPFOLDA <span class="g">FDA approval for adolescents with late-onset Pompe disease</span>: '
           'announced Dec 11, 2026'),
    "pdufa_note": (f'BioMarin Pharmaceutical Inc. announced on December 11, 2026 that the FDA approved the supplemental '
                   f'regulatory applications to expand treatment with POMBILITI (cipaglucosidase alfa-atga) + OPFOLDA '
                   f'(miglustat) to adolescents 12 years of age and older with late-onset Pompe disease (LOPD) who are '
                   f'not improving on their current enzyme replacement therapy (<a href="{REL}" {A}>BioMarin, '
                   f'December 11, 2026</a>). Per BioMarin, the combination was first approved by the FDA in 2023 for '
                   f'adults with LOPD who are not improving on their current ERT, based on the Phase 3 PROPEL study. '
                   f'BioMarin\'s release states no PDUFA goal date and does not give the FDA\'s action day, so this '
                   f'page is dated by the announcement and no early or late margin is given.'),
    "source": REL, "source_label": LABEL,
}
FAQ = [
    ["Is POMBILITI + OPFOLDA approved for adolescents?",
     "Yes. BioMarin announced on December 11, 2026 that the FDA approved POMBILITI (cipaglucosidase alfa-atga) + "
     "OPFOLDA (miglustat) for adolescents 12 years of age and older with late-onset Pompe disease who are not "
     "improving on their current enzyme replacement therapy."],
    ["When was POMBILITI + OPFOLDA first approved?",
     "Per BioMarin, the FDA first approved POMBILITI + OPFOLDA in 2023 for adults with late-onset Pompe disease who "
     "are not improving on their current enzyme replacement therapy, based on the Phase 3 PROPEL study."],
    ["Was there a PDUFA date for the adolescent approval?",
     "BioMarin did not disclose a PDUFA goal date for these supplemental applications, so no early or late margin "
     "is given."]]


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
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    txt = "\n".join(" " + ln for ln in json.dumps(ROW, indent=1, ensure_ascii=False).split("\n"))
    out = src[:i] + head + ",\n" + txt + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(P, "w", encoding="utf-8").write(out)
    print(f"  {RID}: Decided / Approved, announced {DAY} (FDA day not posted; no goal date; no margin)")
else:
    print(f"  = {RID}: already present")

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = FAQ
jsave("_decision_extra_faq.json", faq)

jsave("decision_pages_2026_12_15_bmrn.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))

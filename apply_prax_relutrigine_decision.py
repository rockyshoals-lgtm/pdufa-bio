# -*- coding: utf-8 -*-
"""apply_prax_relutrigine_decision.py -- posts Praxis's relutrigine NDA decision (SCN2A and SCN8A DEEs).


Row pdufa_prax_2026-12-27, goal date December 27, 2026 stated as a DAY in Praxis's 8-K of 2026-06-29 (extension
from September 27, 2026; already on the row as source_url). Praxis announced the outcome in its Dec 15, 2026,
18:00 ET release "Praxis Precision Medicines Provides Regulatory and Clinical Update" (GlobeNewswire).
Run only after the announcement has been read at its primary source:
  python3 apply_prax_relutrigine_decision.py --outcome CRL --day 2026-12-15 --src <release URL> \
      --label "Praxis release, December 15, 2026" --quote "<verbatim sentence>" [--detail "<Per Praxis ...>"]
--day is the day Praxis announced it (Eastern; RULE 1). The FDA's own action day is not claimed
(decision_date_unsourced), so no early or late margin is published. Built with no_prices (FMP over its allowance).
Facts only; not investment advice.
"""
import argparse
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
RID = "pdufa_prax_2026-12-27"
GOAL_DAY = "2026-12-27"
GOAL_SRC = "https://www.sec.gov/Archives/edgar/data/1689548/000168954826000069/prax-20260629.htm"
IND = "SCN2A and SCN8A developmental and epileptic encephalopathies (DEEs)"
DRUG = "Relutrigine (PRAX-562)"

ap = argparse.ArgumentParser()
ap.add_argument("--outcome", required=True, choices=["Approved", "CRL"])
ap.add_argument("--day", required=True)
ap.add_argument("--src", required=True)
ap.add_argument("--label", required=True)
ap.add_argument("--quote", required=True)
ap.add_argument("--detail", default="")
a = ap.parse_args()
dt.date.fromisoformat(a.day)
assert a.src.startswith("https://"), "source must be the https URL the release was read at"
DAY, SLUG = a.day, f"PRAX-{a.day}"
PAGE_URL = f"/fda-decision/{SLUG}"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def mdy(s):
    d = dt.date.fromisoformat(s)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


gap = (dt.date.fromisoformat(GOAL_DAY) - dt.date.fromisoformat(DAY)).days
# No day count: decision_date_unsourced, so tests/test_cross_surface_values.py forbids "N days before/after".
when = ("on the December 27, 2026 goal date Praxis disclosed" if gap == 0 else
        "before the December 27, 2026 goal date Praxis disclosed" if gap > 0 else
        "after the December 27, 2026 goal date Praxis disclosed")
appr = a.outcome == "Approved"
act = ("the FDA approved relutrigine for SCN2A and SCN8A developmental and epileptic encephalopathies (DEEs)" if appr else
       "the FDA issued a complete response letter for its relutrigine New Drug Application for SCN2A and SCN8A developmental and epileptic encephalopathies (DEEs)")
lead = f"Praxis Precision Medicines announced on {mdy(DAY)} that {act}"
detail = (" " + html.escape(a.detail.strip())) if a.detail.strip() else ""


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
r = next(x for x in rows if x["id"] == RID)
assert r.get("dp") == "day" and r.get("d") == GOAL_DAY, "goal date changed; re-verify before publishing"
r.update({"st": "Decided", "oc": a.outcome, "dcd": DAY, "url": PAGE_URL, "ua": NOW})
d = r.setdefault("_d", {})
d.update({
    "inn": "relutrigine",
    "decision_source": a.label, "decision_source_url": a.src, "decision_date_unsourced": True,
    "decision_quote": a.quote,
    "decision_note": (f"Praxis announced the {'approval' if appr else 'complete response letter'} on {mdy(DAY)}, "
                      f"{when}. The FDA's own record of the action day was not read when this row was updated, so no "
                      f"early or late margin is published yet."),
    "announcement": a.label, "announcement_url": a.src,
    "seo_desc": (f"Praxis announced {dt.date.fromisoformat(DAY).strftime('%b')} {dt.date.fromisoformat(DAY).day}, "
                 f"{DAY[:4]} that the FDA " + ("approved relutrigine for SCN2A and SCN8A DEEs. Source: Praxis's release." if appr else "issued a complete "
                 "response letter for relutrigine in SCN2A and SCN8A DEEs. Source: Praxis's release.")),
})
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print(f"  {RID}: Decided / {a.outcome}, announced {DAY} -> {PAGE_URL} (FDA day not read; no margin yet)")

if appr:
    c = jload("_drug_approvals_confirmed.json")
    if not any(x.get("slug") == "relutrigine" and x.get("date") == DAY for x in c["approvals"]):
        c["approvals"].append({"slug": "relutrigine", "date": DAY, "source": a.src})
    jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
same = "the same day as that goal date" if gap == 0 else when.replace(" Praxis disclosed", "")
# The page builder's own FAQ already answers "Was it approved?"; these add only what it does not.
faq[SLUG] = [
    ["When was the relutrigine PDUFA date?",
     f"Praxis disclosed a PDUFA target action date of December 27, 2026, after the FDA extended the review from "
     f"September 27, 2026 (8-K, June 29, 2026). Praxis announced the decision on {mdy(DAY)}, {same}."],
    ["What did Praxis say the FDA cited?",
     "Per Praxis, the letter indicated that the EMBOLD study could not serve as an adequate and well-controlled study, "
     "particularly in relation to its design and analysis, and that the EMERALD study might be able to serve as such "
     "evidence upon resubmission. Praxis said no safety or CMC issues were identified and that it considers the issues "
     "raised to be inaccurate."]]
jsave("_decision_extra_faq.json", faq)

SPEC = {
    "ticker": "PRAX", "date": DAY, "outcome": a.outcome, "no_prices": True,
    "drug": DRUG, "indication": IND, "company": "Praxis Precision Medicines", "cap": "Large",
    "headline": f"{lead}.",
    "h1": (f'Relutrigine (PRAX-562) <span class="g">{"FDA approval" if appr else "complete response letter"} for SCN2A and SCN8A DEEs'
           f'</span>: announced {dt.date.fromisoformat(DAY).strftime("%b")} {dt.date.fromisoformat(DAY).day}, '
           f'{DAY[:4]}'),
    "pdufa_note": (f'{lead} (<a href="{a.src}" {A}>{html.escape(a.label)}</a>). Praxis had disclosed a PDUFA target '
                   f'action date of December 27, 2026 (<a href="{GOAL_SRC}" {A}>Praxis 8-K, June 29, 2026</a>), so the '
                   f'announcement came {when.replace(" Praxis disclosed", "")}. The FDA\'s own record of the action day '
                   f'had not been read when this page was published, so no early or late margin is given yet.{detail}'),
    "source": a.src, "source_label": a.label,
}
jsave(f"decision_pages_{DAY.replace('-', '_')}_prax.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
print(f"  built {PAGE_URL}; ledger + FAQ + spec written. Next: run the decision fixers in CI order, red team, PR.")

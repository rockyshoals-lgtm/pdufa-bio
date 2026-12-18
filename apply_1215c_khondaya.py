# -*- coding: utf-8 -*-
"""apply_1215c_khondaya.py -- Khondaya (ianalumab-bdux) approved by the FDA for adults with severe Sjogren's disease,
announced December 15, 2026 by the FDA and by Novartis. Also clears a false watcher match on Savara's row.

Leads (2026-12-15 17:54 UTC watcher run): HELD issues 698 (fda_press on pdufa_svra_2026-11-22), 699 and 701
(drug_pages on ianalumab: the FDA press item and the Novartis sponsor item).

Primary sources read 2026-12-15 (RULE 1: times below are UTC; the site prints Eastern dates):
  FDA News Release, "FDA Approves First Treatment for Severe Sjogren's Disease, a Chronic Autoimmune Condition", For
    Immediate Release December 15, 2026: "The U.S. Food and Drug Administration approved Khondaya (ianalumab-bdux)
    injection as the first treatment of its kind in the U.S. for adults with severe Sjogren's disease, a chronic
    autoimmune condition." "The FDA granted approval of Khondaya to Novartis Pharmaceuticals Corporation." Trials
    NCT05350072 and NCT05349214 enrolled adults with moderate to severe Sjogren's disease; injection under the skin once
    every 4 weeks; outcomes at 48 weeks. Adverse reactions included systemic injection-related reactions, local
    injection site reactions, and lower-than-normal levels of certain white blood cells and increased risk of
    infection. Fast Track and Breakthrough Therapy designations. The release does not say "today".
  Novartis AG 6-K (SEC, filed Dec 15, 2026), "Novartis receives FDA approval for Khondaya (ianalumab), first targeted
    treatment for Sjogren's disease", "Basel, December 15, 2026": approval based on NEPTUNUS-1 and NEPTUNUS-2; "In the
    pooled NEPTUNUS subgroup with baseline ESSDAI >13, the change from baseline in ESSDAI score at Week 48 was -2.8
    points (95% CI: -4.8, -0.8) compared to placebo." Submitted in multiple markets including Europe, China and Japan.
No PDUFA row existed (Novartis never stated a goal date), so the row is keyed on the announcement day, flagged
goal_unsourced and decision_date_unsourced (neither source names the FDA's action day), and no margin is computed.

Savara (issue 698): FALSE MATCH. The FDA release names only Khondaya, ianalumab and Novartis; it does not name Savara,
MOLBREEVI, molgramostim or autoimmune pulmonary alveolar proteinosis. The watcher tied it to Savara's row on the one
word "autoimmune" (10 letters passed the "one long word" rule). Savara's row is unchanged; the word rule is fixed in
watch_fda_approvals.py (generic disease-class words never make a lead on their own).
Prices: FMP is over its data allowance (since Dec 9), so the page is built with no_prices.
Idempotent. Facts only; not investment advice.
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
DAY = "2026-12-15"
SLUG = f"NVS-{DAY}"
FDA = ("https://www.fda.gov/news-events/press-announcements/"
       "fda-approves-first-treatment-severe-sjogrens-disease-chronic-autoimmune-condition")
SEC = "https://www.sec.gov/Archives/edgar/data/0001114448/000117184326008043/f6k_121526.htm"
RID = "pdufa_nvs_2026-12-15_khondaya_sjogrens"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
QUOTE = ("The U.S. Food and Drug Administration approved Khondaya (ianalumab-bdux) injection as the first treatment of "
         "its kind in the U.S. for adults with severe Sjögren's disease, a chronic autoimmune condition.")
IND = "Adults with severe Sjögren's disease"
LABEL = "FDA News Release, December 15, 2026"
NLABEL = "Novartis AG Form 6-K, December 15, 2026"
ROW = {
    "id": RID, "t": "NVS", "company": "Novartis Ag",  # the dataset's NVS spelling
    "d": DAY, "dp": "day",
    "name": "Khondaya (ianalumab-bdux) - severe Sjögren's disease",
    "type": "PDUFA", "ta": "Immunology", "cap": "Large",
    "st": "Decided", "oc": "Approved", "dcd": DAY, "url": f"/fda-decision/{SLUG}", "ua": NOW,
    "_d": {"indication": IND,
           "brand": "Khondaya", "inn": "ianalumab-bdux",
           "indication_short": "severe Sjögren's disease, adults",
           "title_indication": "Severe Sjögren's Disease",
           "goal_unsourced": True, "decision_date_unsourced": True,
           "date_note": ("Novartis stated no PDUFA goal date for this application. The row's date is the day the FDA "
                         "and Novartis announced the approval; neither names the FDA's action day, so no early or late "
                         "margin is computed."),
           "census_note": "Not in the decision-timing census: no sponsor-stated goal date.",
           "source": LABEL, "source_url": FDA,
           "decision_source": LABEL, "decision_source_url": FDA,
           "announcement": NLABEL, "announcement_url": SEC,
           "decision_quote": QUOTE,
           "decision_note": ("The FDA's news release and Novartis's 6-K are both dated December 15, 2026. Neither "
                             "says on which day the FDA acted, so the date shown is the announcement day."),
           "seo_desc": ("The FDA approved Khondaya (ianalumab-bdux), from Novartis, for adults with severe Sjögren's "
                        "disease, announced December 15, 2026. Sources: FDA news release and Novartis 6-K.")}}

SPEC = {
    "ticker": "NVS", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": "Khondaya (ianalumab-bdux)",
    "indication": IND,
    "company": "Novartis", "cap": "Large",
    "headline": ("The FDA approved Khondaya (ianalumab-bdux) injection from Novartis for adults with severe Sjögren's "
                 "disease, announced December 15, 2026. The FDA calls it the first treatment of its kind in the U.S."),
    "h1": ('Khondaya (ianalumab) <span class="g">FDA approval for severe Sjögren\'s disease</span>: announced '
           'Dec 15, 2026'),
    "pdufa_note": (f'The FDA\'s news release of December 15, 2026 states that it approved Khondaya (ianalumab-bdux) '
                   f'injection as the first treatment of its kind in the U.S. for adults with severe Sjögren\'s '
                   f'disease, a chronic autoimmune condition, and that approval was granted to Novartis '
                   f'Pharmaceuticals Corporation (<a href="{FDA}" {A}>FDA, December 15, 2026</a>). Per the FDA, two '
                   f'trials (NCT05350072 and NCT05349214) enrolled adults with moderate to severe Sjögren\'s disease, '
                   f'who received Khondaya or placebo by injection under the skin once every 4 weeks, with outcomes '
                   f'assessed at 48 weeks. The FDA lists systemic injection-related reactions, local injection site '
                   f'reactions, and lower-than-normal levels of certain white blood cells with increased risk of '
                   f'infection among the adverse reactions. The application had Fast Track and Breakthrough Therapy '
                   f'designations. Novartis\'s 6-K names the trials NEPTUNUS-1 and NEPTUNUS-2 and reports that in the '
                   f'pooled subgroup with baseline ESSDAI above 13, the change from baseline in ESSDAI score at Week 48 '
                   f'was -2.8 points (95% CI -4.8 to -0.8) compared with placebo (<a href="{SEC}" {A}>Novartis, '
                   f'December 15, 2026</a>). Novartis stated no PDUFA goal date, and neither source names the FDA\'s '
                   f'action day, so this page is dated by the announcement and no early or late margin is given.'),
    "source": FDA, "source_label": LABEL,
}
FAQ = [
    ["Is ianalumab approved by the FDA?",
     "Yes. The FDA announced on December 15, 2026 that it approved Khondaya (ianalumab-bdux) injection for adults with "
     "severe Sjögren's disease. The FDA calls it the first treatment of its kind in the U.S. The approval was granted "
     "to Novartis Pharmaceuticals Corporation."],
    ["How is Khondaya given?",
     "Per the FDA, Khondaya is given as an injection under the skin once every 4 weeks."],
    ["What studies supported the Khondaya approval?",
     "Per the FDA, two trials (NCT05350072 and NCT05349214) in adults with moderate to severe Sjögren's disease, with "
     "outcomes assessed at 48 weeks. Novartis names them NEPTUNUS-1 and NEPTUNUS-2."],
    ["Did Khondaya have a PDUFA date?",
     "Novartis did not disclose a PDUFA goal date, so no early or late margin is given. The FDA says the application "
     "had Fast Track and Breakthrough Therapy designations."]]


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


# 1. dataset row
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
    print(f"  {RID}: Decided / Approved, announced {DAY} (FDA day not stated; no goal date; no margin)")
else:
    print(f"  = {RID}: already present")

# 2. render ledger: /drug/ianalumab may never show "no FDA decision" again
c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "ianalumab" and a.get("date") == DAY for a in c["approvals"]):
    c["approvals"].append({"slug": "ianalumab", "date": DAY, "brand": "Khondaya", "source": FDA})
    jsave("_drug_approvals_confirmed.json", c)

# 3. FAQ + decision page
faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = FAQ
jsave("_decision_extra_faq.json", faq)
jsave("decision_pages_2026_12_15_nvs.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))

# 4. watcher acks
dw = jload("_drug_watch_ack.json", {"acks": []})
REAL = (f"REAL: Khondaya (ianalumab-bdux) approved for adults with severe Sjögren's disease per the FDA news release "
        f"and Novartis 6-K, both dated Dec 15, 2026 (read 2026-12-15); published as /fda-decision/{SLUG} and recorded "
        f"in _drug_approvals_confirmed.json.")
for slug, s in (("ianalumab", "fda-press:fda-approves-first-treatment-severe-sjogrens-disease-chronic"),
                ("ianalumab", "sponsor:NVS:2026-12-15")):
    if not any(a.get("slug") == slug and a.get("source") == s for a in dw["acks"]):
        dw["acks"].append({"slug": slug, "source": s, "acked": DAY, "reason": REAL})
jsave("_drug_watch_ack.json", dw)

fw = jload("_fda_watch_ack.json", {"acks": []})
KEY = "press:http://www.fda.gov/news-events/press-announcements/fda-approves-first-treatment-severe-sjogrens-disease-chronic-autoimmune-condition"
if not any(a.get("ticker") == "SVRA" and a.get("ap_date") == KEY for a in fw["acks"]):
    fw["acks"].append({"ticker": "SVRA", "ap_date": KEY, "acked": DAY, "reason": (
        "Not this row: FDA press release Dec 15, 2026 is the approval of Khondaya (ianalumab-bdux), Novartis, for "
        "adults with severe Sjögren's disease. It does not name Savara, MOLBREEVI, molgramostim or autoimmune "
        "pulmonary alveolar proteinosis; it matched only on the generic word 'autoimmune', which can no longer make "
        "a lead on its own. Savara's MOLBREEVI row is unchanged.")})
jsave("_fda_watch_ack.json", fw)
print("  acks: drug_watch (2), fda_watch SVRA (1); ledger, FAQ, page spec written")

# -*- coding: utf-8 -*-
"""apply_1222i_vtrs_kladglo_approval.py -- posts the FDA approval of Viatris's KLADGLO (fast-acting meloxicam,
MR-107A-02, NDA 220695) for moderate-to-severe acute pain, announced by Viatris Dec 22, 2026 at 5:00 PM ET.

Primary source, read itself (OMW, 2026-12-22 evening Eastern):
  Viatris release, PITTSBURGH, Dec. 22, 2026 /PRNewswire/, 5:00 PM EST (newsroom.viatris.com; ir.viatris.com copy):
    "today announced that the U.S. Food and Drug Administration (FDA) has approved KLADGLO" ... "KLADGLO is indicated
    for the treatment of moderate-to-severe acute pain, including postoperative pain, in adults." Twice-daily oral
    meloxicam; boxed warning for serious cardiovascular and gastrointestinal events; US availability expected early Q1
    2027. The prescribing information it links is NDA220695_Meloxicam_FDA_Approved_USPI.pdf.
  Goal date: Viatris 8-K of 2026-08-06 (the row's source_url): "PDUFA goal date of December 27, 2026".
  The FDA's own record of the action day (Drugs@FDA, NDA 220695) was not yet listed when read, so the page is dated
  by the announcement and publishes no early or late margin, as for the Dec 18 Camurus and Hansa posts.
Built with no_prices (FMP over its allowance). Facts only; not investment advice. Idempotent only before the row
changes (it asserts the row is still Upcoming).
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
RID = "pdufa_vtrs_2026-12-27"
GOAL_DAY = "2026-12-27"
DAY = "2026-12-22"        # Viatris announcement day (FDA action day not yet on record)
SLUG = f"VTRS-{DAY}"
PAGE_URL = f"/fda-decision/{SLUG}"
SRC = ("https://newsroom.viatris.com/2026-12-22-Viatris-Receives-FDA-Approval-of-KLADGLO-TM-for-Adults-with-"
       "Moderate-to-Severe-Acute-Pain,-Strengthening-Its-Leadership-Position-in-Non-Opioid-Pain-Management")
LABEL = "Viatris release, December 22, 2026 (5:00 PM ET)"
QUOTE = "today announced that the U.S. Food and Drug Administration (FDA) has approved KLADGLO"
IND_Q = "KLADGLO is indicated for the treatment of moderate-to-severe acute pain, including postoperative pain, in adults."
GOAL_SRC = "https://www.sec.gov/Archives/edgar/data/1792044/000179204426000037/exhibit991-2q26earningsrel.htm"
GOAL_LABEL = "Viatris 8-K, August 6, 2026"
DRUG = "KLADGLO (meloxicam, fast-acting; MR-107A-02)"
IND = "moderate-to-severe acute pain, including postoperative pain, in adults"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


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
assert r.get("dp") == "day" and r.get("d") == GOAL_DAY and r.get("st") == "Upcoming", "row changed; re-verify first"
r.update({"st": "Decided", "oc": "Approved", "dcd": DAY, "url": PAGE_URL, "ua": NOW})
d = r.setdefault("_d", {})
d.update({
    "inn": "meloxicam", "brand": "KLADGLO",
    "indication": "Moderate-to-severe acute pain, including postoperative pain, in adults (non-opioid)",
    "decision_source": LABEL, "decision_source_url": SRC, "decision_date_unsourced": True,
    "decision_quote": QUOTE,
    "decision_note": ("Viatris announced the approval on December 22, 2026, before the December 27, 2026 goal date "
                      "Viatris disclosed. The FDA's own record of the action day was not read when this row was "
                      "updated, so no early or late margin is published yet."),
    "announcement": LABEL, "announcement_url": SRC, "app_number": "NDA 220695",
    "seo_desc": ("Viatris announced Dec 22, 2026 that the FDA approved KLADGLO (fast-acting meloxicam) for "
                 "moderate-to-severe acute pain in adults, before its Dec 27 goal date. Source: Viatris."),
})
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print(f"  {RID}: Decided / Approved, announced {DAY} -> {PAGE_URL}; goal {GOAL_DAY}")

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = [
    ["When was the KLADGLO PDUFA date?",
     "Viatris disclosed a PDUFA goal date of December 27, 2026 (8-K, August 6, 2026). It announced the approval on "
     "December 22, 2026 at 5:00 PM ET, before that goal date. The FDA's own record of the action day had not been read "
     "when this page was published."],
    ["What is KLADGLO approved for?",
     "Per Viatris's release, KLADGLO is indicated for the treatment of moderate-to-severe acute pain, including "
     "postoperative pain, in adults. It is a twice-daily oral formulation of meloxicam, a non-steroidal "
     "anti-inflammatory drug, and carries a boxed warning for serious cardiovascular and gastrointestinal events."]]
jsave("_decision_extra_faq.json", faq)

lead = (f"Viatris announced on December 22, 2026 that the FDA approved KLADGLO, a twice-daily oral formulation of "
        f"meloxicam (MR-107A-02), for {IND}")
SPEC = {
    "ticker": "VTRS", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": DRUG, "indication": "Moderate-to-severe acute pain", "company": "Viatris", "cap": "Large",
    "headline": f"{lead}.",
    "h1": 'KLADGLO (meloxicam) <span class="g">FDA approval for moderate-to-severe acute pain</span>: announced Dec 22, 2026',
    "pdufa_note": (f'{html.escape(lead)} (<a href="{SRC}" {A}>{html.escape(LABEL)}</a>): &ldquo;{html.escape(IND_Q)}'
                   f'&rdquo; Viatris had disclosed a PDUFA goal date of December 27, 2026 (<a href="{GOAL_SRC}" {A}>'
                   f'{GOAL_LABEL}</a>), so the announcement came before that goal date. The FDA\'s own record of the '
                   f'action day had not been read when this page was published, so no early or late margin is given '
                   f'yet. Viatris says it expects KLADGLO to be available in the U.S. in early Q1 2027.'),
    "source": SRC, "source_label": LABEL,
}
jsave(f"decision_pages_{DAY.replace('-', '_')}_vtrs.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
print(f"  built {PAGE_URL}; FAQ + spec written.")

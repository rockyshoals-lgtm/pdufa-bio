# -*- coding: utf-8 -*-
"""apply_1223i_tak_entyvio_peds.py -- posts the FDA approval of intravenous ENTYVIO (vedolizumab) for moderately to
severely active ulcerative colitis and Crohn's disease in pediatric patients 2 years of age and older, announced by
Takeda in a release dated December 21, 2026.

Why it was missing: Takeda's June 9, 2026 release said the FDA accepted the sBLA and "has set a Prescription Drug User
Fee Act (PDUFA) goal date in the first quarter of calendar year 2027", but the site never carried that goal. An outside
audit David pasted on Dec 24 (UTC) named the approval; it was checked here at the company's own pages.

Primary sources, each read itself (OMW, 2026-12-23 evening Eastern):
  Takeda newsroom, "U.S. FDA Accepts Takeda sBLA for Review in Pediatric UC and Crohn's Disease", June 9, 2026:
    "the U.S. Food and Drug Administration (FDA) has accepted for review its supplemental Biologics License Application
    (sBLA)" ... "The FDA has set a Prescription Drug User Fee Act (PDUFA) goal date in the first quarter of calendar year
    2027."
  Takeda newsroom approval release, dateline "OSAKA, Japan and CAMBRIDGE, Massachusetts, December 21, 2026" (no time
    printed; TSE:4502/NYSE:TAK): "the U.S. Food and Drug Administration (FDA) has approved intravenous (IV) ENTYVIO
    (vedolizumab)" for moderately to severely active UC and CD in "pediatric patients 2 years of age and older".
  FDA record: the release gives no FDA action day, and the Drugs@FDA copy of BLA 125476 read here showed no December
    2026 supplement yet. So the page is keyed on the release day (a Monday, a US trading day), the goal stays at the
    quarter Takeda gave, and no early or late margin is published.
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
RID = "pdufa_tak_2027-03-31_entyvio_peds"
DAY = "2026-12-21"        # Takeda release day (FDA action day not yet on record)
SLUG = f"TAK-{DAY}"
PAGE_URL = f"/fda-decision/{SLUG}"
SRC = "https://takeda.com/newsroom/newsreleases/2026/entyvio-approved-pediatric-ulcerative-colitis-crohns"
LABEL = "Takeda release, December 21, 2026"
GOAL_SRC = "https://www.takeda.com/newsroom/newsreleases/2026/application-intravenous-entyvio-pediatric/"
GOAL_LABEL = "Takeda release, June 9, 2026"
GOAL_Q = ("The FDA has set a Prescription Drug User Fee Act (PDUFA) goal date in the first quarter of calendar year "
          "2027.")
QUOTE = "the U.S. Food and Drug Administration (FDA) has approved intravenous (IV) ENTYVIO® (vedolizumab)"
DRUG = "ENTYVIO (vedolizumab), intravenous, pediatric"
IND = ("moderately to severely active ulcerative colitis and Crohn's disease in pediatric patients 2 years of age and "
       "older")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

ROW = {
    "id": RID, "t": "TAK", "company": "Takeda Pharmaceutical Co Ltd", "d": "2027-03-31", "dp": "quarter",
    "dm": "2027-03", "name": "ENTYVIO IV (vedolizumab) - pediatric ulcerative colitis and Crohn's disease",
    "type": "PDUFA", "ta": "Immunology", "cap": "Large", "st": "Decided", "oc": "Approved", "dcd": DAY,
    "url": PAGE_URL, "ua": NOW,
    "_d": {"indication": ("Moderately to severely active ulcerative colitis and Crohn's disease in pediatric patients "
                          "2 years of age and older (intravenous; sBLA)"),
           "brand": "ENTYVIO", "inn": "vedolizumab", "app_number": "BLA 125476 (supplement)",
           "indication_short": "pediatric ulcerative colitis and Crohn's disease",
           "title_indication": "Pediatric Ulcerative Colitis and Crohn's Disease",
           "source": GOAL_LABEL, "source_url": GOAL_SRC, "source_quote": GOAL_Q,
           "date_note": ("Takeda stated the PDUFA goal only as the first quarter of calendar year 2027 (June 9, 2026 "
                         "release). The sponsor gave a QUARTER; quarter is the sourced precision."),
           "census_note": "Not in the decision-timing census: Takeda stated the goal only as a calendar quarter.",
           "decision_date_unsourced": True,
           "decision_source": LABEL, "decision_source_url": SRC, "decision_quote": QUOTE,
           "decision_note": ("Takeda's release dated December 21, 2026 announced the approval, before the first-quarter "
                             "2027 goal Takeda had disclosed. The FDA's own record of the action day was not posted "
                             "when this row was added, so the date shown is Takeda's release."),
           "announcement": LABEL, "announcement_url": SRC,
           "seo_desc": ("Takeda announced Dec 21, 2026 that the FDA approved IV ENTYVIO (vedolizumab) for moderately to "
                        "severely active UC and Crohn's disease in children 2 and older. Source: Takeda."),
           "red_team": f"{DAY}: both Takeda releases read at takeda.com; quotes, ages, goal quarter and day checked."}}

FAQ = [
    ["When was the ENTYVIO pediatric PDUFA date?",
     "Takeda said on June 9, 2026 that the FDA had set a PDUFA goal date in the first quarter of calendar year 2027 for "
     "the supplemental application. Takeda announced the approval in a release dated December 21, 2026, before that "
     "quarter. The FDA's own record of the action day had not been posted when this page was published."],
    ["What is intravenous ENTYVIO now approved for in children?",
     "Per Takeda's release, intravenous ENTYVIO (vedolizumab) is approved for moderately to severely active ulcerative "
     "colitis and Crohn's disease in pediatric patients 2 years of age and older."]]

lead = f"Takeda announced on December 21, 2026 that the FDA approved intravenous ENTYVIO (vedolizumab) for {IND}"
SPEC = {
    "ticker": "TAK", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": DRUG, "indication": "Pediatric ulcerative colitis and Crohn's disease (ages 2 and older)",
    "company": "Takeda", "cap": "Large",
    "headline": f"{lead}.",
    "h1": ('ENTYVIO (vedolizumab) <span class="g">FDA approval for pediatric ulcerative colitis and Crohn\'s '
           'disease</span>: announced Dec 21, 2026'),
    "pdufa_note": (f'{html.escape(lead)} (<a href="{SRC}" {A}>{html.escape(LABEL)}</a>): &ldquo;{html.escape(QUOTE)}'
                   f'&rdquo;. Takeda had said the FDA accepted the supplemental Biologics License Application and '
                   f'&ldquo;{html.escape(GOAL_Q)}&rdquo; (<a href="{GOAL_SRC}" {A}>{GOAL_LABEL}</a>), so the approval came '
                   f'before that quarter. Takeda gave the goal only as a quarter, and the FDA\'s own record of the '
                   f'action day had not been posted when this page was published, so no early or late margin is given.'),
    "source": SRC, "source_label": LABEL,
}


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def main():
    P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
    src = io.open(P, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    if not any(r["id"] == RID for r in rows):
        rows.append(ROW)
        io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
        print(f"  {RID}: Decided / Approved, announced {DAY} (goal Q1 2027; FDA day not posted; no margin)")
    # /decisions rows are hand-inserted at publish time (fix_decisions_order.py re-sorts them); the drug pages, the
    # year and month sub-hubs read the decision from this list, so without the row /drug/entyvio-iv listed the
    # decision twice (once as the Q1 2027 goal row).
    dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
    dh = io.open(dpath, encoding="utf-8").read()
    if f'href="{PAGE_URL}"' not in dh:
        row = (f'<a class="row" href="{PAGE_URL}"><div class="t">TAK &middot; {DAY} <span class="ok">&#10003;</span></div>'
               f'<div class="d"><span class="ok">Approved</span>: ENTYVIO IV (vedolizumab), pediatric UC and Crohn\'s '
               f'disease</div></a>')
        anchor = '<a class="row" href="/fda-decision/VTRS-2026-12-22">'
        assert anchor in dh, "anchor row missing"
        dh = dh.replace(anchor, row + anchor, 1)
        io.open(dpath, "w", encoding="utf-8").write(dh)
        import subprocess
        subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
        print(f"  /decisions: row added for {SLUG}")
    faq = jload("_decision_extra_faq.json", {})
    faq[SLUG] = FAQ
    jsave("_decision_extra_faq.json", faq)
    jsave(f"decision_pages_{DAY.replace('-', '_')}_tak.json", [SPEC])
    import build_decision_page as bdp  # noqa: E402
    bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
    print(f"  built {PAGE_URL}; FAQ + spec written.")


if __name__ == "__main__":
    main()

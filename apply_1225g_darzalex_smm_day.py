# -*- coding: utf-8 -*-
"""apply_1225g_darzalex_smm_day.py -- Darzalex Faspro's smoldering myeloma approval carries the FDA's day (OMW 2026-12-25).

/fda-decision/JNJ-2025-11-07 was titled and keyed "Approved Nov 7, 2025" and its "Verified against" line said the
Drugs@FDA action of November 6, 2025 was "not matched to this decision". Read at the source on 2026-12-24 (ET):
- The FDA's letter for BLA 761145/S-029 ("a new indication for the treatment of adult patients with high-risk
  smoldering multiple myeloma as monotherapy", to Janssen Biotech, Inc.) is electronically signed 11/06/2025 12:50 PM.
- Johnson & Johnson's release "DARZALEX FASPRO is the first and only treatment approved by the U.S. FDA for patients
  with high-risk smoldering multiple myeloma" is datelined Horsham, PA, November 6, 2025; its PR Newswire copy is
  stamped 5:07 PM (ET), after the US close, so November 7 is the first US trading day after the news.
The page keeps its address (the trading day its price moves are measured on). _fda_action_archive.json gets the letter,
so the rebuild's inject_fda_action_record.py, inject_verified_against.py and rewrite_decision_snippets.py state the FDA's
day; this puts the FDA's day and the announcement in the key facts and h1 (the form JNJ-2025-12-15 Akeega uses) and adds a
/corrections entry. Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
ARCH = os.path.join(HERE, "_fda_action_archive.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
SLUG, PAGE_DAY, FDA_DAY = "JNJ-2025-11-07", "2025-11-07", "2025-11-06"
ANN = "2025-11-06, 5:07 PM ET, after the US close"
URL = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761145Orig1s029ltr.pdf"
RECORD = "BLA 761145 S-029"


def main():
    arch = json.load(io.open(ARCH, encoding="utf-8"))
    want = {"basis": "OMW 2026-12-25: FDA letter read (electronic signature 11/06/2025 12:50 PM)", "checked": DAY,
            "date": FDA_DAY, "name": "DARZALEX FASPRO (daratumumab and hyaluronidase-fihj), high-risk smoldering multiple myeloma",
            "oc": "Approved", "record": RECORD, "source_url": URL}
    na = 0
    if (arch.get(SLUG) or {}).get("date") != FDA_DAY:
        arch[SLUG] = want
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
        na = 1
    p = os.path.join(SITE, "fda-decision", SLUG, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    new = doc.replace(f'<div class="kv"><span>FDA decision date</span><b>{PAGE_DAY}</b></div>',
                      f'<div class="kv"><span>FDA decision date</span><b>{FDA_DAY}</b></div>'
                      f'<div class="kv"><span>Announced</span><b>{ANN}</b></div>')
    new = re.sub(r'(<h1>JNJ FDA Decision <span class="g">Approved</span> · )' + re.escape(PAGE_DAY) + r'(</h1>)',
                 lambda m: m.group(1) + f"{FDA_DAY} (first US trading day after the news: {PAGE_DAY})" + m.group(2), new)
    assert f"<b>{FDA_DAY}</b>" in new and "first US trading day after the news" in new, "page shape changed"
    np_ = 0
    if new != doc:
        io.open(p, "w", encoding="utf-8").write(new)
        np_ = 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    entry = {"date": DAY, "page": f"/fda-decision/{SLUG}",
             "was": ("Its key facts and title gave November 7, 2025, the first US trading day after the announcement, as the "
                     "FDA decision date, and its record line said the FDA's November 6 action was not matched to this decision."),
             "now": ("The FDA approved Darzalex Faspro for high-risk smoldering multiple myeloma on November 6, 2025, per its "
                     "letter for BLA 761145 S-029, signed 12:50 PM; Johnson & Johnson announced it that day at 5:07 PM ET, "
                     "after the close. The page now gives both days."),
             "source": f"FDA letter, {RECORD} ({URL}); Johnson & Johnson release, November 6, 2025 (PR Newswire)"}
    nc = 0
    if not any(e.get("page") == entry["page"] and e.get("was") == entry["was"] for e in corr["entries"]):
        corr["entries"].append(entry)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
        nc = 1
    print(f"done: {na} archive record(s), {np_} page(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

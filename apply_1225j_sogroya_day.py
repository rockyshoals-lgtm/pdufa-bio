# -*- coding: utf-8 -*-
"""apply_1225j_sogroya_day.py -- Novo Nordisk's Sogroya pediatric approvals move to the day of the FDA's action.

OMW 2026-12-25 (Eastern; read at the source 2026-12-24/25). /fda-decision/NVO-2026-03-03 said "Sogroya (somapacitan)
Approved Mar 3, 2026", cited no source, and measured a -2.9% move on March 3 (March 3 close against March 2), a day
neither the FDA nor Novo Nordisk names:

  FDA approval letter, BLA 761156 S-012, S-014 and S-015 (new pediatric indications: small for gestational age without
  catch-up growth, Noonan syndrome, idiopathic short stature, ages 2.5 and older): signed February 27, 2026, 2:52 PM.
  Drugs@FDA lists all three supplements with action date 02/27/2026.
  Novo Nordisk release (PR Newswire, Plainsboro, N.J.): stamped Feb 27, 2026, 15:51 ET, before the 4:00 PM close.

So the page moves to NVO-2026-02-27 (built by build_decision_page.py from decision_pages_2026_12_25_nvo_sogroya.json,
from the closes in _chart_pxcache.json; no new price calls). The old page had no run-up study row. Reuses
apply_1224b_closed_day_pages.py (ledgers, chart events, links, retirement with a 301 and a /corrections entry).
Idempotent. Facts only, not investment advice.

    python build_decision_page.py --events decision_pages_2026_12_25_nvo_sogroya.json   (first)
    python apply_1225j_sogroya_day.py
    sh finalize_decision_page.sh
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224b_closed_day_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
OLD, NEW, FDA = "NVO-2026-03-03", "NVO-2026-02-27", "2026-02-27"
LETTER = ("https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
          "761156Orig1s012,%20761156Orig1s014,%20761156Orig1s015ltr.pdf")
SRC = ("https://www.prnewswire.com/news-releases/fda-approves-novo-nordisks-sogroya-as-the-first-and-only-once-weekly-"
       "long-acting-growth-hormone-for-three-additional-pediatric-indications-302699946.html")
ANN = "2026-02-27, 3:51 PM ET, before the US close"
ARCH = {"basis": "OMW 2026-12-25: FDA approval letter read directly (signed 02/27/2026 2:52 PM)", "class": "EFFICACY",
        "name": "Sogroya (somapacitan-beco), three pediatric indications", "record": "BLA 761156 S-012, S-014, S-015",
        "terms": ["Sogroya", "somapacitan"]}
B.MOVES = [dict(
    old=OLD, new=NEW, ann=ANN, src=SRC,
    why="The FDA approved Sogroya (somapacitan-beco) for three more pediatric growth indications on February 27, 2026 "
        "(its letter for BLA 761156 S-012, S-014 and S-015 is signed at 2:52 PM), and Novo Nordisk announced it at 3:51 PM "
        "ET that day, before the US close. The decision now has its page on February 27, and its decision-day move is "
        "measured on the February 27 close against February 26.",
    was="A decision page for Sogroya dated March 3, 2026, which cited no source, gave March 3 as the FDA's decision date "
        "and showed a -2.9% move measured on March 3, a day neither the FDA nor Novo Nordisk names.")]


def archive(dry):
    p = os.path.join(HERE, "_fda_action_archive.json")
    a = json.load(io.open(p, encoding="utf-8"))
    want = dict(ARCH, checked="2026-12-24", date=FDA, letter=LETTER, oc="Approved", source_url=LETTER)
    if a.get(NEW) == want and OLD not in a:
        print(f"{NEW}: archive already current")
        return
    a[NEW] = want
    a.pop(OLD, None)
    if not dry:
        io.open(p, "w", encoding="utf-8").write(json.dumps(dict(sorted(a.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{NEW}: archive entry written (FDA day {FDA})")


def patch_pages(dry):
    p = os.path.join(SITE, "fda-decision", NEW, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    k = f'<div class="kv"><span>FDA decision date</span><b>{FDA}</b></div>'
    new = doc
    if "<span>Announced</span>" not in new:
        assert k in new, "FDA decision date key fact not found"
        new = new.replace(k, k + f'<div class="kv"><span>Announced</span><b>{ANN}</b></div>', 1)
    if new != doc and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{NEW}: key facts {'patched' if new != doc else 'already current'}")


def study_rows(dry):
    print("run-up study: no row for the old page; nothing to move")


B.patch_pages = patch_pages
B.study_rows = study_rows

if __name__ == "__main__":
    archive("--dry-run" in sys.argv)
    B.main()

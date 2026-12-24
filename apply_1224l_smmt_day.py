# -*- coding: utf-8 -*-
"""apply_1224l_smmt_day.py -- Summit's ivonescimab CRL page moves off Sunday to the first US trading day after the news.

OMW 2026-12-24 (Eastern). SMMT-2026-11-15 sat on Summit's announcement day, a Sunday (tests/test_decision_pages_trading_days.py
listed it). The FDA's Complete Response Letter for BLA 761524 is dated November 13, 2026 (openFDA CRL file); Summit's
release is dated Sunday, November 15, 2026 (Miami dateline) and its 8-K was accepted Monday, November 16 at 6:08 AM ET.
The page moves to SMMT-2026-11-16. The move is measured on the same session either way (November 16 against the
November 13 close).

Unlike the four pages of apply_1224b_closed_day_pages.py, this decision has a Decided PDUFA row whose dcd keys the page.
dcd moves to 2026-11-16 and _d.announcement_date keeps 2026-11-15; inject_verified_against.py, build_fda_letters_hub.py,
build_early_decisions.py and build_pdufa_ics.py name that field, not dcd, as the announcement (ticker hubs and drug pages
read the page's own Announced fact).

    python build_decision_page.py --events decision_pages_2026_12_24_smmt.json   (first)
    python apply_1224l_smmt_day.py [--dry-run]
    sh finalize_decision_page.sh

Idempotent. Facts only, not investment advice.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224b_closed_day_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
B.MOVES = [dict(
    old="SMMT-2026-11-15", new="SMMT-2026-11-16", ann="2026-11-15, a Sunday, when US markets were closed",
    src="https://www.sec.gov/Archives/edgar/data/1599298/000159929826000092/ivonescimabcrlscenariopr.htm",
    why="The FDA's Complete Response Letter on ivonescimab (BLA 761524) is dated November 13, 2026 and Summit announced "
        "it on Sunday, November 15, 2026. The decision now has its page on November 16, the first day Summit's shares "
        "traded on the news.",
    was="A decision page for Summit's ivonescimab Complete Response Letter dated November 15, 2026, the announcement "
        "day, a Sunday.")]


def dataset_row(dry):
    p = os.path.join(SITE, "api", "v1", "dataset.mjs")
    src = io.open(p, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next(x for x in rows if x["id"] == "pdufa_smmt_2026-11-14")
    note = ("2026-11-16 is the first US trading day after Summit's announcement of Sunday, November 15, 2026; the FDA's "
            "letter is dated 2026-11-13.")
    if r.get("dcd") == "2026-11-16" and r["_d"].get("announcement_date") == "2026-11-15":
        print("pdufa_smmt_2026-11-14: already current")
        return
    r["dcd"] = "2026-11-16"
    if str(r.get("url") or "").endswith("SMMT-2026-11-15"):
        r["url"] = "/fda-decision/SMMT-2026-11-16"
    r["_d"]["decision_date_note"] = note
    r["_d"]["announcement_date"] = "2026-11-15"
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print("pdufa_smmt_2026-11-14: dcd -> 2026-11-16, announcement_date 2026-11-15")


if __name__ == "__main__":
    dataset_row("--dry-run" in sys.argv)
    B.main()

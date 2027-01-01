# -*- coding: utf-8 -*-
"""CI guard: /readouts/oncology's Phase 3 list holds only rows whose own name or registered title says Phase 3.

2027-01-01 (search thread). The page is the site's most cited answer for "major upcoming Phase 3 oncology trial readouts
next 12 months"; a Phase 1/2 row in that list, or a count that differs from the list, would be quoted as fact.
Checks planted rows, then every item on the built page against the dataset (company, count, phase).

    python tests/test_readout_phase3.py
"""
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_readout_ta_hubs as H  # noqa: E402


def main():
    fails = []
    for name, title, want in (("X Phase 3 ABC topline", "", True), ("X Phase III trial", "", True),
                              ("X Phase 2/3 DEF", "", True), ("X Phase II/III", "", True), ("X Phase 2b/3", "", True),
                              ("X", "A Randomized Phase 3 Study of X", True), ("X Phase 1/2 GHI", "", False),
                              ("X Phase 1/2 in 3L patients", "", False), ("X Phase 2 cohort 3", "", False),
                              ("X Phase 1b/2", "", False), ("X", "", False)):
        if H.phase3({"name": name, "_d": {"nct_id": {"title": title}}}) is not want:
            fails.append(f"phase3({name!r}, {title!r}) is not {want}")
    if H.whole("Pelareorep GOBLET (Phase 1/2) Cohort 4 results", 33) != "Pelareorep GOBLET (Phase 1/2)":
        fails.append("whole() left a cut word or bracket: " + H.whole("Pelareorep GOBLET (Phase 1/2) Cohort 4 results", 33))
    p = os.path.join(H.SITE, "readouts", "oncology", "index.html")
    doc = io.open(p, encoding="utf-8").read()
    m = re.search(r"<h2>Phase 3 oncology readouts.*?</h2><div class=\"sub\">(\d+) readouts at (\d+) companies.*?<ul[^>]*>(.*?)</ul>",
                  doc, re.S)
    if not m:
        if os.environ.get("GITHUB_ACTIONS"):
            fails.append("the built page has no Phase 3 list")
    else:
        names = {}
        for r in H.load():
            if r.get("type") == "Readout" and H.phase3(r) and str(r.get("ta") or "").strip().lower() == "oncology":
                names.setdefault(str(r.get("t")), set()).add(H.whole(r.get("name")))
        lis = re.findall(r"<li><b>.*?\(([^()]+)\):</b>(.*?)</li>", m.group(3), re.S)
        n = 0
        for t, body in lis:
            for a in re.findall(r"<a [^>]*>(.*?)</a>", body, re.S):
                n += 1
                if html.unescape(a) not in names.get(html.unescape(t), set()):
                    fails.append(f"{t}: {html.unescape(a)!r} is not a Phase 3 oncology row in the dataset")
        if (n, len(lis)) != (int(m.group(1)), int(m.group(2))):
            fails.append(f"states {m.group(1)} readouts at {m.group(2)} companies, lists {n} at {len(lis)}")
        title = re.search(r"<title>(.*?)</title>", doc).group(1)
        if f"{n} in Phase 3" not in title:
            fails.append(f"title count differs from the list: {title}")
    for f in fails:
        print("  FAIL " + f)
    if fails:
        return 1
    print("OK -- the Phase 3 list on /readouts/oncology is the dataset's own, and its counts match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

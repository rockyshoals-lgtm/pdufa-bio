# -*- coding: utf-8 -*-
"""CI guard: /fda-approvals/<year> counts Type 1 new molecular entities exactly, and names the FDA's own novel count.

2026-12-24 (red team of PR 868): "Type 1" was matched with startswith, so three "Type 10 - New Indication Submitted as
Distinct NDA" records (Yeztugo twice, Ferabright) put 50 on /fda-approvals/2025 where Drugs@FDA types 47. Checks:
  * build_fda_approvals_months.is_type1 takes Type 1 and "Type 1 ... and Type 4 ..." and refuses Type 10 and the rest
  * the year page's lede Type 1 count, and the sum of its month table's Type 1 column, equal an exact recount of the
    Drugs@FDA cache (skipped when the year page is not built)
  * the page names the FDA's Novel Drug Approvals count for the year and links that FDA page
  * novel_note says a drug approved under two Type 1 applications is one drug

    python tests/test_fda_approvals_year.py
"""
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
CACHE = os.path.join(HERE, "_fda_approvals_months.json")
EXACT = re.compile(r"Type 1(?!\d)")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main():
    import build_fda_approvals_months as b
    fails = []

    cases = [("Type 1 - New Molecular Entity", True),
             ("Type 1 - New Molecular Entity and Type 4 - New Combination", True),
             ("Type 10 - New Indication Submitted as Distinct NDA - Not Consolidated", False),
             ("Type 10 - New Indication or Claim, Marketed Under This NDA", False),
             ("Type 2 - New Active Ingredient", False), ("Efficacy", False), ("", False)]
    for cls, want in cases:
        if b.is_type1({"class": cls}) is not want:
            fails.append(f"is_type1({cls!r}) is {not want}, want {want}")

    t1 = [{"app": "BLA1", "brand": "Alpha", "class": "Type 1 - New Molecular Entity"},
          {"app": "BLA2", "brand": "Alpha", "class": "Type 1 - New Molecular Entity"},
          {"app": "NDA3", "brand": "Beta", "class": "Type 1 - New Molecular Entity"}]
    saved = dict(b.FDA_NOVEL)
    try:
        b.FDA_NOVEL[1999] = {"n": 2, "read": "2000-01-05", "through": "1999-12-31", "url": "https://www.fda.gov/x"}
        note, _ = b.novel_note(1999, t1, True, lambda d: d.isoformat())
    finally:
        b.FDA_NOVEL.clear()
        b.FDA_NOVEL.update(saved)
    if "Alpha was approved under two" not in note or "3 Type 1 applications are 2 drugs" not in note:
        fails.append(f"novel_note does not count a two-application drug once: {note!r}")

    cache = json.load(io.open(CACHE, encoding="utf-8"))
    for yr in sorted(b.FDA_NOVEL):
        page = os.path.join(SITE, "fda-approvals", str(yr), "index.html")
        new = [x for k, v in cache.items() if k.startswith(f"{yr}-") and isinstance(v, dict)
               for x in (v.get("items") or []) if x.get("kind") == "new application"]
        want = sum(1 for x in new if EXACT.match(str(x.get("class") or "").strip()))
        if not os.path.exists(page):
            print(f"  skip /fda-approvals/{yr}: not built ({want} Type 1 in the cache)")
            continue
        doc = io.open(page, encoding="utf-8").read()
        lede = re.search(r"<!--APLEDE:BEGIN-->(.*?)<!--APLEDE:END-->", doc, re.S)
        m = re.search(r"Drugs@FDA types (\d+) of them as Type 1", text(lede.group(1)) if lede else "")
        if not m or int(m.group(1)) != want:
            fails.append(f"/fda-approvals/{yr} lede says {m.group(1) if m else 'no'} Type 1; the cache has {want}")
        # inject_mobile_polish.py wraps every table in <!--TW:B--><div class="pd-tw"> later in the rebuild (CI run
        # 51572975884 read that page as a table with no rows and failed); the wrapper is allowed, nothing else is.
        tab = re.search(r'<h2>By month</h2>(?:<!--TW:B--><div class="pd-tw">)?<table>(.*?)</table>', doc, re.S)
        col = sum(int(r[1]) for r in re.findall(r"<tr><td><a [^>]*>[^<]*</a></td><td>(\d+)</td><td>(\d+)</td>",
                                                tab.group(1) if tab else ""))
        if col != want:
            fails.append(f"/fda-approvals/{yr} month table's Type 1 column sums to {col}; the cache has {want}")
        f = b.FDA_NOVEL[yr]
        if f["url"] not in doc:
            fails.append(f"/fda-approvals/{yr} does not link {f['url']}")
        if f"Novel Drug Approvals for {yr} page lists {f['n']} novel drugs" not in text(doc):
            fails.append(f"/fda-approvals/{yr} does not give the FDA's own count of {f['n']}")

    if fails:
        print(f"FAIL test_fda_approvals_year: {len(fails)} problem(s); fix: python build_fda_approvals_months.py")
        for x in fails:
            print("   " + x)
        return 1
    print("  PASS /fda-approvals/<year>: Type 1 counted exactly (Type 10 refused), FDA novel counts named and linked")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""CI guard: drug pages state a year-only row as the year, a half-year row as the half, and a year-level window in the
company's own words (OMW 2026-12-24).

A row guided "in 2027" is stored dated 2027-12-31 with dp "year", and a row guided "in the first half of 2027" is stored
dated 2027-06-30, also dp "year", with `_d.guided_precision` "half". build_drug_pages.pretty() used to print both as the
quarter of the placeholder day ("Q4 2027", "Q2 2027") on 254 drug pages. This test checks the label function, and checks
every built drug page: each "Readout · Qn YYYY" it shows must belong to a quarter-precision row of a company the page
links.

    python tests/test_drug_pages_precision_labels.py
"""
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_drug_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")


def main():
    fails = []
    for args, want in ((("2027-12-31", "year"), "2027"), (("2027-06-30", "half"), "H1 2027"),
                       (("2027-12-31", "half"), "H2 2027"), (("2027-06-30", "quarter"), "Q2 2027"),
                       (("2027-03-01", "month"), "Mar 2027")):
        got = B.pretty(*args)
        if got != want:
            fails.append(f"pretty{args} = {got!r}, want {want!r}")
    if B.row_dp({"dp": "year", "_d": {"guided_precision": "half"}}) != "half":
        fails.append("row_dp: a half-year row stored as dp year is not read as half")
    if B.row_dp({"dp": "year", "_d": {"guided_precision": "year"}}) != "year":
        fails.append("row_dp: a year row changed precision")
    # a year-level window is stated in the company's own words (reviewer, 2026-12-24: Spyre, BridgeBio, Tectonic)
    for lab, want in (("late 2027 or early 2028", "late 2027 or early 2028"), ("late 2027/early 2028", "late 2027/early 2028"),
                      ("by the end of January 2027", "by the end of January 2027"), ("mid 2027", "mid 2027"),
                      ("summer 2027", "summer 2027"), ("in 2027", "2027"),
                      ("Readout mid-2027 (event-driven)", "2027")):
        got = B.pretty("2027-12-31", B.row_dp({"dp": "year", "_d": {"guided_precision": "year", "guided_label": lab}}))
        if got != want:
            fails.append(f"label {lab!r} printed {got!r}, want {want!r}")
    if B.prep("text:by the end of January 2027") != "" or B.prep("text:mid 2027") != "in":
        fails.append("prep(): wrong preposition before the company's words")
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    quarters = {}
    for r in rows:
        if B.row_dp(r) == "quarter" and re.match(r"^\d{4}-\d{2}", str(r.get("d") or "")):
            m = int(r["d"][5:7])
            quarters.setdefault(r["t"], set()).add(f"Q{(m - 1) // 3 + 1} {r['d'][:4]}")
    n = 0
    for f in sorted(glob.glob(os.path.join(SITE, "drug", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        tks = set(re.findall(r'href="/ticker/([A-Z0-9.\-]+)"', doc))
        ok = set().union(*(quarters.get(t, set()) for t in tks)) if tks else set()
        for q in set(re.findall(r"Readout &middot; (Q[1-4] \d{4})", doc)):
            n += 1
            if q not in ok:
                fails.append(f"/drug/{os.path.basename(os.path.dirname(f))}: shows Readout {q}, but no linked company "
                             f"has a quarter-precision row in {q}")
    if fails:
        print(f"FAIL -- {len(fails)} problem(s): " + "; ".join(fails[:12]))
        return 1
    print(f"OK -- year and half-year rows are labelled as stated; {n} quarter label(s) on drug pages each match a "
          f"quarter-precision row.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

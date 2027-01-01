# -*- coding: utf-8 -*-
"""CI guard: the footer's copyright year is the build's Eastern year (2027-01-01, Day 27 outside audit).

On New Year's Day 2027 every page still read "(c) 2026 pdufa.bio" because apply_legal_footer.py and thirteen builders
wrote the year by hand. The year now comes from copyright_year.py (PDUFA_ET_DATE when CI pins it, else the Eastern
clock). This fails if:
  * copyright_year.build_year() does not follow a pinned PDUFA_ET_DATE;
  * any live page (same walk and skip list as apply_legal_footer.py) carries a copyright year other than the build's,
    or a page with a footer carries no copyright line at all;
  * any builder or patch script at the repo root writes a copyright year by hand again.

Runs after the build (run_ci_guards.py). Locally: build first (python apply_legal_footer.py), then
    python tests/test_footer_copyright_year.py      (PLANT=1 puts a stale year on one page in memory and must FAIL)
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import copyright_year as CY  # noqa: E402
from apply_legal_footer import SKIP  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
# the site's own copyright line only ("&copy; 2027 pdufa.bio"): a CRL letter's OCR text can hold a bare (c) and digits
YEAR_RE = re.compile(r"(?:&copy;|\u00a9|&#169;|&#xa9;)\s*(\d{4})\s+(?:pdufa\.bio|Odin Catalyst)", re.I)
# a literal year after the copyright sign in Python source; the pattern is split so this file does not match itself
HAND_RE = re.compile(r"(?:&copy;|\u00a9) ?" + r"20\d\d")


def main():
    bad = []
    old = os.environ.get("PDUFA_ET_DATE")
    for pin, want in (("2027-01-01", 2027), ("2026-12-31", 2026), ("2031-06-15", 2031)):
        os.environ["PDUFA_ET_DATE"] = pin
        if CY.build_year() != want:
            bad.append(f"build_year() with PDUFA_ET_DATE={pin} gave {CY.build_year()}, expected {want}")
    if old is None:
        os.environ.pop("PDUFA_ET_DATE", None)
    else:
        os.environ["PDUFA_ET_DATE"] = old
    year = CY.build_year()

    plant = os.environ.get("PLANT") == "1"
    scanned = with_year = 0
    for root, _, fs in os.walk(SITE):
        for f in fs:
            if not f.endswith(".html") or f.startswith("_") or f in SKIP:
                continue
            p = os.path.join(root, f)
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            if plant and scanned == 0 and "&copy;" in doc:
                doc = doc.replace(f"&copy; {year}", f"&copy; {year - 1}", 1)
            scanned += 1
            ys = {int(y) for y in YEAR_RE.findall(doc)}
            rel = os.path.relpath(p, SITE).replace("\\", "/")
            if ys:
                with_year += 1
                if ys != {year}:
                    bad.append(f"{rel}: copyright year {sorted(ys)}, build year {year}")
            elif "is an independent publication" in doc:
                bad.append(f"{rel}: footer without a copyright line")

    for p in sorted(glob.glob(os.path.join(HERE, "*.py"))):
        src = io.open(p, encoding="utf-8", errors="replace").read()
        for m in HAND_RE.finditer(src):
            line = src.count("\n", 0, m.start()) + 1
            bad.append(f"{os.path.basename(p)}:{line}: copyright year written by hand ({m.group(0)})")

    if bad:
        print(f"FAIL: {len(bad)} problem(s)")
        for b in bad[:40]:
            print("  " + b)
        sys.exit(1)
    print(f"OK: {with_year:,} of {scanned:,} live pages print (c) {year}; no builder writes the year by hand")


if __name__ == "__main__":
    main()

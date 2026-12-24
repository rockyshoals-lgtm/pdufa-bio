# -*- coding: utf-8 -*-
"""A percent that rounds to zero reads 0.0%, never -0.0% or +0.0% (upkeep red team 2026-12-24), on every page.

Writers: build_runup_by_year.sg, sync_decision_runup_chip._sg (decision-page run-up and day-move figures, which
build_decision_faq.py copies into the FAQ), build_stock_runup.pct (ticker run-up tables), build_sls_deepdive._sg,
build_sls_hub.
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
RX = re.compile(r"(?<![\d.])(?:&minus;|[\u2212+\-])0\.0%")


def main():
    bad = []
    for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        h = io.open(p, encoding="utf-8", errors="replace").read()
        m = RX.findall(h)
        if m:
            bad.append(f"{os.path.relpath(p, SITE)}: {len(m)}")
    if bad:
        print(f"FAIL: {len(bad)} page(s) show a signed zero:\n  " + "\n  ".join(bad[:20]))
        return 1
    print("OK -- no signed zero on any page")
    return 0


def test_no_signed_zero():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())

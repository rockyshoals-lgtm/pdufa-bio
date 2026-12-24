# -*- coding: utf-8 -*-
"""A median that rounds to zero reads 0.0%, never -0.0% or +0.0% (upkeep red team 2026-12-24), on /runup-by-year."""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(HERE, "pdufa_site_src", "runup-by-year", "index.html")


def main():
    h = io.open(PAGE, encoding="utf-8").read()
    bad = re.findall(r"(?:&minus;|[-+\u2212])0\.0%", h)
    if bad:
        print(f"FAIL: /runup-by-year shows a signed zero ({len(bad)}): {bad[:3]}")
        return 1
    print("OK -- no signed zero on /runup-by-year")
    return 0


def test_no_signed_zero():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())

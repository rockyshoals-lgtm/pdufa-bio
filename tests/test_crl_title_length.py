# -*- coding: utf-8 -*-
"""CI guard: every indexable /crl page title fits Bing's 70-character limit.

WHY (2026-12-07, SEO thread): Bing Webmaster flags titles over 70 characters and cuts them in results; 680 /crl
titles ran past it, most of them letter pages ("FDA Complete Response Letter to Revance Therapeutics, Inc., BLA
761127, October 14, 2021 | pdufa.bio", 100). The builders now pick their title through title_fit.fit(), which keeps
the company, the later trade name, the ticker and the date before the site name. A title over the limit means a
builder bypassed it.

    python tests/test_crl_title_length.py
"""
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from title_fit import TITLE_LIMIT  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")


def main():
    bad, n = [], 0
    for p in sorted(glob.glob(os.path.join(SITE, "crl", "**", "index.html"), recursive=True)):
        head = io.open(p, encoding="utf-8", errors="replace").read(8000)
        if re.search(r'<meta name="robots" content="[^"]*noindex', head):
            continue
        m = re.search(r"<title[^>]*>(.*?)</title>", head, re.S)
        if not m:
            continue
        n += 1
        t = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
        if len(t) > TITLE_LIMIT:
            bad.append(f"  FAIL /{os.path.relpath(os.path.dirname(p), SITE)} ({len(t)}): {t}")
    print(f"/crl titles: {n} indexable page(s), limit {TITLE_LIMIT}")
    if bad:
        print("\n".join(bad[:40]) + (f"\n  ... and {len(bad) - 40} more" if len(bad) > 40 else ""))
        print("  fix: build the title with title_fit.fit() in the page's builder (build_crl_*.py)")
        return 1
    print("OK -- every /crl title fits")
    return 0


if __name__ == "__main__":
    sys.exit(main())

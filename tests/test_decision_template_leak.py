# -*- coding: utf-8 -*-
"""New decision pages must not carry the build template's (VERA-2026-07-07) facts in their head.

2026-12-25 (OMW live check): build_decision_page.py copied the template's og:description and TITLEDRUG key, so five
new pages (SGIOY-2026-06-01, UCBJY-2025-11-04, ALVO-2026-12-03, ALVO-2026-12-04, RDY-2026-12-04) told link previews
"Vera Therapeutics Inc. (VERA): Atacicept was approved on July 7, 2026" until the next rebuild rewrote them.
"""
import glob
import io
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
TEMPLATE = "VERA-2026-07-07"


def test_no_template_facts_in_decision_heads():
    bad = []
    pages = sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html")))
    assert len(pages) > 300, "decision pages not found -- guard cannot see"
    for p in pages:
        slug = os.path.basename(os.path.dirname(p))
        if slug.startswith("VERA-"):
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        head = doc[:doc.find("</head>")]
        for pat, what in ((r'<meta (?:property|name)="(?:og|twitter):description" content="[^"]*(?:Atacicept|Vera Therapeutics)', "og/twitter description"),
                          (r"<!--TITLEDRUG:[^>]*[Aa]tacicept", "TITLEDRUG key"),
                          (r"fda-decision/" + TEMPLATE, "template URL")):
            if re.search(pat, head):
                bad.append(f"{slug}: {what} carries the template's ({TEMPLATE}) facts")
    assert not bad, "\n  ".join(bad)


if __name__ == "__main__":
    test_no_template_facts_in_decision_heads()
    print("PASS")

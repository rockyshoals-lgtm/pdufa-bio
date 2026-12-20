# -*- coding: utf-8 -*-
"""fix_href_spaces.py -- no link on pdufa.bio carries a raw space (2026-12-20, red team on PR 755).

Drugs@FDA files multi-application letters under names with ", " or "; " in them, and openFDA returns those addresses
as is. 26 pages (150 links: decision pages' FDA label boxes, the monthly approval pages, /fda-approval-letters,
/fda-this-month, /adcomm/votes) linked them with the space, which some clients and crawlers do not open. The sources
are cleaned now (fda_url.py: the Drugs@FDA month cache, sync_fda_action_dates.py, link_fda_label_record.py, the
hand-sourced files), and this last pass writes any space left in an href as %20 on every built page, so a builder
that reads an older copy can never put one back. The FDA serves the %20 address (checked on two such letters).
Runs after every page builder, before the CI guards. Idempotent. Guard: tests/test_no_space_in_href.py.

    python fix_href_spaces.py
"""
import glob
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
RX = re.compile(r'href="(https?://[^"]* [^"]*)"')


def fix(doc):
    return RX.subn(lambda m: 'href="' + m.group(1).strip().replace(" ", "%20") + '"', doc)


def main():
    pages = links = 0
    for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if " " not in doc or not RX.search(doc):
            continue
        new, n = fix(doc)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            pages += 1
            links += n
    print(f"href spaces: {links} link(s) on {pages} page(s) written with %20")


if __name__ == "__main__":
    main()

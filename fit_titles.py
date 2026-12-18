# -*- coding: utf-8 -*-
"""fit_titles.py -- the last say on a page title's length: drop " | pdufa.bio" from any indexable title over 70.

2026-12-07 (SEO thread): Bing cuts a title at about 70 characters and Google near 60 pixels' worth, so on a long
title the reader sees the drug or the meeting cut off and never the brand anyway. The CRL, decision, drug and ticker
builders now fit their own titles (title_fit.py). Every other builder still appends " | pdufa.bio" to titles that run
past 70; this drops that suffix, and nothing else, so no fact, date or name changes. The event-page marking steps
already treat the suffix as optional (mark_event_pages_decided.py, audit 2026-09-07 C4).

The og:title, twitter:title and WebPage name follow the <title> only where they equalled it, so a social title an
owner wrote on purpose is left alone. sync_jsonld_name_to_title.py runs after this in the rebuild.

    python fit_titles.py [--dry-run]
"""
import argparse
import glob
import html
import io
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import title_fit

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdufa_site_src")
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
NOINDEX = re.compile(r'<meta[^>]+name="robots"[^>]+noindex', re.I)
SUFFIX = re.compile(r"\s*\|\s*pdufa\.bio\s*$")


def fit(title):
    """The title without " | pdufa.bio" when it runs past the limit; else unchanged."""
    if len(title) <= title_fit.TITLE_LIMIT:
        return title
    short = SUFFIX.sub("", title).strip()
    return short if short and short != title else title


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    changed = still = 0
    for p in sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        m = TITLE.search(doc)
        if not m or NOINDEX.search(doc[:m.start() + 4000]):
            continue
        old = html.unescape(m.group(1)).strip()
        new = fit(old)
        if new == old:
            if len(old) > title_fit.TITLE_LIMIT:
                still += 1
            continue
        out = doc[:m.start()] + f"<title>{html.escape(new, quote=False)}</title>" + doc[m.end():]
        # carriers that said exactly what the title said
        for attr in ('property="og:title"', 'name="twitter:title"'):
            out = re.sub(r'(<meta ' + re.escape(attr) + r' content=")([^"]*)(")',
                         lambda mm: mm.group(1) + (html.escape(new, quote=True) if html.unescape(mm.group(2)).strip() == old
                                                   else mm.group(2)) + mm.group(3), out, count=1)
        changed += 1
        if len(new) > title_fit.TITLE_LIMIT:
            still += 1
        if not a.dry_run:
            io.open(p, "w", encoding="utf-8").write(out)
    print(f"titles fitted: {changed} dropped ' | pdufa.bio'; {still} indexable title(s) still over "
          f"{title_fit.TITLE_LIMIT}" + (" [dry run]" if a.dry_run else ""))


if __name__ == "__main__":
    main()

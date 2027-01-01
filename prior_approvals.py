# -*- coding: utf-8 -*-
"""prior_approvals.py -- on an open application's page, the approval the same drug already has (2027-01-01).

WHY: Bing's AI answers cite this site for 43 to 94% of "<drug> pdufa date" questions and 7 to 17% of "<drug> fda approval"
questions (three months to December 30, 2026). The red team of PR 1053 found that about 20 open applications are for a
drug the FDA has already approved in another form or for another use, and that none of those pages said so. Each such
page now names the approved product, its use and the date, with the FDA's own letter, label or notice linked.

_prior_approvals.json is the only input: written by hand from the FDA documents it links. This script puts one marked
line under the "PDUFA date and application" block (inject_event_status.py) of each listed event page while that
application is open; a page that has lost its block (decided, withdrawn, past its date) loses the line too.
build_drug_pages.py answers "Has X been approved by the FDA?" from the same file. Idempotent; run after
inject_event_status.py. Guard: tests/test_prior_approvals.py.

    python prior_approvals.py [--dry-run]
"""
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--PRIA:B-->", "<!--PRIA:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
ANCHOR = "<!--EVST:E-->"


def notes():
    return json.load(io.open(os.path.join(HERE, "_prior_approvals.json"), encoding="utf-8"))["notes"]


def event_block(n):
    e = lambda s: html.escape(s, quote=False)  # noqa: E731
    links = ", ".join(f'<a href="{html.escape(s["url"], quote=True)}" rel="noopener">{e(s["label"])}</a>' for s in n["sources"])
    return (f'{B}<p class="evst" style="margin:-6px 0 14px;font-size:14.5px;line-height:1.7"><b>{e(n["label"])}:</b> '
            f'{e(n["text"])} {e(n["now"])} Source: {links}.</p>{E}')


def drug_answer(slug):
    """(question, answer) for /drug/<slug> while its application is open and the site holds no decision on it."""
    for n in notes():
        if slug in n["drugs"]:
            return f"Has {n['ingredient']} been approved by the FDA?", f"{n['answer']} {n['text']} {n['now']}"
    return None


def main(dry=False):
    want = {s: event_block(n) for n in notes() for s in n["events"]}
    placed = changed = 0
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if B not in doc and slug not in want:
            continue
        new = STRIP.sub("", doc)
        if slug in want and ANCHOR in new:
            new = new.replace(ANCHOR, ANCHOR + want[slug], 1)
            placed += 1
        if new != doc:
            changed += 1
            if not dry:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"Earlier approvals: {placed} open event page(s) name the approval the drug already has; {changed} file(s) changed"
          + (" (dry run)" if dry else ""))
    return placed


if __name__ == "__main__":
    main("--dry-run" in sys.argv)

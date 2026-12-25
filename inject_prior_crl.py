# -*- coding: utf-8 -*-
"""inject_prior_crl.py -- an open resubmission row's event page links the complete response letter it answers.

2026-12-25 (OMW, coordinator): the event pages of resubmitted applications (Unicycive OLC, Corcept relacorilant,
Aquestive Anaphylm, Atara tab-cel, Biohaven troriluzole, and the not-announced rows Disc bitopertin, AbbVie trenibotE,
Telix Zircaix) did not link the FDA's earlier letter, though each letter has its own /fda-decision page. A row
names it in _d.prior_crl {date (the letter's date), page}. For a dated row the line goes after the event page's
source line (marker PRIORCRL); a row whose goal date is not announced carries the same line inside its no-goal-date
card (fix_not_announced_pages.prior_crl), so it is skipped here. A page that is not on the site is never linked.
Idempotent; run after inject_event_page_source.py. Facts only, not investment advice.

    python inject_prior_crl.py [--dry-run]
"""
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
BLOCK = re.compile(r"<!--PRIORCRL:B-->.*?<!--PRIORCRL:E-->", re.S)


def line(c):
    page, day = str(c.get("page") or ""), str(c.get("date") or "")
    if not (page.startswith("/fda-decision/") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day)
            and os.path.exists(os.path.join(SITE, page.strip("/"), "index.html"))):
        return ""
    y, m, d = (int(x) for x in day.split("-"))
    return ('<!--PRIORCRL:B--><div class="note" style="margin:8px 0;font-size:13.5px;line-height:1.6">This is a '
            f'resubmission: the FDA issued a complete response letter on this application on {MONTHS[m - 1]} {d}, {y} '
            f'(<a href="{html.escape(page)}">that decision</a>).</div><!--PRIORCRL:E-->')


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    n = 0
    for r in rows:
        d = r.get("_d") or {}
        if r.get("type") != "PDUFA" or str(r.get("st")) not in ("Upcoming", "Under review") or not d.get("prior_crl"):
            continue
        if str(d.get("goal_date") or "").startswith("not announced"):
            continue
        slug = d.get("event_slug") or str(r.get("url") or "").rstrip("/").split("/")[-1]
        p = os.path.join(SITE, "pdufa", slug, "index.html")
        if not os.path.exists(p):
            continue
        doc = io.open(p, encoding="utf-8").read()
        new = line(d["prior_crl"])
        out = BLOCK.sub(lambda _: new, doc) if "<!--PRIORCRL:B-->" in doc else (
            doc.replace("<!--SRC:END-->", "<!--SRC:END-->" + new, 1) if new and "<!--SRC:END-->" in doc else doc)
        if out != doc:
            n += 1
            if not dry:
                io.open(p, "w", encoding="utf-8").write(out)
    print(f"prior complete response letters: {n} event page(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())

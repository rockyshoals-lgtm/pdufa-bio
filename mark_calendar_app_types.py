# -*- coding: utf-8 -*-
"""Add the application-type pill and "filed for" line to open PDUFA rows on the calendar pages (2026-12-06).

    python mark_calendar_app_types.py           # add   (shape_calendar.py calls this after it shapes the page)
    python mark_calendar_app_types.py --strip   # remove (shape_calendar.py --undo calls this first)

The calendar is edited in place by many scripts that read a row's .d text as its name. So the extra line (a block
span at the end of the .d div, keeping the row's '</div></a>' ending) lives only between the last writer and the
deploy: shape_calendar.py --undo strips it before any writer runs and shape_calendar.py adds it back after them,
between APT markers. The values come from the gate-checked dataset fields
(app_type_labels.fields); a row with no sourced field gets nothing. One legend line goes above the list holding the first row.
"""
import argparse
import glob
import io
import json
import os
import re

import app_type_labels as APL

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")

ROW = re.compile(r'(<a class="row"[^>]*\bhref="(/pdufa/[^"]+)"[^>]*>)(.*?)(</a>)', re.S)
DAY = re.compile(r'<div class="t">[^<]*?(\d{4}-\d{2}-\d{2})')
# never runs past a row's end or into another marker, so an orphan B marker cannot eat the rows after it
STRIP = re.compile(r"<!--APT(CSS|LG|):B-->(?:(?!<!--APT|</a>).)*?<!--APT\1:E-->", re.S)


def pages():
    out = [os.path.join(SITE, "calendar", "index.html")]
    out += sorted(glob.glob(os.path.join(SITE, "calendar", "*", "index.html")))
    out += sorted(glob.glob(os.path.join(SITE, "calendar", "*", "*", "index.html")))
    return [p for p in out if os.path.exists(p)]


def load_rows():
    src = io.open(DATASET, encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def mark(doc, rows):
    doc = STRIP.sub("", doc)
    n = 0

    def sub(m):
        nonlocal n
        day = DAY.search(m.group(3))
        r = APL.open_row(rows, url=m.group(2), date=day.group(1) if day else None)
        ln = APL.line((r or {}).get("_d")) if r else ""
        body = m.group(3)
        if not ln or not body.endswith("</div>"):
            return m.group(0)
        n += 1
        # inside the .d div, so the row still ends '</div></a>' for every reader that parses rows that way
        return m.group(1) + body[:-len("</div>")] + "<!--APT:B-->" + ln + "<!--APT:E--></div>" + m.group(4)

    doc = ROW.sub(sub, doc)
    if n:
        doc = doc.replace("</head>", "<!--APTCSS:B-->" + APL.CSS + "<!--APTCSS:E--></head>", 1)
        r0 = doc.find('<a class="row"')
        i = doc.rfind('<div class="grid"', 0, r0) if r0 >= 0 else -1
        if i >= 0:
            doc = doc[:i] + "<!--APTLG:B-->" + APL.legend() + "<!--APTLG:E-->" + doc[i:]
    return doc, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strip", action="store_true")
    run(ap.parse_args().strip)


def run(strip=False):
    rows = [] if strip else load_rows()
    total = changed = 0
    for p in pages():
        doc = io.open(p, encoding="utf-8").read()
        new, n = (STRIP.sub("", doc), 0) if strip else mark(doc, rows)
        total += n
        if new != doc:
            changed += 1
            io.open(p, "w", encoding="utf-8").write(new)
    print(("stripped application-type lines from %d calendar page(s)" % changed) if strip else
          ("application-type lines on %d calendar row(s); %d page(s) changed" % (total, changed)))


if __name__ == "__main__":
    main()

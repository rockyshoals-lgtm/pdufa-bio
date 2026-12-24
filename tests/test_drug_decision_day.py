# -*- coding: utf-8 -*-
"""CI guard: a drug page dates an FDA decision by the day its decision page verified (OMW 2026-12-24).

/drug/ivonescimab said the FDA "issued a Complete Response Letter ... on Nov 15, 2026", Summit's announcement day;
the FDA's letter (BLA 761524) is dated Nov 13, and the decision page said so. Six CRL drug pages had the same fault.

Fails, on the rendered /drug pages, when a catalyst-history row linking to /fda-decision/{key}:
  - opens on a day other than the decision page's verified "FDA action day", or
  - gives a bare day where the decision page has no FDA record of the action day (it must say "announced").

    python tests/test_drug_decision_day.py
"""
import datetime
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
ROW = re.compile(r'<a class="row" href="/fda-decision/([A-Z]{1,6}-\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</a>', re.S)
NO_FDA = re.compile(r"FDA action day (?:not yet posted|not found in a public FDA record)|No FDA record of the action day")


def _txt(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def main():
    verified = {}
    fails, n = [], 0
    for p in sorted(glob.glob(os.path.join(SITE, "drug", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        for key, inner in ROW.findall(doc):
            t = _txt(inner)
            m = re.match(r"FDA decision · (announced )?([A-Z][a-z]{2} \d{1,2}, \d{4})", t)
            if not m:
                continue
            if key not in verified:
                dp = os.path.join(SITE, "fda-decision", key, "index.html")
                d = io.open(dp, encoding="utf-8", errors="replace").read() if os.path.exists(dp) else ""
                vb = re.search(r"<!--VERIFIED:BEGIN-->(.*?)<!--VERIFIED:END-->", d, re.S)
                verified[key] = _txt(vb.group(1)) if vb else ""
            v = verified[key]
            n += 1
            fa = re.search(r"FDA action day ([A-Z][a-z]+ \d{1,2}, \d{4})", v)
            shown = datetime.datetime.strptime(m.group(2), "%b %d, %Y").date()
            if fa:
                fday = datetime.datetime.strptime(fa.group(1), "%B %d, %Y").date()
                if shown != fday or m.group(1):
                    fails.append(f"/drug/{slug}: row for {key} reads {t[:60]!r}; its decision page verified "
                                 f"FDA action day {fa.group(1)}")
            elif NO_FDA.search(v) and not m.group(1):
                fails.append(f"/drug/{slug}: row for {key} reads {t[:60]!r} with no FDA record of the action day; "
                             f"it must say the day is the announcement")
    if fails:
        print(f"FAIL -- {len(fails)} drug page decision row(s) dated off the decision page's verified day:")
        for f in fails[:40]:
            print("  " + f)
        return 1
    print(f"OK -- {n} drug page decision rows dated by their decision page's verified day.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

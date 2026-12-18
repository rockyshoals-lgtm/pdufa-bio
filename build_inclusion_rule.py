# -*- coding: utf-8 -*-
"""State which companies the calendar lists, on /methodology and /coverage. Idempotent.

Why (2026-12-06): David's builder plan of Dec 6 compared pdufa.bio's December 2026 PDUFA count with
another calendar's and asked that any inclusion filter be stated plainly. Every dataset row carries a
stock ticker, so a privately held sponsor's FDA date has no row. Saol Therapeutics is the live case:
its release of July 28, 2026 (PR Newswire, Roswell, Ga.) calls Saol "a privately held, clinical-stage
pharmaceutical company" and says the FDA "set a Prescription Drug User Fee Act (PDUFA) target action
date of Dec. 30, 2026" for the resubmitted SL1009 (DCA) NDA in pyruvate dehydrogenase complex
deficiency (PDCD). Saol's news page shows no later change to that date as of 2026-12-06 (its Sep 15,
2026 financing release restates Dec 30).

Writes between <!--INCLUSION:BEGIN--> and <!--INCLUSION:END--> so reruns replace, never duplicate.

    python build_inclusion_rule.py
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
METH = os.path.join(SITE, "methodology", "index.html")
COV = os.path.join(SITE, "coverage", "index.html")

SAOL_URL = ("https://www.prnewswire.com/news-releases/saol-therapeutics-announces-the-acceptance-of-resubmission-"
            "of-sl1009-dca-by-the-fda-with-pdufa-date-of-dec-30-2026-302836586.html")

METH_BLOCK = (
    '<!--INCLUSION:BEGIN--><h2 id="which-companies">Which companies the calendar lists</h2>'
    '<p class="sub">Every row on pdufa.bio is tied to a company whose stock trades: each row is keyed to a '
    'ticker. A company listed outside the US appears under its US ADR or '
    'over-the-counter symbol. A privately held sponsor has no stock, so its FDA dates are not on the calendar '
    'even when the sponsor announces them; <a href="/coverage">coverage</a> names the current case.</p>'
    '<!--INCLUSION:END-->')

COV_BULLET = (
    '<!--INCLUSION:BEGIN--><br>&bull; <b>Privately held sponsors</b> are not listed, because every row is tied to a '
    'traded stock. The current case: Saol Therapeutics, a private company, has an FDA goal date of December 30, '
    '2026 for SL1009 (dichloroacetate) in pyruvate dehydrogenase complex deficiency '
    f'(<a href="{SAOL_URL}" rel="nofollow noopener">Saol release, July 28, 2026</a>).<!--INCLUSION:END-->')

METH_ANCHOR = "<!--PRECISION:BEGIN-->"
COV_ANCHOR = "assets without a registered trial or filing are out of scope."


def put(path, anchor, block, after):
    t = io.open(path, encoding="utf-8").read()
    t = re.sub(r"<!--INCLUSION:BEGIN-->.*?<!--INCLUSION:END-->", "", t, flags=re.S)
    if t.count(anchor) != 1:
        print(f"FAIL: anchor not found once in {os.path.relpath(path, HERE)}")
        return False
    t = t.replace(anchor, anchor + block if after else block + anchor, 1)
    io.open(path, "w", encoding="utf-8").write(t)
    print(f"{os.path.relpath(path, HERE)}: inclusion rule written")
    return True


def main():
    ok = put(METH, METH_ANCHOR, METH_BLOCK, after=False)
    ok = put(COV, COV_ANCHOR, COV_BULLET, after=True) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

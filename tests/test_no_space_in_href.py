# -*- coding: utf-8 -*-
"""CI guard: no link on a built page carries a raw space (2026-12-20, red team on PR 755).

/fda-decision/AZN-2026-02-20's approval-letter link read ".../appletter/2026/210259Orig1s012, 216387Orig1s006ltr.pdf",
a Drugs@FDA file name with ", " in it; 26 pages carried 150 such links. fix_href_spaces.py writes them %20 after every
builder; this checks every built page, and that fda_url.clean() and fix_href_spaces.fix() do what they say.

Plant (must FAIL): PLANT=raw (the page check sees a planted raw-space link).

    python tests/test_no_space_in_href.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import fix_href_spaces as F  # noqa: E402
from fda_url import clean  # noqa: E402


def test_no_space_in_href():
    bad = []
    u = "http://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/210259Orig1s012, 216387Orig1s006ltr.pdf"
    if clean(u) != "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/210259Orig1s012,%20216387Orig1s006ltr.pdf":
        bad.append(f"fda_url.clean gave {clean(u)}")
    new, n = F.fix('<a href="https://x.gov/a; b.pdf">x</a> <a href="https://x.gov/ok.pdf">y</a>')
    if n != 1 or 'href="https://x.gov/a;%20b.pdf"' not in new:
        bad.append(f"fix_href_spaces.fix gave {new!r}")
    docs = [(p, io.open(p, encoding="utf-8", errors="replace").read())
            for p in glob.glob(os.path.join(HERE, "pdufa_site_src", "**", "*.html"), recursive=True)]
    if os.environ.get("PLANT") == "raw":
        docs.append(("planted", '<a href="https://www.accessdata.fda.gov/a, b.pdf">x</a>'))
    for p, doc in docs:
        for m in F.RX.finditer(doc):
            bad.append(f"{os.path.relpath(p, HERE) if p != 'planted' else p}: {m.group(1)[:120]}")
    assert not bad, f"{len(bad)} link(s) with a raw space:\n  " + "\n  ".join(bad[:20])


if __name__ == "__main__":
    test_no_space_in_href()
    print("OK no raw spaces in links")

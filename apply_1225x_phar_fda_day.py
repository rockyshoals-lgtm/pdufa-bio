# -*- coding: utf-8 -*-
"""OMW 2026-12-25: JOENJA pediatric CRL (PHAR-2026-02-02) gets the FDA's own action day, January 30, 2026.

The CRL itself is not in the FDA's public CRL file, and Pharming's February 1, 2026 release does not date it. The FDA's
September 11, 2026 approval letter for the resubmission, NDA 217759 S-006, says the April 24, 2026 amendment
"constituted a complete response to our January 30, 2026, action letter" (read at accessdata.fda.gov Dec 25).

PR 931 first recorded this day, but the rebuild guards rejected it (upkeep, #943): a CRL page may cite an approval
letter only where tests/test_decision_citations_match.py's CRL_DATED_BY_APPROVAL names it (as REGN-2025-04-21's
does), and the page's own paragraph still said it "gives no FDA action day and no early or late margin", which
tests/test_decision_timing_current.py rejects once the Verified line has both days. This sets the archive record,
names the letter in CRL_DATED_BY_APPROVAL, rewrites the key-facts row, the h1 and that sentence, and gives the
day on /crl/2026, /crl/2026/february and the February 2 day page, where it stays listed (as Aquestive's
Jan 30 letter does), not on the January 30 day page. The rebuild's
injectors (inject_fda_action_record, rewrite_decision_snippets, fix_decision_h1_action_date) then state the day.
Goal date January 31, 2026 is Pharming's own disclosure (October 1, 2025 release), so the FDA acted 1 day early.
The page made no false claim (it said the day was not found), so no /corrections entry. Idempotent.
Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SLUG = "PHAR-2026-02-02"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/217759Orig1s006ltr.pdf"
RECORD = {"basis": "OMW 2026-12-25: FDA record read (the FDA's September 11, 2026 approval letter for NDA 217759 S-006: "
                   "'a complete response to our January 30, 2026, action letter')",
          "date": "2026-01-30", "name": "JOENJA (leniolisib) pediatric sNDA", "oc": "CRL",
          "record": "NDA 217759 S-006 approval letter, September 11, 2026", "source_url": LETTER,
          "terms": ["JOENJA", "leniolisib"]}
SWAPS = [
    ('<div class="kv"><span>FDA decision date</span><b>not found in a public FDA record</b></div>',
     '<div class="kv"><span>FDA decision date</span><b>2026-01-30</b></div>'),
    ('<span class="g">FDA Complete Response Letter</span>: announced Feb 1, 2026</h1>',
     '<span class="g">FDA Complete Response Letter</span>: Jan 30, 2026 (announced Feb 1, 2026)</h1>'),
    ("The FDA's own letter is not in the FDA's public file of complete response letters, so this page gives no FDA "
     "action day and no early or late margin.",
     "The letter itself is not in the FDA's public file of complete response letters; the FDA's September 11, 2026 "
     "approval letter for the resubmission (NDA 217759 S-006) dates it January 30, 2026, so the FDA acted 1 day "
     "before the goal date."),
]


# /crl/2026 and its February page, patched in place (a local build_crl_months run would strip the CI-injected scripts;
# the rebuild's own build_crl_months run draws the same two strings from the archive record).
CRL_SWAPS = [("(PHAR, listed 2026-02-02; no FDA action day on record)", "(PHAR, FDA action 2026-01-30)"),
             ('class="dt">2026-02-02 (no FDA action day on record)</td><td>PHAR</td>',
              'class="dt">2026-01-30</td><td>PHAR</td>'),
             ("<td>JOENJA (leniolisib)</td><td>2026-02-02 (no FDA action day on record)</td>",
              "<td>JOENJA (leniolisib)</td><td>2026-01-30</td>")]
for _ap in ("'", "&#x27;"):
    CRL_SWAPS.append(("a Complete Response Letter on JOENJA (leniolisib) (PHAR) is listed under February 2, 2026; the FDA"
                      + _ap + "s action day is not in a public FDA record.",
                      "the Complete Response Letter on JOENJA (leniolisib) (PHAR) is dated January 30, 2026 and was announced "
                      "on February 1, 2026; it is listed under February 2, 2026, the first US trading day after that "
                      "announcement."))
CRL_PAGES = [os.path.join("crl", "2026", "index.html"), os.path.join("crl", "2026", "february", "index.html"),
             os.path.join("crl", "2026", "february", "2", "index.html")]


def main():
    p = os.path.join(HERE, "_fda_action_archive.json")
    arch = json.load(io.open(p, encoding="utf-8"))
    na = 0
    if (arch.get(SLUG) or {}).get("date") != RECORD["date"]:
        arch[SLUG] = dict(RECORD, checked=eastern_today().isoformat())
        io.open(p, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False) + "\n")
        na = 1
    pg = os.path.join(HERE, "pdufa_site_src", "fda-decision", SLUG, "index.html")
    doc = io.open(pg, encoding="utf-8").read()
    new = doc
    for a, b in SWAPS:
        if b not in new:
            new = new.replace(a, b, 1)
    if new != doc:
        io.open(pg, "w", encoding="utf-8", newline="").write(new)
    nc = 0
    for rel in CRL_PAGES:
        cp = os.path.join(HERE, "pdufa_site_src", rel)
        d = io.open(cp, encoding="utf-8").read()
        d2 = d
        for a, b in CRL_SWAPS:
            d2 = d2.replace(a, b)
        if d2 != d:
            io.open(cp, "w", encoding="utf-8", newline="").write(d2)
            nc += 1
    print(f"done: {na} archive record, {int(new != doc)} decision page, {nc} CRL page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

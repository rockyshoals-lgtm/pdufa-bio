# -*- coding: utf-8 -*-
"""CI guard: a date the CRL month, year and day pages print as the FDA's action on a tracked decision is the FDA action
day that decision's own page states.

WHY (2026-12-01): /decisions/crl files a CRL under the company's announcement day when that comes after the FDA's letter
(Summit: letter dated Nov 13, announced Nov 15). build_crl_months.py printed that filing day as "FDA action": /crl/2026/
november said "Ivonescimab (SMMT, FDA action 2026-11-15)" while the FDA's own letter is dated November 13. 30 of the 46
tracked CRLs carried a wrong day. Checks, on every /crl/{y}, /crl/{y}/{m} and /crl/{y}/{m}/{d} page:

  1. every "(..., FDA action YYYY-MM-DD)" in a lede names a tracked decision whose page states that FDA action day;
  2. every tracked-CRL table row (date cell, then the decision page link) shows that page's FDA action day, or, where
     the page has none, marks the date "(announced)" or "(no FDA action day on record)", or shows the letter date
     printed by the red-teamed company announcement matched to that page, as "YYYY-MM-DD (letter, per Company)"
     (2026-12-02: Zynyz, letter Feb 27, 2026 per Incyte's 8-K; the FDA's letter for a supplement is not released).

Plant (must FAIL): PLANT=filed (the November page shows Summit's filing day as the FDA action day).

    python tests/test_crl_action_dates.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_crl_months as b  # noqa: E402

ROW = re.compile(r'<tr><td class="dt">(?:<a [^>]*>)?([^<]+)(?:</a>)?</td><td>([A-Z0-9.]+)</td><td>(?:(?!</tr>).)*?</td>'
                 r'<td><a href="(/fda-decision/[^"]+)">decision page</a></td></tr>', re.S)
DAYROW = re.compile(r'<tr><td>([A-Z0-9.]+)</td><td>[^<]*</td><td>([^<]+)</td><td><a href="(/fda-decision/[^"]+)">'
                    r'decision page</a></td></tr>')
LEDE = re.compile(r"\(([A-Z0-9.]+), FDA action (\d{4}-\d{2}-\d{2})\)")


def test_crl_action_dates():
    plant = os.environ.get("PLANT", "")
    crl, _ = b.tracked()
    by_tk = {}
    for rows in crl.values():
        for iso, t, _, href in rows:
            by_tk.setdefault(t, []).append(href)
    ann = b.announced()
    byid = {r["id"]: r for r in ann}
    company = {h: byid[i] for i, h in b.match_all(ann, [o for v in crl.values() for o in v]).items() if h}
    bad, n = [], 0
    pages = glob.glob(os.path.join(SITE, "crl", "20[0-9][0-9]", "index.html")) \
        + glob.glob(os.path.join(SITE, "crl", "20[0-9][0-9]", "*", "index.html")) \
        + glob.glob(os.path.join(SITE, "crl", "20[0-9][0-9]", "*", "[0-9]*", "index.html"))
    for p in sorted(pages):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        rel = "/" + os.path.relpath(os.path.dirname(p), SITE).replace(os.sep, "/")
        if plant == "filed" and rel == "/crl/2026/november":
            doc = doc.replace("SMMT, FDA action 2026-11-13", "SMMT, FDA action 2026-11-15")
        for cell, t, href in ROW.findall(doc) + [(c, t, h) for t, c, h in DAYROW.findall(doc)]:
            n += 1
            a, an = b.page_dates(href)
            cell = cell.strip()
            rec = company.get(href) or {}
            said = f"{rec['crl_date']} (letter, per {rec['company_short']})" if rec.get("crl_date") else None
            ok = cell == a if a else (cell.endswith("(announced)") or cell.endswith("(no FDA action day on record)")
                                      or cell == said)
            if not ok:
                bad.append(f"{rel}: {t} row shows {cell!r}; {href} states FDA action day {a}")
        for t, iso in LEDE.findall(doc):
            n += 1
            days = {b.page_dates(h)[0] for h in by_tk.get(t, [])}
            if iso not in days:
                bad.append(f"{rel}: lede says {t} FDA action {iso}; its decision page(s) state {sorted(d for d in days if d)}")
    assert n >= 20, f"only {n} tracked-CRL dates found on the CRL pages"
    assert not bad, "CRL pages print a wrong FDA action day:\n  " + "\n  ".join(bad[:30])


if __name__ == "__main__":
    test_crl_action_dates()
    print("OK CRL action dates")

# -*- coding: utf-8 -*-
"""apply_1224zr_orgo_amnuvx.py -- Organogenesis's knee osteoarthritis product is named Amnuvx (formerly ReNu).

Organogenesis 10-Q for the quarter ended September 30, 2026, filed November 5, 2026 (read 2026-12-24 on sec.gov):
"In December 2025, we completed a planned Type B meeting with the FDA ... resulting in confirmation to initiate a
rolling BLA for Amnuvx." ... "We initiated our rolling BLA submission in December 2025 and completed the submission on
April 24, 2026." The company's Q3 2026 call (November 5, 2026) calls it "Amnuvx (formerly ReNu program)". The row is
renamed "Amnuvx (formerly ReNu)", so ReNu stays on every page that names it (people still search for it). The event
page keeps its address (/pdufa/ORGO-renu, the row's own url); the drug page moves /drug/renu -> /drug/amnuvx with a
permanent redirect held in _drug_slug_folds.json, so build_drug_pages.py keeps it. Idempotent. Facts only.
"""
import io, json, os

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, "pdufa_site_src", "api", "v1", "dataset.mjs")
ID = "pdufa_orgo_2027-04-24"
NAME = "Amnuvx (formerly ReNu) - knee osteoarthritis pain (BLA)"
NOTE = ("Named Amnuvx in Organogenesis's 10-Q filed November 5, 2026 (the BLA submitted April 24, 2026); the company's "
        "Q3 2026 call calls it 'formerly ReNu program'. Renamed 2026-12-24; the event page keeps /pdufa/ORGO-renu.")
URL = "https://www.sec.gov/Archives/edgar/data/1661181/000119312526449888/orgo-20260930.htm"

s = io.open(P, encoding="utf-8").read()
i, j = s.index("["), s.rindex("]") + 1
rows = json.loads(s[i:j])
n = 0
for r in rows:
    if r.get("id") == ID:
        if r.get("name") != NAME:
            r["name"] = NAME
            n += 1
        d = r.setdefault("_d", {})
        for k, v in (("name_note", NOTE), ("name_source_url", URL)):
            if d.get(k) != v:
                d[k] = v
                n += 1
if n:
    io.open(P, "w", encoding="utf-8").write(s[:i] + json.dumps(rows, indent=1, ensure_ascii=True) + s[j:])
print("orgo amnuvx:", f"{n} field(s) written" if n else "already there")

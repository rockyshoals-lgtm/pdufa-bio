# -*- coding: utf-8 -*-
"""apply_1224zp_orgo_pdufa_extension.py -- Organogenesis (ORGO) knee osteoarthritis BLA: the company expects its
April 24, 2027 PDUFA date to be extended.

OMW date sweep 2026-12-24 (Eastern). Organogenesis 10-Q for the quarter ended September 30, 2026, filed November 5, 2026
(accession 0001193125-26-449888), Amnuvx section (read 2026-12-24 on sec.gov): "During the third quarter, the FDA
completed a Pre-License Inspection of our Norwood Facility and identified 18 items requiring remediation." ...
(two sentences on, after the FDA's information requests on the clinical data and the company's plan to finish the
Norwood remediation by September 30, 2027) "Accordingly, the PDUFA target action date is expected to be extended from
April 24, 2027." The same filing names the
program Amnuvx (the company's Q3 call: "formerly ReNu program"). No new date is given, so the row keeps 2027-04-24 (the
last date stated) and the event pages carry the company's own sentences via inject_sponsor_caveat.py, as for Cogent
(apply_1208_cogt_rems_update.py). Not a Complete Response Letter. Idempotent. Facts only, not investment advice.
"""
import io, json, os

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, "pdufa_site_src", "api", "v1", "dataset.mjs")
ID = "pdufa_orgo_2027-04-24"
URL = "https://www.sec.gov/Archives/edgar/data/1661181/000119312526449888/orgo-20260930.htm"
SET = {
    "sponsor_caveat": ("During the third quarter, the FDA completed a Pre-License Inspection of our Norwood Facility and "
                       "identified 18 items requiring remediation."),
    "sponsor_caveat_2": "Accordingly, the PDUFA target action date is expected to be extended from April 24, 2027.",
    # the second sentence is the company's own (it follows its remediation timeline), not its report of the FDA's
    "sponsor_caveat_2_lead": ":",
    "sponsor_caveat_source": "Organogenesis 10-Q, filed November 5, 2026",
    "sponsor_caveat_url": URL,
    "sponsor_caveat_date": "2026-11-05",
    "sponsor_caveat_checked": "2026-12-24",
    "sponsor_caveat_cal": "Organogenesis expects this PDUFA date to be extended (10-Q 2026-11-05)",
}

s = io.open(P, encoding="utf-8").read()
i, j = s.index("["), s.rindex("]") + 1
rows = json.loads(s[i:j])
n = 0
for r in rows:
    if r.get("id") == ID:
        d = r.setdefault("_d", {})
        for k, v in SET.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
if n:
    io.open(P, "w", encoding="utf-8").write(s[:i] + json.dumps(rows, indent=1, ensure_ascii=True) + s[j:])
print("orgo pdufa extension:", f"{n} field(s) written" if n else "already there")

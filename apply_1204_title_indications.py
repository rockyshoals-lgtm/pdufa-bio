# -*- coding: utf-8 -*-
"""apply_1204_title_indications.py -- decision-page titles name the disease people search for.

2026-12-04 (SEO line, OMW): 22 approvals decided since 2026-09-01 had no `title_indication`, so their <title> read
"<Brand> Approved <date> | TK FDA Decision | pdufa.bio" without the indication that searchers type
("welgemda fda approval limb girdle"). rewrite_decision_snippets.py already puts a row's title_indication into the
title (100-character cap, brand-only fallback). Each phrase below is a shortening of that row's own `indication`
field, already published on the page from its source; no new fact is added. Rows left out on purpose:
pdufa_mrk_2026-09-21 (a label update, not a new indication), pdufa_nuvb_2027-01-04 (an sNDA that updates
response data), pdufa_bayry_2026-11-30 (its drug name already names HER2-mutant NSCLC) and three whose title has no room
for a clear phrase inside 100 characters (pdufa_ions_2026-09-22, pdufa_rhhby_2026-11-30, pdufa_rhhby_2026-12-18).
Phrases are short because the title is: FOP, SMA, BCC, SSI and LGMD2I/R9 are the terms in each row's indication. Idempotent: a row that already has a title_indication is left as it is.
Facts only; not investment advice.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")

# id -> (short title indication, a word that must appear in the row's own `indication`, as a check)
TITLES = {
    "pdufa_tlx_2026-09-11": ("Glioma PET Imaging", "glioma"),
    "pdufa_lly_2026-09-18": ("ESR1m Breast Cancer", "ESR1"),
    "pdufa_rare_2026-09-19": ("Sanfilippo Type A", "Sanfilippo"),
    "pdufa_rhhby_2026-09-25": ("Childhood-Onset Nephrotic Syndrome", "nephrotic"),
    "pdufa_incy_2026-09-26": ("FOP", "FOP"),
    "pdufa_mirm_2026-09-26": ("FOP", "FOP"),
    "pdufa_bfri_2026-09-28": ("Superficial BCC", "sBCC"),
    "pdufa_srrk_2026-09-30": ("SMA", "SMA"),
    "pdufa_phar_2026-10-24": ("APDS in Children", "APDS"),
    "pdufa_cytk_2026-11-14": ("Obstructive HCM", "hypertrophic cardiomyopathy"),
    "pdufa_btai_2026-11-14": ("At-Home Agitation", "agitation"),
    "pdufa_bbio_2026-11-27": ("LGMD2I/R9", "LGMD2I/R9"),
    "pdufa_pypd_2026-11-28": ("Colorectal SSI", "surgical site infections"),
    "pdufa_cogt_2026-11-30": ("GIST After Imatinib", "imatinib"),
    "pdufa_nuvl_2026-11-27": ("ALK-Positive NSCLC", "ALK-positive"),
    "pdufa_regn_2026-11-30": ("Generalized Myasthenia Gravis", "myasthenia gravis"),
    "pdufa_abbv_2026-12-31": ("Parkinson's Disease", "Parkinson"),
    "pdufa_bayry_2026-12-31": ("CKD in Type 1 Diabetes", "type 1 diabetes"),
}

src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
by_id = {r.get("id"): r for r in rows}
n = 0
for rid, (ti, must) in TITLES.items():
    r = by_id.get(rid)
    if not r or r.get("oc") != "Approved":
        print(f"  skip {rid}: not an approved row")
        continue
    d = r.setdefault("_d", {})
    if d.get("title_indication"):
        continue
    if must.lower() not in str(d.get("indication") or "").lower():
        sys.exit(f"STOP {rid}: '{must}' is not in its indication {d.get('indication')!r}")
    d["title_indication"] = ti
    n += 1
    print(f"  + {rid}: {ti}")
io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=False) + src[j:])
print(f"{n} title indication(s) set")

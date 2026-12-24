# -*- coding: utf-8 -*-
"""apply_1224za_brepocitinib_sponsor.py -- brepocitinib's FDA application is Priovant's, so the Pfizer copy of its row goes.

OMW 2026-12-24 (ET), from the upkeep thread's review of PR 862: /drug/brepocitinib said "Who makes Brepocitinib? Pfizer
Inc., Roivant Sciences Ltd." and /pdufa/PFE-brepocitinib called it "PFE's (Pfizer Inc.) application", because the
dataset held a second PDUFA row for the same NDA under ticker PFE (pdufa_pfe_2026-09-30, sourced to the Priovant/Roivant
8-K of March 3, 2026, the same source as pdufa_roiv_2026-09-30).
Read on 2026-12-24: the FDA's approval letter for NDA 220106 (Lisraya, brepocitinib tablets, dermatomyositis), signed
08/27/2026 2:22 PM, is addressed to Priovant Therapeutics, Inc., Durham, NC, and does not name Pfizer. Roivant's 10-K for
the fiscal year ended March 31, 2025 says Roivant owns 75% of Priovant and that Pfizer granted Priovant the license to
brepocitinib, with a minority ownership interest in Priovant. Pfizer is the licensor, not the applicant.

The PFE row is removed (ROIV's row stays, Roivant being the listed majority owner), /pdufa/PFE-brepocitinib goes by a
permanent redirect to /pdufa/ROIV-brepocitinib, and /corrections says so. The rebuild drops the row from the PFE hub,
the drug page's sponsor line and the run-up study, which had counted Pfizer's share price as reacting to a Priovant
approval. Idempotent. Facts only, not investment advice.

    python apply_1224za_brepocitinib_sponsor.py
"""
import io
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
VJ = os.path.join(SITE, "vercel.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
ROW = "pdufa_pfe_2026-09-30"
OLD, NEW = "/pdufa/PFE-brepocitinib", "/pdufa/ROIV-brepocitinib"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/220106Orig1s000ltr.pdf"
TENK = "https://www.sec.gov/Archives/edgar/data/0001635088/000114036125020715/ef20047582_10k.htm"
# The Pfizer decision page for the same approval goes too, by the retirement machinery of apply_1222d_retire_duplicates.py
# (apply_1126b_misfiled_decisions.py retired six pages filed under a company that is not the applicant the same way).
RETIRE = {
    "PFE-2026-08-27": ("/fda-decision/ROIV-2026-08-27",
                       "The FDA's approval letter for Lisraya (brepocitinib, NDA 220106, dermatomyositis), signed August 27, "
                       "2026, is addressed to Priovant Therapeutics, which Roivant majority-owns; Pfizer licensed "
                       "brepocitinib to Priovant and is not the applicant. /fda-decision/ROIV-2026-08-27 carries the "
                       "approval.",
                       f"FDA approval letter, NDA 220106, August 27, 2026 ({LETTER}); Roivant 10-K ({TENK})",
                       "A decision page filed under Pfizer (PFE) for the Lisraya (brepocitinib) approval of August 27, "
                       "2026, as Pfizer's application."),
}
CORRS = [{
    "page": "/drug/brepocitinib",
    "was": ("Brepocitinib's FDA application (Lisraya, NDA 220106, dermatomyositis, approved August 27, 2026) was listed "
            "twice, once under Pfizer (PFE) and once under Roivant (ROIV), and the page named Pfizer as a maker. "
            "/pdufa/PFE-brepocitinib called it Pfizer's application."),
    "now": ("The FDA's approval letter is addressed to Priovant Therapeutics, which Roivant majority-owns. Pfizer licensed "
            "brepocitinib to Priovant and holds a minority interest; it is not the applicant. The Pfizer listing is "
            "removed and /pdufa/PFE-brepocitinib now goes to /pdufa/ROIV-brepocitinib."),
    "source": f"FDA approval letter, NDA 220106, August 27, 2026 ({LETTER}); Roivant 10-K, fiscal year ended March 31, 2025 ({TENK})",
}]


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    keep = [r for r in rows if r["id"] != ROW]
    n = len(rows) - len(keep)
    if n:
        gone = next(r for r in rows if r["id"] == ROW)
        assert gone["t"] == "PFE" and "brepocitinib" in gone["name"].lower(), gone["name"]
        assert any(r["id"] == "pdufa_roiv_2026-09-30" for r in keep)
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(keep, indent=1, ensure_ascii=src.isascii()) + src[j:])
    v = json.load(io.open(VJ, encoding="utf-8"))
    nv = 0
    if not any(x.get("source") == OLD for x in v.get("redirects", [])):
        v.setdefault("redirects", []).insert(0, {"source": OLD, "destination": NEW, "permanent": True})
        io.open(VJ, "w", encoding="utf-8", newline="\n").write(json.dumps(v, indent=1))   # the file's own format
        nv = 1
    d = os.path.join(SITE, "pdufa", "PFE-brepocitinib")
    nd = 0
    if os.path.isdir(d):
        shutil.rmtree(d)
        nd = 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    # The two calendar pages carry the approval as static rows that the retirement's unlink patterns do not match
    # (data-dec="1" sits before href): /calendar's one row becomes ROIV's, and /calendar/2026/september keeps only ROIV's.
    cal = [
        (os.path.join(SITE, "calendar", "index.html"),
         '<a class="row" data-dec="1" href="/fda-decision/PFE-2026-08-27"><div class="t">PFE / ROIV &middot; 2026-08-27 ',
         '<a class="row" data-dec="1" href="/fda-decision/ROIV-2026-08-27"><div class="t">ROIV &middot; 2026-08-27 '),
        (os.path.join(SITE, "calendar", "2026", "september", "index.html"),
         '<a class="row" data-dec="1" href="/fda-decision/PFE-2026-08-27"><div class="t">PFE &middot; Q3 2026 <span '
         'style="color:#5fd07a;font-weight:700">\u2713</span> <span class="dd" style="color:#94a9c9;font-size:12px;'
         'font-weight:400">&middot; FDA action Aug 27, 2026</span></div><div class="d"><span style="color:#5fd07a;'
         'font-weight:700">Approved</span>: Brepocitinib (VALOR)</div></a>', ""),
    ]
    for p, a, b in cal:
        doc = io.open(p, encoding="utf-8").read()
        if a in doc:
            io.open(p, "w", encoding="utf-8", newline="").write(doc.replace(a, b))
            print(f"  {os.path.relpath(p, SITE)}: Pfizer row fixed")
    import apply_1222d_retire_duplicates as R
    R.RETIRE = RETIRE
    R.TODAY = DAY
    sys.argv = [sys.argv[0]]
    R.main()
    print(f"done: {n} row(s) removed, {nv} redirect(s), {nd} page dir(s) removed, {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""apply_1224ze_conditions.py -- four decision pages named a condition their FDA action did not approve.

OMW 2026-12-24 (Eastern). Sweep of decision pages where one company had two or more approvals within about 30 days,
and of biosimilar pages, after /fda-decision/AMRX-2025-12-22 (Oziltus) was found carrying the Prolia biosimilar's
condition. Each condition below was read in the FDA's own letter for that action on 2026-12-24 (ET):

  AZN-2025-12-15, DSNKY-2025-12-15  Enhertu with pertuzumab (DESTINY-Breast09), BLA 761139 S-038: "first-line treatment
      of adult patients with unresectable or metastatic HER2-positive (IHC 3+ or ISH+)" breast cancer. The pages said
      "Early HER2+ Metastatic Breast Cancer"; it is not an early-breast-cancer approval.
  JNJ-2025-09-19  Tremfya, BLA 761061 S-026: subcutaneous induction for adults with moderately to severely active
      ulcerative colitis. The page also named Crohn's disease subcutaneous induction, which was a separate, earlier
      approval (its own page, JNJ-2025-03-20).
  LLY-2025-01-15  Omvoh, BLA 761279 S-002: "moderately to severely active Crohn's disease in adults". The page said
      "Inflammatory bowel disease (IBD)", which also takes in ulcerative colitis, approved in 2023. (S-003 that day is
      a manufacturing change.)

Idempotent. Facts only, not investment advice.
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DAY = "2026-12-24"


def run(FIX):
    corr_p = os.path.join(HERE, "_corrections.json")
    corr = json.load(io.open(corr_p, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    np_ = nc = 0
    for slug, (old, new, src, why) in FIX.items():
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        out = doc
        for o in (old, old.replace("'", "&#x27;"), old.replace("'", "&#39;"), old.replace("+", "&#43;")):
            out = out.replace(o, new)
        if old in out:
            raise SystemExit(f"{slug}: old text still present")
        if out != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(out)
            np_ += 1
        assert new in out, slug
        page = f"/fda-decision/{slug}"
        was = f'Its indication read "{old}".'
        if (page, was) not in have:
            corr["entries"].append({"date": DAY, "page": page, "was": was,
                                    "now": f'It reads "{new}". {why}', "source": src})
            nc += 1
    if nc:
        io.open(corr_p, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {np_} page(s), {nc} correction(s)")


FIX = {
    "AZN-2025-12-15": ("Early HER2+ Metastatic Breast Cancer",
                       "First-line HER2-positive (IHC 3+ or ISH+) unresectable or metastatic breast cancer, with pertuzumab",
                       "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761139Orig1s038;%20s042ltr.pdf",
                       "The FDA's letter for BLA 761139 S-038 approves first-line treatment of unresectable or metastatic "
                       "HER2-positive breast cancer; it is not an early breast cancer approval."),
    "JNJ-2025-09-19": ("Ulcerative Colitis Subcutaneous Induction (ASTRO) Crohn's Disease Subcutaneous Induction",
                       "Moderately to severely active ulcerative colitis in adults: subcutaneous induction (ASTRO)",
                       "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761061Orig1s026ltr.pdf",
                       "The FDA's letter for BLA 761061 S-026 covers subcutaneous induction in ulcerative colitis only; "
                       "Crohn's disease was a separate approval."),
    "LLY-2025-01-15": ("Inflammatory bowel disease (IBD)", "Moderately to severely active Crohn's disease in adults",
                       "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761279Orig1s002ltr.pdf",
                       "The FDA's letter for BLA 761279 S-002 approves Crohn's disease; ulcerative colitis was approved "
                       "in 2023."),
}
FIX["DSNKY-2025-12-15"] = FIX["AZN-2025-12-15"]

if __name__ == "__main__":
    sys.exit(run(FIX))

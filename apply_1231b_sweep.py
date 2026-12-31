# -*- coding: utf-8 -*-
"""apply_1231b_sweep.py -- OMW Dec 30, 2026 after-close accuracy sweep (idempotent). Makes no row change.

Read with WebFetch on 2026-12-31 between about 01:15 and 02:30 UTC (Dec 30, 8:15 to 9:30 PM ET). RULE 1: dates are
calendar days as the sources print them; checks are stamped with the Eastern day (still Dec 30), as
record_date_check.py does. Facts only; not investment advice. No published fact changes, so there is no
_corrections.json entry.

1. After-close filings. EDGAR full-text search, forms 8-K and 6-K, Dec 30 to Dec 31, 2026:
     "PDUFA" (2 hits: Cogent 8-K, already applied in apply_1230c_cogt_extension.py; Biofrontera 8-K EX-99.1, already
       pdufa_bfri_2027-08-05);
     "target action date" OR "Complete Response" (the same 2 hits);
     "topline" (1 hit: Optimi Health 6-K EX-99.3, Phase 2b "topline data expected in 2028"; no row, lead);
     "approved" "Food and Drug Administration" (5 hits: BetterLife 6-K, Rafael 8-K, already checked in
       apply_1230d_sweep.py; Veea 8-K, not a drug company; Optimi 6-K; Inovio 8-K EX-1.1, an Open Market Sale
       Agreement with Jefferies dated December 30, 2026, which does not mention VOCERYQ or INO-3107);
     "FDA" (10 hits; besides the above: Sol-Gel 6-K, already read; Vivani 8-K EX-99.1, "ClearOne and Vivani Medical
       Extend Merger Agreement for Cortigent", no FDA dates; Cardiol 6-K EX-99.1, "Cardiol Therapeutics Receives Nasdaq
       Deficiency Notice Regarding Minimum Bid Price Requirement", no dates; ALR Technologies 6-K, OTC only).
   Name searches, same forms and window, for every sponsor with an open row dated Dec 31, 2026 (Compass, REGENXBIO,
   Structure, Syndax, Biohaven, Oncolytics, Alumis, CRISPR Therapeutics, Wave Life Sciences, NewAmsterdam, Incyte,
   Bristol-Myers): 0 hits. "satralizumab" OR "Enspryng" OR "molgramostim" OR "MOLBREEVI", all forms, Dec 23 to Dec 31:
   0 hits.
   Wires: BioSpace's press-release list (stored 2026-12-30 13:20 UTC) holds nothing for Dec 30 that touches an open row.

2. FDA actions dated Dec 28 to Dec 30. FDA's Novel Drug Approvals 2026 page ("Content current as of 12/21/2026",
   stored copy 2026-12-30 16:13 UTC) ends at No. 61, Lohypto (12/18/2026). FDA press announcements (stored 2026-12-30
   12:42 UTC) end December 18, 2026. openFDA drugsfda (meta.last_updated 2026-12-28): 16 applications with an action
   dated Dec 22 to Dec 31, all dated 20261222 (labeling supplements, one generic, and BLA761433 RYBREVANT FASPRO
   SUPPL 1, Efficacy); none dated Dec 28 to Dec 30 and none on an open row. FDA's advisory committee calendar (content
   current as of 12/21/2026) lists no meetings; the Federal Register's FDA meeting notices since Dec 10 are the
   compounding committee (Dec 28), WRClear (private sponsor, Dec 22) and troriluzole (on the site, Dec 15).

3. Savara MOLBREEVI (pdufa_svra_2026-11-22, past its goal): no FDA action found. No Savara 8-K from Nov 25 to Dec 31,
   2026 (EDGAR full-text, 0 hits); openFDA drugsfda returns no record for molgramostim or MOLBREEVI; FDA's novel
   approvals page does not list it. Row stays as is; check recorded on Savara's Nov 20 release.

4. Enspryng MOGAD (pdufa_rhhby_2027-01-10, the next open goal): Genentech's press releases (stored 2026-12-30 22:16
   UTC) end Dec 15, 2026 with no MOGAD action; the Sep 9 release still reads "The FDA is expected to make a decision
   on approval in MOGAD by January 10, 2027." Check recorded.

The Dec 31 readout rows were each re-read at their sources this afternoon (apply_1230d_sweep.py) and the name
searches above find nothing newer, so they are not re-recorded.

    python apply_1231b_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

RE = "Re-read 2026-12-31 (UTC; Dec 30 evening ET, after the close). "

CHECKS = [
    ("pdufa_rhhby_2027-01-10", "CONFIRMED", "https://www.gene.com/media/press-releases/15124/2026-09-09/us-fda-grants-priority-review-for-genent",
     RE + "Genentech Sep 9, 2026: \"The FDA is expected to make a decision on approval in MOGAD by January 10, 2027.\" "
          "Genentech's press releases (newest Dec 15, 2026) show no MOGAD action; no SEC filing from Dec 23 to Dec 31, "
          "2026 names satralizumab or Enspryng."),
    ("pdufa_svra_2026-11-22", "CONFIRMED", "https://www.businesswire.com/news/home/20261120300122/en/Savara-Informed-That-FDA-Will-Not-Take-Action-on-the-Molgramostim-BLA-for-Autoimmune-Pulmonary-Alveolar-Proteinosis-Autoimmune-PAP-by-the-PDUFA-Date/",
     RE + "Savara Nov 20, 2026: the FDA \"has communicated that it will not meet the Prescription Drug User Fee Act "
          "(PDUFA) target action date of November 22, 2026\"; \"The review of the BLA is ongoing and no revised action "
          "date has been provided by the agency.\" No Savara 8-K from Nov 25 to Dec 31, 2026; openFDA drugsfda "
          "(last updated 2026-12-28) has no molgramostim record; FDA's novel approvals page (current as of 12/21/2026) "
          "does not list it."),
]


def jtext(p):
    return io.open(os.path.join(HERE, p), encoding="utf-8").read()


def main():
    src = jtext(os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs"))
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, verdict, url, note in CHECKS:
        if rid not in ids:
            missing.append(rid)
            continue
        cur = dc["checks"].get(rid) or {}
        if cur.get("source") == url and cur.get("verdict") == verdict and cur.get("note") == note \
                and cur.get("sig") == current_sig(rid):
            continue
        prev = dict(cur)
        e = dc_record(dc, rid, verdict, url, note)
        if prev:
            pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
            if pr:
                e["prior"] = pr
        nd += 1
    if nd:
        dc_save(dc)
    print(f"_date_checks.json: {nd} check(s)")
    if missing:
        print("rows not in the dataset (skipped): " + ", ".join(missing))


if __name__ == "__main__":
    main()

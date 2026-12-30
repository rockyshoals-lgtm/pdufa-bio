#!/usr/bin/env python3
"""apply_1230a_devices.py -- OMW device approval audit, Dec 30, 2026 (Eastern). Idempotent. Makes no data change.

What was checked (all reads 2026-12-30, about 07:45 to 08:30 UTC = 2:45 to 3:30 AM ET):

1. openFDA freshness. https://api.fda.gov/device/pma.json?sort=decision_date:desc and .../510k.json?sort=... both
   report meta.last_updated "2026-12-14"; newest PMA decision 2026-12-11, newest 510(k) 2026-12-13. So openFDA still
   holds nothing after Dec 11 (PMA) / Dec 10 (De Novo), as on Dec 28. _fda_devices.json (fetched 2026-12-29T21:05Z)
   matches it.
2. Counts, site cache vs openFDA, decisions dated 2026: PMA originals APPR 40 vs openFDA supplement_type "" 40; panel-
   track supplements APPR 34 vs "Panel Track" 34; De Novo DENG 32 vs 510k.json decision_code:DENG 2026 total 32.
3. HDE: _fda_hde.json (fetched 2026-12-30T01:56Z, 88 rows, content_current_as_of 2026-08-27) matches the FDA HDE
   listing (https://www.fda.gov/medical-devices/hde-approvals/listing-cdrh-humanitarian-device-exemptions, "Content
   current as of 08/27/2026", newest H200002 OncoSil 08/14/2026).
4. FDA 2026 Device Approvals page (https://www.fda.gov/medical-devices/recently-approved-devices/2026-device-approvals,
   stored copy of 2026-12-21): only "Galleri - P260005", 12/15/2026, already listed from device_fda_records_manual.json.
   openFDA still lacks P260005, so that manual row stays.

The three company-announced decisions waiting for an FDA record:

a. Illumina TruSight Oncology Comprehensive, RET (Illumina release Dec 2, 2026,
   https://www.illumina.com/company/news-center/press-releases/2026/29436.html: "as a companion diagnostic (CDx) to
   identify patients with thyroid and medullary thyroid cancer (MTC)" / "with rearranged during transfection (RET)
   alterations"). The FDA record is P230011S006, Panel Track, decision 2026-08-14 (openFDA ao_statement "Approval to
   expand the intended use of the TruSight Oncology Comprehensive to include a companion diagnostic indication to
   identify RET fusions in thyroid cancer (TC) patients"). It is already on /devices/decisions (2026 page, ILMN).
   Nothing to add.
b. FoundationOne CDx, ROS1 companion (taletrectinib; announced Dec 14). The FDA record is P170019S070, "Normal 180 Day
   Track", decision 2026-12-11, ao_statement "Approval to expand the intended use of FoundationOne CDx (F1CDx) to
   include a companion diagnostic (CDx) indication" / "to identify patients with ROS1 fusions in non-small cell lung
   cancer (NSCLC)". A 180-day supplement, which /devices/decisions does not list (build_device_decisions.PATHWAYS).
   Nothing to add.
c. InspireMD original CGuard Carotid Stent System (8-K, date of report December 23, 2026,
   https://www.sec.gov/Archives/edgar/data/0001433607/000149315226058330/form8-k.htm, "On December 28, 2026, the
   Company announced that the U.S. Food and Drug Administration approved the Company's original CGuard(R) Carotid
   Stent System"). Neither the 8-K nor its Exhibit 99.1 names a pathway, number or FDA action date; openFDA has no
   InspireMD record after P240029S005 (2026-11-09); the FDA PMA record page for P240029 (stored copy) and
   P240029S006 show none. No FDA record found, so no row (device_fda_records_manual.json admits FDA-record rows only).
   Re-check when openFDA updates past Dec 14.
"""


def main():
    print("apply_1230a_devices: no data change (see docstring)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""apply_1230d_devices.py -- OMW device approval audit, Dec 30, 2026 (Eastern), round d. Idempotent. Makes no data change.

Read 2026-12-30 about 18:00-18:20 UTC (1:00-1:20 PM ET); builds on apply_1230a_devices.py.

1. openFDA has not moved past its Dec 14 load.
   https://api.fda.gov/device/pma.json?search=decision_date:[20261201+TO+20261231]&sort=decision_date:desc&limit=5
   meta.last_updated "2026-12-14", 91 December PMA records, newest decision 2026-12-11 (P240010S006 Caris MI Cancer
   Seek, Panel Track, already read in round a's counts).
   https://api.fda.gov/device/510k.json?search=decision_date:[20261201+TO+20261231]&sort=decision_date:desc&limit=5
   meta.last_updated "2026-12-14", 121 December 510(k) records, newest decision 2026-12-13.
   PMA query for decision_date 20261212-20261231 and the De Novo (decision_code:DENG) query for 20261211-20261231
   return no records (openFDA answers a search with no match as an error). So there are no FDA decisions dated Dec 12
   onward to compare with /devices/decisions; nothing to add.
2. FDA 2026 Device Approvals page,
   https://www.fda.gov/medical-devices/recently-approved-devices/2026-device-approvals : the fetch tool still returns
   the stored copy of 2026-12-21 06:50 UTC ("Content current as of 12/15/2026"), with one entry, "Galleri - P260005"
   (12/15/2026), already listed. The parent page (/recently-approved-devices) did not load. No new entry seen.
3. InspireMD original CGuard Carotid Stent System (announced Dec 28): still no FDA record found (no PMA after
   P240029S005 in openFDA's Dec 14 load); no row. Re-check when openFDA loads past Dec 14.
"""


def main():
    print("apply_1230d_devices: no data change (see docstring)")


if __name__ == "__main__":
    main()

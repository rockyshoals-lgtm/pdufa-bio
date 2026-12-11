# -*- coding: utf-8 -*-
"""apply_1211d_passed_readouts_reported.py -- three more passed-window readouts the site called "no topline" though
the sponsor had published topline results, each read by hand and red-teamed 2026-12-11. Same method and rules as
apply_1211c_passed_readouts_reported.py (whose main() this reuses).

Cerus's release came at 4:00 PM ET (the close), so it gets no release-day price-reaction entry. ImmunityBio (6:30 AM
ET) and Silence (7:30 AM ET) released before the open and these are their first results releases for the trials.

Left as is after the same check: Verastem RAMP 205 (an updated interim, Jun 17), C4 cemsidomide Phase 1 (interim
congress data), Jasper BEACON (interim update Jan 8, before the trial completed), Cellectis BALLI-01 (final Phase 1
results Jun 11, development since stopped; a separate fix if any).

    python apply_1211d_passed_readouts_reported.py [--dry-run]
"""
import sys

import apply_1211c_passed_readouts_reported as base

base.FIXES = [
    dict(id="readout_cers_2026-07-15", t="CERS", nct="NCT03037164", co="Cerus Corporation",
         drug="INTERCEPT Blood System for red blood cells", date="2026-11-02", first=True, manual=False,
         outcome="positive",
         head="Cerus Corporation Announces Positive Topline Results from Phase 3 RedeS Trial of the INTERCEPT Blood "
              "System for Red Blood Cells",
         url="https://www.businesswire.com/news/home/20261102143597/en/",
         quote="The primary efficacy endpoint was met, demonstrating non-inferiority for INTERCEPT RBCs compared to "
               "conventional RBCs",
         match="the release names the Phase 3 RedeS (NCT03037164) trial",
         trial="Cerus's Phase 3 RedeS study of INTERCEPT-treated red blood cells (NCT03037164)",
         now="Cerus reported positive topline results on November 2, 2026: the primary efficacy endpoint was met.",
         src="Cerus Corporation press release, Nov 2, 2026 (Business Wire)"),
    dict(id="readout_ibrx_2026-09-15", t="IBRX", nct="NCT02138734", co="ImmunityBio, Inc.",
         drug="ANKTIVA (N-803) plus BCG", date="2026-11-09", first=True, outcome="positive",
         head="ImmunityBio Announces ANKTIVA Plus BCG Meets Primary Endpoint in BCG-Naïve Non-Muscle Invasive Bladder "
              "Cancer Randomized QUILT-2.005 Trial",
         url="https://www.businesswire.com/news/home/20261109448906/en/",
         quote="The chemotherapy-free combination demonstrated a statistically significant improvement in efficacy "
               "compared with BCG alone",
         match="the release names QUILT-2.005 (NCT02138734); the result is the final primary-endpoint analysis of "
               "Cohort A, patients with carcinoma in situ",
         trial="ImmunityBio's randomized QUILT-2.005 study of ANKTIVA plus BCG in BCG-naive bladder cancer "
               "(NCT02138734)",
         now="ImmunityBio reported on November 9, 2026 that Cohort A (carcinoma in situ) met the primary endpoint "
             "against BCG alone.",
         src="ImmunityBio press release, Nov 9, 2026 (Business Wire)"),
    dict(id="readout_sln_2026-09-15", t="SLN", nct="NCT05499013", co="Silence Therapeutics plc",
         drug="divesiran (SLN124)", date="2026-08-10", first=True, outcome="positive",
         head="Silence Therapeutics Announces Positive Topline Results from Phase 2 SANRECO Trial of Divesiran in "
              "Polycythemia Vera, Supporting its Potential Best-in-Class Profile",
         url="https://www.businesswire.com/news/home/20260810915756/en/",
         quote="The primary endpoint was met, with a significantly higher proportion of clinical responders",
         match="SANRECO is the randomized, placebo-controlled, double-blind Phase 2 part of NCT05499013 (SLN124 in "
               "polycythemia vera, same sponsor)",
         trial="Silence's Phase 2 SANRECO study of divesiran (SLN124) in polycythemia vera (NCT05499013)",
         now="Silence reported positive topline results on August 10, 2026: the primary endpoint was met (88% "
             "responders on divesiran vs 19% on placebo).",
         src="Silence Therapeutics press release, Aug 10, 2026 (Business Wire)"),
]

if __name__ == "__main__":
    sys.exit(base.main())

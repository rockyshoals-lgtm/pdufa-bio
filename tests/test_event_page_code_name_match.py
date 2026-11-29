# -*- coding: utf-8 -*-
"""A slug or title that names a drug only by its sponsor code name must still match.

2026-11-29: /pdufa/BBIO-bbp-418 said "is under FDA review" two days past its Nov 27, 2026
goal date although BridgeBio announced the approval (Welgemda) on Nov 23 and the dataset
row was Decided. Both halves of "BBP-418" sit under toks()' 4-character floor, so
mark_event_pages_decided never matched the page to its row, the page failed
test_no_past_target_pending_pages, and that guard blocked every rebuild from Nov 28 on.
/pdufa/VTRS-mr-141 (MR-141, approved Oct 16 as RYZUMVI) had the same blind spot.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mark_event_pages_decided as M  # noqa: E402


def test_code_name_joins():
    assert "bbp418" in M.dtoks_of("bbp 418")            # slug, hyphens already spaced
    assert "bbp418" in M.dtoks_of("BBP-418 (ribitol) - (FORTIFY)")
    assert "mr141" in M.dtoks_of("MR-141 (phentolamine ophthalmic solution 0.75%)")


def test_code_names_stay_specific():
    # a different code number must not collide, and a letter-glued suffix is not split
    assert not (M.dtoks_of("mr 141") & M.dtoks_of("MR-107A-02 (fast-acting meloxicam)"))
    assert not (M.dtoks_of("mr 107a 02") & M.dtoks_of("MR-100A-01 (weekly patch)"))
    # ordinary words keep the old 4-character behaviour
    assert M.dtoks_of("Aficamten - (MAPLE-HCM)") == M.toks("Aficamten - (MAPLE-HCM)")


if __name__ == "__main__":
    test_code_name_joins()
    test_code_names_stay_specific()
    print("OK")

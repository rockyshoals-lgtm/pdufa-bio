# -*- coding: utf-8 -*-
"""CI guard (2026-12-13): a pending event page with a QUARTER target is never stamped with an unrelated archive decision.

/pdufa/AZN-orpathys-tagrisso-saffron (Orpathys + Tagrisso NDA, PDUFA "Q2 2027" per AstraZeneca) was stamped
"Approved February 20, 2026" on the second rebuild after it was created: its title ended ", Q2 2027", which the
title pattern in mark_event_pages_decided.archive_candidates did not recognise, so the captured "drug name" ran
through the whole <head> and its word "with" matched CALQUENCE "with venetoclax" in the decisions archive; and a
quarter target set no date window. The guard feeds a page of that shape to archive_candidates and fails if any
archive decision comes back.

    python tests/test_quarter_target_not_archive_stamped.py
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import mark_event_pages_decided as M  # noqa: E402

DOC = ('<html><head><title>AZN PDUFA date: Orpathys, Q2 2027 | pdufa.bio</title>'
       '<meta name="description" content="AZN PDUFA date Q2 2027: Orpathys (EGFR-mutated non-small cell lung cancer '
       'with MET overexpression or amplification, after progression on Tagrisso)."></head><body>'
       '<div class="kv"><span>FDA PDUFA target date</span><b>Q2 2027</b></div></body></html>')
ARCHIVE = {"AZN": [("2026-02-20", "ap", "CALQUENCE (acalabrutinib) with venetoclax"),
                   ("2026-06-10", "ap", "TAGRISSO (osimertinib) new indication")]}


def main():
    got = M.archive_candidates(ARCHIVE, "AZN", "orpathys tagrisso saffron", DOC)
    if got:
        print(f"FAIL: a Q2 2027 pending page matched archive decision(s) {[(g['dcd'], g['name']) for g in got]}")
        return 1
    print("OK -- a quarter-target pending page takes no archive decision from outside its quarter or by stray words.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

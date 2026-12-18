"""test_partner_pairs_not_generic.py -- two tickers' same-day rows are ONE application only on a shared drug word.

2026-12-11: BMRN "VOXZOGO (vosoritide) - full approval, children with achondroplasia" and SRPT "AMONDYS 45 and
VYONDYS 53 - Duchenne muscular dystrophy, traditional approval" share the goal date Feb 28, 2027. partner_event_pages.py
paired them on the word "approval", retitled the BMRN page "BMRN / SRPT", cited Sarepta's release on it and marked
the SRPT page as its duplicate. Real partners (IRD / VTRS phentolamine ophthalmic) still pair.

    python tests/test_partner_pairs_not_generic.py
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import event_pages as EP  # noqa: E402


def shared(a, b):
    return EP.partner_tokens({"name": a}) & EP.partner_tokens({"name": b})


def main():
    bad = []
    if shared("VOXZOGO (vosoritide) - full approval, children with achondroplasia",
              "AMONDYS 45 and VYONDYS 53 - Duchenne muscular dystrophy, traditional approval (sNDAs)"):
        bad.append("BMRN VOXZOGO and SRPT AMONDYS 45 still pair on a generic word")
    if shared("Drug A - accelerated approval conversion, adults with relapsed cancer",
              "Drug B - traditional approval, pediatric patients with advanced cancer"):
        bad.append("generic regulatory/population words still pair two applications")
    if not shared("Phentolamine ophthalmic solution 0.75%", "MR-141 (phentolamine ophthalmic solution 0.75%)"):
        bad.append("IRD / VTRS phentolamine no longer pairs")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print("OK -- same-day partner rows pair on drug words only (BMRN/SRPT apart, IRD/VTRS together)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

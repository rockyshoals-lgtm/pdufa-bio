# -*- coding: utf-8 -*-
"""Guard for watch_resubmissions.py (2026-12-24): offline, no network.

  1. a sentence that names the drug with a resubmission that HAS happened is a lead; a plan, a condition or a
     sentence with no FDA application word is not (Disc's Dec 23, 2026 release shapes);
  2. sentences are not split after "U.S." (every EDGAR exhibit says "the U.S. Food and Drug Administration");
  3. match terms drop a partner ("RP1 with nivolumab"), form and class words, and a label with no drug;
  4. the watch list keeps a letter with no open row and no later decision, and drops one whose drug has an open
     row, a later decision page naming it, or a note on its own page that the FDA later approved it;
  5. the news watch runs it.
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import watch_resubmissions as R  # noqa: E402


def main():
    bad = []
    T = ["bitopertin"]
    cases = {
        "Disc Medicine today announced that it has resubmitted its New Drug Application (NDA) to the U.S. Food and "
        "Drug Administration (FDA) for bitopertin.": 1,
        "The FDA accepted for review the resubmission of the BLA for bitopertin in EPP.": 1,
        "The FDA has assigned a new PDUFA target action date of June 1, 2027 for the bitopertin NDA.": 1,
        "Disc plans to resubmit the NDA for bitopertin to the FDA in the fourth quarter.": 0,
        "If the resubmission is accepted, the FDA is expected to set a PDUFA date for bitopertin.": 0,
        "The Company expects to resubmit the bitopertin NDA, subject to FDA feedback.": 0,
        "Bitopertin is an investigational oral GlyT1 inhibitor.": 0,
        "Disc has resubmitted materials on bitopertin to investors.": 0,
    }
    for s, want in cases.items():
        got = len(R.leads_in(s, T))
        if got != want:
            bad.append(f"leads_in: got {got}, want {want}: {s[:80]}")
    if len(R.sentences("Then the U.S. FDA acted. Next one.")) != 2:
        bad.append("sentences split after U.S.")
    for label, want in (("RP1 with nivolumab", ["rp1"]), ("MIST FDA Decision", []),
                        ("Insulin aspart biosimilar", ["aspart"]), ("Deramiocel (CAP-1002)", ["deramiocel", "cap-1002"])):
        if R.terms(label) != want:
            bad.append(f"terms({label!r}) = {R.terms(label)!r}, want {want!r}")
    saved = R.page_text
    R.page_text = lambda slug, limit=60000: ("The FDA approved BLA 761471 on December 4, 2026" if slug == "OLD-2025-01-02"
                                             else ("FAYUVI (rebisufligene, UX111)" if slug == "BBB-2026-09-01" else ""))
    try:
        rows = [{"type": "PDUFA", "st": "Upcoming", "t": "CCC", "name": "Zeta-drug (zetamab) - indication"}]
        pages = [("AAA", "2026-03-01", "CRL", "Alphamab", "AAA-2026-03-01"),        # watched
                 ("BBB", "2025-07-11", "CRL", "UX111", "BBB-2025-07-11"),           # later approval page names it
                 ("BBB", "2026-09-01", "Approved", "FAYUVI", "BBB-2026-09-01"),
                 ("CCC", "2026-01-05", "CRL", "Zetamab", "CCC-2026-01-05"),         # open row names it
                 ("OLD", "2025-01-02", "CRL", "AVT03", "OLD-2025-01-02"),           # own page: later approved
                 ("DDD", "2020-01-02", "CRL", "Ancientmab", "DDD-2020-01-02")]      # outside the window
        wl = R.watch_list(rows, pages, dt.date(2026, 12, 24), 730)
        got = [x[3] for x in wl]
        if got != ["AAA-2026-03-01"]:
            bad.append(f"watch_list = {got!r}, want ['AAA-2026-03-01']")
    finally:
        R.page_text = saved
    wf = open(os.path.join(HERE, ".github", "workflows", "news-watch.yml"), encoding="utf-8").read()
    if '"watch_resubmissions.py"' not in wf:
        bad.append("news-watch.yml does not run watch_resubmissions.py")
    if bad:
        print("FAIL: watch_resubmissions\n  " + "\n  ".join(bad))
        return 1
    print("PASS: resubmission watch -- leads only for a resubmission that happened, list excludes reviewed drugs")
    return 0


def test_watch_resubmissions():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())

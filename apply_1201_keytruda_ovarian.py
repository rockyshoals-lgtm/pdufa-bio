# -*- coding: utf-8 -*-
"""apply_1201_keytruda_ovarian.py -- the Keytruda ovarian approval had two decision pages, one dated a day nothing happened.

2026-12-01 Eastern (David: "OMW, bing and chrome are logged in, sharpen the plow"; standing hand-off for site fixes,
red team everything). The goal-date red team of the 74 large-company decisions found /fda-decision/MRK-2026-02-20
titled "KEYTRUDA + chemo +/- bevacizumab Approved Feb 20, 2026" and saying the approval "was announced on February
20, 2026". February 20 was the PDUFA goal date (Merck Q3 2025 release, October 30, 2025: "FDA Set PDUFA Date of Feb. 20,
2026"); the tracked list (odin_dataset_enrichment_v1067.py) stored the goal as the catalyst date. The run-up study had
already excluded the page on 2026-11-18 as a second page for the action /fda-decision/MRK-2026-02-11 records.

Primary sources, read 2026-12-01 (independent read, Eastern dates):
  FDA approval letter, BLA 125514/S-186, e-signed 02/10/2026; sBLA "received August 20, 2025"
    https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125514Orig1s186ltr.pdf
  FDA notice: "On February 10, 2026, the Food and Drug Administration approved pembrolizumab (Keytruda, Merck)"
  Merck release, February 11, 2026, 6:45 am EST (Rahway, N.J.), KEYTRUDA and KEYTRUDA QLEX plus paclitaxel
    with or without bevacizumab approved for certain adults with PD-L1 CPS>=1 platinum-resistant ovarian cancer.

What this does:
  1. /fda-decision/MRK-2026-02-11 (the surviving page) cites the FDA letter and Merck's release, its key facts give the
     FDA's day (Feb 10) and the announcement (Feb 11), and _fda_action_archive.json / _decision_verification.json hold
     the letter (apply_1118b_decision_sources.write_ledgers). Its goal date (Feb 20) is in _decision_goal_dates_manual.json.
  2. /fda-decision/MRK-2026-02-20 is retired through apply_1118_retire_decisions.main(): page deleted, 301 to the
     Feb 11 page, every link removed, ledgers pruned, verification entry retracted, /corrections entry.
Idempotent. Facts only, not investment advice.

    python apply_1201_keytruda_ovarian.py [--dry-run]
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TODAY = "2026-12-01"          # Eastern day of the correction (RULE 1)
KEEP = "MRK-2026-02-11"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125514Orig1s186ltr.pdf"
MERCK = ("https://www.merck.com/news/keytruda-pembrolizumab-and-keytruda-qlex-pembrolizumab-and-berahyaluronidase-alfa-"
         "pmph-plus-paclitaxel-%C2%B1-bevacizumab-approved-for-certain-adults-with-pd-l1-cps-%E2%89%A51/")
DRUG = "KEYTRUDA and KEYTRUDA QLEX plus paclitaxel ± bevacizumab"  # under the FAQ's 70-character cut

BASIS = "red team 2026-12-01: FDA letter read directly (e-signed 02/10/2026)"
FIX = {KEEP: dict(oc="Approved", fda="2026-02-10", ann="2026-02-11", rec="BLA 125514 S-186", url=LETTER,
                  label="FDA approval letter, BLA 125514 S-186, February 10, 2026",
                  quote="It is approved, effective on the date of this letter, for use as recommended in the enclosed agreed-upon labeling.",
                  drug=DRUG)}

# slug -> (redirect destination, one-line reason, source, what the page was): the shape tests/test_no_retracted_claims.py reads
RETIRE = {
    "MRK-2026-02-20": (f"/fda-decision/{KEEP}",
                       "The FDA approved Keytruda with paclitaxel, with or without bevacizumab, for platinum-resistant "
                       "ovarian cancer on February 10, 2026 (BLA 125514 S-186), and Merck announced it on February 11, "
                       "2026. February 20, 2026 was the PDUFA goal date, not the decision. The approval has its page "
                       "dated February 11.",
                       "FDA approval letter, BLA 125514 S-186, February 10, 2026 " + LETTER,
                       "A decision page for MRK dated 2026-02-20 saying Keytruda plus chemotherapy, with or without "
                       "bevacizumab, was approved and announced on February 20, 2026."),
}


def patch_keep(dry):
    import apply_1118b_decision_sources as B
    B.TODAY = TODAY
    B.FIX = FIX
    s = FIX[KEEP]
    p = os.path.join(B.SITE, "fda-decision", KEEP, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    if "<span>Primary source</span>" not in doc:
        doc = re.sub(r'(<div class="kv"><span>Company</span><b>[^<]*</b></div>)',
                     lambda m: m.group(1) + B.kv("Primary source", "x"), doc, count=1)
    new = B.patch(doc, KEEP, s)
    both = (B.link(s) + "; " + B.link({"url": MERCK, "label": "Merck release, February 11, 2026"}))
    new = re.sub(r'(<div class="kv"><span>Primary source</span><b>).*?(</b></div>)',
                 lambda m: m.group(1) + both + m.group(2), new, count=1, flags=re.S)
    if LETTER not in new:
        raise SystemExit(f"{KEEP}: source row not patched (template not recognised)")
    print(f"{KEEP}: {'re-sourced' if new != io.open(p, encoding='utf-8').read() else 'already current'}")
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
        B.write_ledgers()
        arch = B.jload("_fda_action_archive.json")
        if arch.get(KEEP, {}).get("basis") != BASIS:
            arch[KEEP]["basis"] = BASIS
            B.jsave("_fda_action_archive.json", dict(sorted(arch.items())))


def main():
    dry = "--dry-run" in sys.argv
    patch_keep(dry)
    import apply_1118_retire_decisions as R
    R.TODAY = TODAY
    R.RETIRE = dict(RETIRE)
    R.main()


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""apply_1224zk_crl_later_approvals.py -- four complete response letter pages now say the FDA later approved the product.

2026-12-24 (OMW, rejection-letter sweep): the decision pages for four Alvotech biosimilar letters ended with the
resubmission (or with the letter itself), though the FDA approved each application on resubmission. Each sentence is
read from the FDA's own approval letter (accessdata.fda.gov, signed dates as printed, Eastern):

  ALVO-2025-11-24  AVT06, BLA 761435 -> Jyelei (aflibercept-cyyn), approved 12/03/2026; resubmission June 4, 2026
                   "constituted a complete response to our November 24, 2025, action letter"
  ALVO-2025-11-03  AVT05, BLA 761462 -> Gomosdi (golimumab-akft) injection, approved 12/04/2026; "complete response to
                   our October 31, 2025, action letter"
  ALVO-2025-11-26  AVT05, BLA 761461 -> Gomosdi Vici (golimumab-akft), approved 12/04/2026; "complete response to our
                   November 26, 2025, action letter"
  RDY-2025-12-31   AVT03, BLA 761471 -> Sybdensi and Fidoncy (denosumab-bcfi), approved 12/04/2026; "complete response
                   to our December 30, 2025, action letter"

The sentence goes before the closing line on what a complete response letter means, in the page and in its
decision_pages_*.json entry so a rebuild keeps it. Facts only, not investment advice. Idempotent.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src", "fda-decision")
END = "A Complete Response Letter means the FDA will not approve the application in its present form; the sponsor can resubmit."
A = 'rel="noopener" style="color:#e3ba5e"'
L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/{}Orig1s000ltr.pdf"


def s(text, app):
    return f'{text} (<a href="{L.format(app)}" {A}>FDA approval letter</a>). '


ADD = {
    "ALVO-2025-11-24": ("decision_pages_2026_11_26_crl.json", s(
        "The FDA approved BLA 761435 on December 3, 2026 as Jyelei (aflibercept-cyyn); its approval letter says the "
        "June 4, 2026 resubmission was a complete response to the November 24, 2025 action letter", "761435")),
    "ALVO-2025-11-03": ("decision_pages_2026_12_24_closed_days.json", s(
        "The FDA approved BLA 761462 on December 4, 2026 as Gomosdi (golimumab-akft) injection; its approval letter "
        "says the June 4, 2026 resubmission was a complete response to the October 31, 2025 action letter", "761462")),
    "ALVO-2025-11-26": ("decision_pages_2026_11_26_crl.json", s(
        "The FDA approved BLA 761461 on December 4, 2026 as Gomosdi Vici (golimumab-akft); its approval letter says "
        "the June 4, 2026 resubmission was a complete response to the November 26, 2025 action letter", "761461")),
    "RDY-2025-12-31": ("decision_pages_2026_11_26c_rdy.json", s(
        "The FDA approved BLA 761471 on December 4, 2026 as Sybdensi and Fidoncy (denosumab-bcfi); its approval "
        "letter says the June 4, 2026 resubmission was a complete response to the December 30, 2025 action letter",
        "761471")),
}


def main():
    dry = "--dry-run" in sys.argv
    for slug, (spec_file, sent) in ADD.items():
        t, d = slug.split("-", 1)
        sp = os.path.join(HERE, spec_file)
        specs = json.load(io.open(sp, encoding="utf-8"))
        e = next(x for x in specs if x["ticker"] == t and x["date"] == d)
        page = os.path.join(SITE, slug, "index.html")
        h = io.open(page, encoding="utf-8").read()
        done = sent.split(" (<a")[0] in e["pdufa_note"]
        if not done:
            assert e["pdufa_note"].count(END) == 1 and h.count(END) == 1, slug
            e["pdufa_note"] = e["pdufa_note"].replace(END, sent + END)
            h = h.replace(END, sent + END)
            if not dry:
                io.open(sp, "w", encoding="utf-8").write(json.dumps(specs, indent=1, ensure_ascii=False) + "\n")
                io.open(page, "w", encoding="utf-8").write(h)
        print(f"  {slug}: {'already noted' if done else 'approval noted'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

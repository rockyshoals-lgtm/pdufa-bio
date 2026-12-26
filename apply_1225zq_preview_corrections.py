# -*- coding: utf-8 -*-
"""apply_1225zq_preview_corrections.py -- /corrections entries for four more decision pages whose link preview
(og:description) carried the VERA-2026-07-07 template's text when they were first published.

OMW 2026-12-25, upkeep red team of PR 975: besides the five pages that PR covers, git history shows the same text,
"Vera Therapeutics Inc. (VERA): Atacicept was approved on July 7, 2026", in the first published copy of these pages,
until a later rebuild rewrote it (commit times, Eastern):
  OTSKY-2025-11-25  Dec 25, 2026 3:42 PM to 4:13 PM
  GILD-2026-12-21   Dec 22, 2026 10:49 PM to Dec 23 1:20 AM
  NVS-2026-12-15    Dec 15, 2026 5:38 PM to 6:00 PM
  BMRN-2026-12-11   Dec 15, 2026 1:18 PM to 2:31 PM
The visible pages were correct. Idempotent. Facts only.
"""
import io, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "_corrections.json")
PAGES = {
    "OTSKY-2025-11-25": ("VOYXACT", "December 25, 2026",
                         "https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-new-treatment-primary-immunoglobulin-nephropathy"),
    "GILD-2026-12-21": ("ZENDDMYA", "December 22 and 23, 2026",
                        "https://www.fda.gov/drugs/cancer-approvals/fda-grants-accelerated-approval-anitocabtagene-autoleucel-relapsed-or-refractory-multiple-myeloma"),
    "NVS-2026-12-15": ("Khondaya", "December 15, 2026",
                       "https://www.fda.gov/news-events/press-announcements/fda-approves-first-treatment-severe-sjogrens-disease-chronic-autoimmune-condition"),
    "BMRN-2026-12-11": ("POMBILITI and OPFOLDA", "December 15, 2026",
                        "https://www.prnewswire.com/news-releases/biomarins-pombiliti-cipaglucosidase-alfa-atga--opfolda-miglustat-receive-us-food-and-drug-administration-approval-to-expand-treatment-to-adolescents-12-years-of-age-and-older-with-late-onset-pompe-disease-302964904.html"),
}
raw = io.open(P, encoding="utf-8").read()
c = json.loads(raw)
added = 0
for slug, (drug, when, src) in PAGES.items():
    page = f"/fda-decision/{slug}"
    if any(e.get("page") == page and "Atacicept was approved on July 7" in e.get("was", "") for e in c["entries"]):
        continue
    c["entries"].append({
        "date": "2026-12-25", "page": page,
        "was": ("When the page was first published (" + when + "), its link-preview description (og:description, shown "
                "when the page is shared) was copied from another decision page and read \"Vera Therapeutics Inc. "
                "(VERA): Atacicept was approved on July 7, 2026\", until the next rebuild rewrote it."),
        "now": (f"The link preview describes this page's own decision ({drug}). The visible page was correct throughout; "
                "the page builder no longer copies that description."),
        "source": src})
    added += 1
if added:
    io.open(P, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))
print(f"preview corrections: {added} added")

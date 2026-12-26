# -*- coding: utf-8 -*-
"""apply_1226j_prax_dec15.py -- Praxis ulixacaltamide: the January 29, 2027 action date restated in Praxis's own
release of December 15, 2026 (GlobeNewswire, BOSTON, 18:00 ET).

The row cited only the August 6, 2026 8-K (EX-99.1). Praxis's newer release says: "Ulixacaltamide HCl NDA continues
to progress as expected with a January 29, 2027 action date." The date is unchanged; the page now cites the newer
statement, and the August 8-K stays as the source of the application type and indication quotes
(evidence_source_url) and as the prior source.

Not posted: a claim (from a third-party site via an outside audit) that Praxis said on December 21, 2026 that it had
finished postmarketing requirement talks with the FDA. No Praxis release or SEC filing saying so was found; the
December 15 release does not mention postmarketing requirements.

Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "pdufa_prax_2027-01-29"
URL = ("https://www.globenewswire.com/news-release/2026/12/15/3422233/0/en/"
       "praxis-precision-medicines-provides-regulatory-and-clinical-update.html")
QUOTE = "Ulixacaltamide HCl NDA continues to progress as expected with a January 29, 2027 action date."


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next(x for x in rows if x["id"] == RID)
    d = r["_d"]
    if d.get("source_url") == URL:
        print("already re-sourced")
        return 0
    assert r["d"] == "2027-01-29" and r.get("dp") == "day"
    d["prior_source"] = d.get("source")
    d["prior_source_url"] = d.get("source_url")
    d["prior_source_quote"] = d.get("source_quote")
    d["evidence_source_url"] = d.get("source_url")   # app_type_quote and indication_quote come from the Aug 6 8-K
    d["source"] = "Praxis release, December 15, 2026 (GlobeNewswire)"
    d["source_url"] = URL
    d["source_quote"] = QUOTE
    d["verified_at"] = eastern_today().isoformat()
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"  ~ {RID}: source -> Praxis Dec 15, 2026 release; date unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())

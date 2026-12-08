# -*- coding: utf-8 -*-
"""apply_1208_cogt_rems_update.py -- Cogent bezuclastinib (NonAdvSM, SUMMIT): Cogent's Dec 7, 2026 update on the FDA review.

Cogent Biosciences, "Cogent Biosciences Announces FDA Update on Ongoing Review of Bezuclastinib NDA for NonAdvanced
Systemic Mastocytosis Patients", GlobeNewswire, Dec. 07, 2026, 16:30 ET (read 2026-12-08): late in the review cycle the
FDA notified Cogent it will require a REMS with ETASU as part of a potential approval in NonAdvSM; Cogent expects the
December 30, 2026 PDUFA target action date to be extended. The release gives no new date, so the row keeps
2026-12-30 (the last date stated) and the event pages carry Cogent's own two sentences via inject_sponsor_caveat.py.
Not a Complete Response Letter and not a rejection. Idempotent. Facts only, not investment advice.
"""
import io, json, os

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, "pdufa_site_src", "api", "v1", "dataset.mjs")
ID = "pdufa_cogt_2026-12-30"
SET = {
    "sponsor_caveat": ("Late in the review cycle, the FDA notified the company that it will require a Risk Evaluation and "
                       "Mitigation Strategy (REMS) with Elements to Assure Safe Use (ETASU) as part of a potential "
                       "bezuclastinib approval in NonAdvSM patients. Based on this update, Cogent expects that its "
                       "Prescription Drug User Fee Act (PDUFA) target action date of December 30, 2026 will be extended."),
    "sponsor_caveat_source": "Cogent release, December 7, 2026",
    "sponsor_caveat_url": ("https://www.globenewswire.com/news-release/2026/12/07/3416860/0/en/cogent-biosciences-announces-"
                           "fda-update-on-ongoing-review-of-bezuclastinib-nda-for-nonadvanced-systemic-mastocytosis-patients.html"),
    "sponsor_caveat_date": "2026-12-07",
    "sponsor_caveat_checked": "2026-12-08",
    # short calendar-row tag (inject_sponsor_caveat.tag_calendar); the row date stays 2026-12-30
    "sponsor_caveat_cal": "Cogent expects this PDUFA date to be extended (release 2026-12-07)",
}

s = io.open(P, encoding="utf-8").read()
i, j = s.index("["), s.rindex("]") + 1
rows = json.loads(s[i:j])
n = 0
for r in rows:
    if r.get("id") == ID:
        d = r.setdefault("_d", {})
        for k, v in SET.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
if n:
    io.open(P, "w", encoding="utf-8").write(s[:i] + json.dumps(rows, indent=1, ensure_ascii=False) + s[j:])
print("cogt rems update:", f"{n} field(s) written" if n else "already there")

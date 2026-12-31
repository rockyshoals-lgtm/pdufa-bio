# -*- coding: utf-8 -*-
"""apply_1231c_snippets.py -- search snippets for the two goal dates that moved this month (Dec 31, 2026).
People search "bezuclastinib PDUFA date" and "relacorilant PDUFA date" now, after both were extended. The meta
descriptions now say the date moved, from where, and by which document (no fact changes, so no /corrections entry):
  * pdufa_cogt_2026-12-30 (/pdufa/COGT-bezuclastinib-summit): March 30, 2027, extended from December 30, 2026, per
    Cogent's 8-K of December 30, 2026 (https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm).
  * pdufa_cort_2026-12-17 (/pdufa/CORT-relacorilant): March 17, 2027, extended from December 17, 2026, per Corcept's
    release of December 11, 2026 (https://ir.corcept.com/news-releases/news-release-details/corcept-receives-extension-fda-review-period-its-new-drug):
    "extended ... by 90 days, to March 17, 2027"; "original December 17th PDUFA date".
Description only (enrich_event_pages.py applies it, <= 158 characters); the CORT entry carries no trial sentence, so
its page gets no TRIAL block. Idempotent. Facts only, not investment advice.
"""
import io, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
NEW = {
    "pdufa_cogt_2026-12-30": "Cogent's bezuclastinib NDA for NonAdvSM (SUMMIT) has an FDA goal date of March 30, 2027, "
                             "extended from December 30, 2026, per Cogent's December 30, 2026 8-K.",
    "pdufa_cort_2026-12-17": "Corcept's relacorilant NDA for hypercortisolism has an FDA goal date of March 17, 2027, "
                             "extended from December 17, 2026, per Corcept's Dec 11, 2026 release.",
}


def main():
    p = os.path.join(HERE, "_event_trial_facts.json")
    f = json.load(io.open(p, encoding="utf-8"))
    n = 0
    for k, d in NEW.items():
        assert len(d) <= 158, (k, len(d))
        e = f.setdefault(k, {})
        if e.get("description") != d:
            e["description"] = d; n += 1
        if k == "pdufa_cort_2026-12-17" and e.get("checked") != "2026-12-31":
            e["checked"] = "2026-12-31"; n += 1
    io.open(p, "w", encoding="utf-8").write(json.dumps(f, indent=1, ensure_ascii=False))
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()

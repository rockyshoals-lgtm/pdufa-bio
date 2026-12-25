# -*- coding: utf-8 -*-
"""apply_1225zf_interim_release.py -- record interim data released before two readout windows closed (idempotent).

Upkeep red team (2026-12-25): a passed-window label beside a trial whose company released interim data before the
window closed should say so, with the date and the release linked (readout_interim.py). Both rows read at source today:

- JSPR readout_jspr_2026-10-15 (NCT06162728, BEACON, briquilimab in chronic spontaneous urticaria, primary completion
  Jul 8, 2026): Jasper's GlobeNewswire release of Jan 8, 2026 reports updated BEACON data.
- RYTM readout_rytm_2026-10-15 (NCT06772597, Phase 2 open-label setmelanotide in Prader-Willi syndrome, 52 weeks,
  primary completion Nov 3, 2026): Rhythm's Jun 13, 2026 release (filed as exhibit 99.1 to its 8-K) presents interim
  six-month data and says "The 52-week trial remains ongoing". The release names no NCT; ClinicalTrials.gov lists
  NCT06772597 as Rhythm's only Phase 2 open-label setmelanotide trial in Prader-Willi syndrome, 52 weeks of dosing.

Then re-runs apply_1225zd_screener_marks so /screener's DATA carries the same words (patched in place).
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CHECKED = "2026-12-25"
ROWS = {
    "readout_jspr_2026-10-15": {
        "date": "2026-01-08",
        "url": "https://www.globenewswire.com/news-release/2026/01/08/3215192/0/en/Jasper-Therapeutics-Reports-Positive-"
               "Updated-Data-from-Briquilimab-Studies-in-Chronic-Spontaneous-Urticaria.html",
        "headline": "Jasper Therapeutics Reports Positive Updated Data from Briquilimab Studies in Chronic Spontaneous "
                    "Urticaria",
        "checked": CHECKED,
    },
    "readout_rytm_2026-10-15": {
        "date": "2026-06-13",
        "url": "https://www.sec.gov/Archives/edgar/data/0001649904/000162828026043170/ex991rytmprpwsatendo2026.htm",
        "headline": "Rhythm Pharmaceuticals Presents Positive Interim Six-month Data from Phase 2 Trial of Setmelanotide "
                    "in Patients with Prader-Willi Syndrome (PWS) at ENDO 2026",
        "quote": "The 52-week trial remains ongoing, and 17 patients remain on active therapy as of June 12, 2026.",
        "source": "Rhythm release, Boston, Jun 13, 2026 (exhibit 99.1 to its Form 8-K)",
        "checked": CHECKED,
    },
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    for r in rows:
        want = ROWS.get(r.get("id"))
        if want and (r.get("_d") or {}).get("interim_release") != want:
            r.setdefault("_d", {})["interim_release"] = dict(want)
            n += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"{n} interim release(s) recorded")
    import apply_1225zd_screener_marks
    apply_1225zd_screener_marks.main()


if __name__ == "__main__":
    main()

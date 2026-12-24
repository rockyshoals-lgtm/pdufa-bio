# -*- coding: utf-8 -*-
"""CI guard: no price chart drawn from held closes (_price_hold.json, hold_price_figures.py) is on the site.

For each held ticker and date (`before`):
  * every /fda-decision/{T}-{date} page whose T-120 window starts before `before` has no price chart (no PH block, no
    "Run-up high $") and carries the hold note;
  * its "120-day run-up" and "Decision-day move" figures are NOT held: they come from the run-up study
    (sync_decision_runup_chip.py), whose AZN closes match the Polygon series, as do the /ticker/{T} run-up box and the
    API runup_summary.
PLANT=1 puts a chart marker back on the first held page and must FAIL.

    python tests/test_price_figures_held.py      (fix: python hold_price_figures.py)
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import hold_price_figures as H  # noqa: E402


def main():
    holds = H.holds()
    if not holds:
        print("no closes held; nothing to check")
        return 0
    bad, n = [], 0
    for t, spec in holds.items():
        before = spec["before"]
        first = True
        for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", f"{t}-20*", "index.html"))):
            h = io.open(p, encoding="utf-8").read()
            slug = os.path.basename(os.path.dirname(p))
            if "data-price-held" not in h:
                m = re.search(r"T-120 \((\d{1,2}/\d{1,2}/\d{2})\)", h)
                if m and H.mdy(m.group(1)).isoformat() < before:
                    bad.append(f"/fda-decision/{slug}: chart window starts {m.group(1)}, before {before}, not held")
                continue
            n += 1
            if os.environ.get("PLANT") == "1" and first:
                h = h.replace("data-price-held", "data-price-held <!--PH:B-->", 1)
                first = False
            if "<!--PH:B-->" in h or "Run-up high $" in h:
                bad.append(f"/fda-decision/{slug}: price chart still on a held page")
            # the run-up figures come from the run-up study, not the chart's closes: they stay
            if re.search(r"120-day run-up \(T-120→T-1\)</span><b>Held</b>|Decision-day move</span><b[^>]*>Held</b>", h):
                bad.append(f"/fda-decision/{slug}: a run-up figure from the study is held (only the chart should be)")
    if bad:
        print("FAIL: figures built from held closes are on the site:\n  " + "\n  ".join(bad))
        print("  fix: python hold_price_figures.py")
        return 1
    print(f"OK -- {n} held decision page(s) carry no chart; their run-up figures stay")
    return 0


if __name__ == "__main__":
    sys.exit(main())

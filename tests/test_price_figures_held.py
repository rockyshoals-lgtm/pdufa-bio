# -*- coding: utf-8 -*-
"""CI guard: no chart or move figure built from held closes (_price_hold.json, hold_price_figures.py) is on the site.

For each held ticker and date (`before`):
  * every /fda-decision/{T}-{date} page whose T-120 window starts before `before` has no price chart (no PH block, no
    "Run-up high $"), its "120-day run-up" reads "Held", and the hold note is there;
  * a page whose decision-day move is measured against a close before `before` shows the move as "Held", and its FAQ
    answer (visible and JSON-LD) gives no percentage;
  * /ticker/{T} has no "run-up, measured" box and no "How has {T} stock moved into its FDA decisions?" answer;
  * the API dataset has no runup_summary for a row of {T} whose eve is within 175 days after `before`.
PLANT=1 puts a chart marker back on the first held page and must FAIL.

    python tests/test_price_figures_held.py      (fix: python hold_price_figures.py)
"""
import datetime as dt
import glob
import io
import json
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
            if "120-day run-up (T-120→T-1)</span>" in h and not re.search(r"120-day run-up \(T-120→T-1\)</span><b>Held</b>", h):
                bad.append(f"/fda-decision/{slug}: 120-day run-up not held")
            mv = re.search(r"Move measured on</span><b>(\d{4}-\d{2}-\d{2}) close[^<]*?against the (\d{4}-\d{2}-\d{2}) close", h)
            if mv and mv.group(2) < before:
                if not re.search(r"Decision-day move</span><b[^>]*>Held</b>", h):
                    bad.append(f"/fda-decision/{slug}: day move uses a held close and is shown")
                for a in re.findall(r"How did " + re.escape(t) + r" stock react to the FDA decision\?(?:</h3><p[^>]*>|\",\"acceptedAnswer\":\{\"@type\":\"Answer\",\"text\":\")([^<\"]*)", h):
                    if re.search(r"[+−-]\d+(?:\.\d+)?%", a):
                        bad.append(f"/fda-decision/{slug}: FAQ still gives the day move")
        tp = os.path.join(SITE, "ticker", t, "index.html")
        if os.path.isfile(tp):
            h = io.open(tp, encoding="utf-8").read()
            if f"{t} run-up, measured" in h or f"How has {t} stock moved into its FDA decisions?" in h:
                bad.append(f"/ticker/{t}: run-up box or its FAQ answer still shown")
        src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
        rows = json.loads(src[src.index("["):src.rindex("]") + 1])
        lim = (dt.date.fromisoformat(before) + dt.timedelta(days=175)).isoformat()
        for r in rows:
            rs = (r.get("_d") or {}).get("runup_summary")
            if str(r.get("t") or "").upper() == t and isinstance(rs, dict) and str(rs.get("eve_date", "")) < lim:
                bad.append(f"API {r.get('id')}: runup_summary (eve {rs.get('eve_date')}) rests on held closes")
    if bad:
        print("FAIL: figures built from held closes are on the site:\n  " + "\n  ".join(bad))
        print("  fix: python hold_price_figures.py")
        return 1
    print(f"OK -- {n} held decision page(s) carry no chart or held figure; ticker boxes and API summaries held")
    return 0


if __name__ == "__main__":
    sys.exit(main())

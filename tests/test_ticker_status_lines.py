# -*- coding: utf-8 -*-
"""CI guard: each sourced status line in ticker_status.json is well formed and shows on its hub (OMW 2026-12-24).

    python tests/test_ticker_status_lines.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")


def main():
    d = json.load(io.open(os.path.join(HERE, "ticker_status.json"), encoding="utf-8"))
    fails, n = [], 0
    for tk, v in d.items():
        if tk.startswith("_"):
            continue
        hub = os.path.join(SITE, "ticker", tk, "index.html")
        doc = io.open(hub, encoding="utf-8").read() if os.path.exists(hub) else ""
        if not doc:
            fails.append(f"{tk}: no /ticker/{tk} hub for its status lines")
        for it in v.get("items", []):
            n += 1
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(it.get("date") or "")):
                fails.append(f"{tk}: status line without an ISO date")
            if not str(it.get("url") or "").startswith("https://"):
                fails.append(f"{tk}: status line of {it.get('date')} has no https source")
            if doc and f'data-status="{it.get("date")}"' not in doc:
                fails.append(f"/ticker/{tk}: status line of {it.get('date')} is not on the hub")
    if fails:
        print("FAIL -- " + "; ".join(fails))
        return 1
    print(f"OK -- {n} sourced status line(s) on their hubs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

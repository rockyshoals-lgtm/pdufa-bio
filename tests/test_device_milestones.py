"""Guard (2026-12-25): device_milestones.json rows are well formed (company, device, pathway, the company's words, its
document date and an https link, a window_end), none repeats, and every row whose window is open is on /devices."""
import datetime as dt
import json
import os
import re
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    import fix_readouts_devices_stale as fx
    from site_dates import eastern_today
    ms = json.load(open(os.path.join(ROOT, "device_milestones.json"), encoding="utf-8"))["milestones"]
    page = open(fx.DEVICES, encoding="utf-8").read()
    today, bad, seen = eastern_today(), [], set()
    for m in ms:
        i = m.get("id")
        for k in ("t", "company", "device", "pathway", "indication", "when", "quote", "source", "url"):
            if not str(m.get(k) or "").strip():
                bad.append(f"{i}: no {k}")
        if not re.match(r"https://", str(m.get("url") or "")):
            bad.append(f"{i}: url is not https")
        for k in ("window_end", "source_date"):
            try:
                dt.date.fromisoformat(str(m.get(k)))
            except ValueError:
                bad.append(f"{i}: {k} is not a date")
        if i in seen:
            bad.append(f"{i}: listed twice")
        seen.add(i)
        if str(m.get("window_end")) >= today.isoformat() and f'data-ms="{i}"' not in page:
            bad.append(f"{i}: window open but not on /devices")
    if bad:
        print("FAIL --", *bad, sep="\n  "); sys.exit(1)
    print(f"OK -- {len(ms)} company-stated device decision windows, each sourced; open ones are on /devices.")


if __name__ == "__main__":
    main()

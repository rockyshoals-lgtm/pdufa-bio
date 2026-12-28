#!/usr/bin/env python3
"""apply_1228d_devices.py -- OMW device approval audit, Dec 28, 2026 (Eastern). Idempotent.

One change:

1. device_applicant_aliases.json: "Spectralmd, Inc." -> MDAI (Spectral AI, Inc.).
   The FDA's De Novo record DEN250028 (openFDA 510k.json, cached in _fda_devices.json) lists applicant
   "Spectralmd, Inc.", trade name "DeepView AI(R) System", decision DENG on 2026-05-21, and the row had no ticker.
   Source: Spectral AI's own release, https://investors.spectral-ai.com/news-releases/news-release-details/spectral-ai-receives-fda-de-novo-clearance-deepviewr-system-burn
   "DALLAS, May 26, 2026 (GLOBE NEWSWIRE) --" / "Spectral AI, Inc. (Nasdaq: MDAI)" / "today announced that the U.S.
   Food and Drug Administration (FDA) granted De Novo Classification for its DeepView(R) System."
   The alias rule (the file's _about) accepts "the company's own release naming the approval".
   fetch_fda_devices.py applies aliases when it fetches, so the cached DEN250028 row is given the same ticker here
   (ticker MDAI, ticker_match "alias"); the next daily fetch writes the same value.

Nothing else in this round's device audit needed a data change: openFDA's newest decisions are still Dec 2 (PMA
original), Dec 11 (panel-track supplement) and Dec 10 (De Novo), and the decisions announced Dec 12-27 that could
be read on an FDA record page were 180-day supplements, which /devices/decisions does not list.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ALIASES = os.path.join(HERE, "device_applicant_aliases.json")
CACHE = os.path.join(HERE, "_fda_devices.json")

KEY = "Spectralmd, Inc."
ENTRY = {
    "ticker": "MDAI",
    "source": "https://investors.spectral-ai.com/news-releases/news-release-details/spectral-ai-receives-fda-de-novo-clearance-deepviewr-system-burn",
    "note": "Spectral AI, Inc. (Nasdaq: MDAI) release of May 26, 2026 announces that the FDA granted De Novo "
            "Classification for its DeepView System, the De Novo DEN250028 the FDA lists under applicant Spectralmd, "
            "Inc. (decision 2026-05-21). Read 2026-12-28.",
}


def write(path, d, raw):
    io.open(path, "w", encoding="utf-8").write(
        json.dumps(d, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))


def main():
    raw = io.open(ALIASES, encoding="utf-8").read()
    d = json.loads(raw)
    if d["aliases"].get(KEY) != ENTRY:
        d["aliases"][KEY] = ENTRY
        write(ALIASES, d, raw)
        print("aliases: Spectralmd, Inc. -> MDAI")
    raw = io.open(CACHE, encoding="utf-8").read()
    c = json.loads(raw)
    n = 0
    for r in c.get("rows") or []:
        if r.get("id") == "DEN250028" and r.get("applicant") == KEY and r.get("ticker") != "MDAI":
            r["ticker"], r["ticker_match"] = "MDAI", "alias"
            n += 1
    if n:
        write(CACHE, c, raw)
        print("cache: DEN250028 ticker MDAI")
    print("apply_1228d_devices: done")


if __name__ == "__main__":
    main()

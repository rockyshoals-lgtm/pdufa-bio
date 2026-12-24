# -*- coding: utf-8 -*-
"""CI guard: /api/v1/dataset 301s to /api/v1/pdufa.

2026-12-24 (upkeep red team): /api/v1/dataset never worked as an address. api/v1/dataset.mjs is the data file the
real endpoints import, and Vercel tried to run it as a function (server error). The file keeps its name, because many
scripts read that path; the address redirects permanently to the public PDUFA endpoint.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VJ = os.path.join(HERE, "pdufa_site_src", "vercel.json")


def main():
    v = json.load(open(VJ, encoding="utf-8"))
    have = [r for r in v.get("redirects", []) if r.get("source") == "/api/v1/dataset"]
    ok = (len(have) == 1 and have[0].get("destination") == "/api/v1/pdufa" and have[0].get("permanent") is True
          and os.path.isfile(os.path.join(HERE, "pdufa_site_src", "api", "v1", "pdufa.mjs")))
    if not ok:
        print(f"FAIL: /api/v1/dataset must 301 to /api/v1/pdufa (found {have})")
        return 1
    print("OK -- /api/v1/dataset 301s to /api/v1/pdufa")
    return 0


if __name__ == "__main__":
    sys.exit(main())

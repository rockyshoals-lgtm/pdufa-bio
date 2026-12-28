# -*- coding: utf-8 -*-
"""Device names carry no C1 control characters (2026-12-27 red team: openFDA sends cp1252 bytes read as Latin-1, so
"SEISMIQ\\x99" rendered with an invisible control character where the trademark sign belongs).

Checks fetch_fda_devices.c1_fix on fixed cases, then every built /devices/decisions page for U+0080..U+009F.
PLANT=1 runs the page check on a planted string and must fail. Facts only, not investment advice."""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from fetch_fda_devices import c1_fix  # noqa: E402

C1 = re.compile("[\u0080-\u009f]")


def main():
    f = []
    cases = {"SEISMIQ\x99 IVL Coronary System": "SEISMIQ\u2122 IVL Coronary System",
             "\x93Genius\x99 Digital\x94": "\u201cGenius\u2122 Digital\u201d",
             "Plain Name ": "Plain Name", "A\x81B": "AB", "": ""}
    for raw, want in cases.items():
        if c1_fix(raw) != want:
            f.append(f"c1_fix({raw!r}) = {c1_fix(raw)!r}, want {want!r}")
    pages = glob.glob(os.path.join(HERE, "pdufa_site_src", "devices", "decisions", "**", "index.html"), recursive=True)
    docs = [(p, io.open(p, encoding="utf-8").read()) for p in pages]
    if os.environ.get("PLANT") == "1":
        docs.append(("planted", "<td>SEISMIQ\x99</td>"))
    for p, doc in docs:
        m = C1.search(doc)
        if m:
            f.append(f"{os.path.relpath(p, HERE) if p != 'planted' else p}: control character U+{ord(m.group()):04X} "
                     f"near {doc[max(0, m.start() - 30):m.start()]!r}")
    if f:
        print(f"FAIL: {len(f)} problem(s):")
        for x in f[:20]:
            print("   " + x)
        return 1
    print(f"OK -- c1_fix cases pass; {len(docs)} device decision pages carry no C1 control characters.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

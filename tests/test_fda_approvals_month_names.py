# -*- coding: utf-8 -*-
"""CI guard: no /fda-approvals/{year}/{month} sentence prints a blank product name.

WHY (OMW audit 2026-12-28): openFDA gives some approval records no brand and no generic name. The month page printed
"Dec 18: the FDA approved , Seasons Biotechnology (Taizhou) Co Ltd, NDA218328 ORIG-1 ..." (and the same blank for
Merck's BLA761495 on Oct 15, 2025). build_fda_approvals_months.sentence() now names such a record by its application
and says openFDA gives no product name. This test runs that function on every cached record, plus planted records with
no name, a generic name only, and a brand and generic, and fails on any blank name (", ," / "approved ," / "for ,")
or an empty parenthesis.

    python tests/test_fda_approvals_month_names.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_fda_approvals_months as b  # noqa: E402

BAD = re.compile(r"(approved|for)\s+,|,\s*,|\(\s*\)")


def text(li):
    return re.sub(r"<[^>]+>", "", li)


def main():
    fails = []
    base = {"date": "2026-12-18", "sponsor": "Example Co", "app": "NDA000001", "sub": "ORIG-1",
            "class": "Type 2 - New Active Ingredient", "letter": "", "kind": "new application"}
    planted = [
        dict(base, brand="", generic=""),
        dict(base, brand="", generic="", kind="efficacy supplement"),
        dict(base, brand="", generic="examplumab"),
        dict(base, brand="Examplo", generic="examplumab"),
    ]
    for x in planted:
        t = text(b.sentence(x))
        if BAD.search(t):
            fails.append("planted record printed a blank name: " + t)
    t = text(b.sentence(planted[0]))
    if "NDA000001 ORIG-1" not in t or "no product name" not in t:
        fails.append("a record with no name must be named by its application and say so: " + t)
    if "Examplo (examplumab)" not in text(b.sentence(planted[3])):
        fails.append("brand and generic no longer both printed")

    cache = json.load(io.open(os.path.join(HERE, "_fda_approvals_months.json"), encoding="utf-8"))
    n = 0
    for k, v in cache.items():
        for x in (v.get("items") or []) if isinstance(v, dict) else []:
            n += 1
            t = text(b.sentence(x))
            if BAD.search(t):
                fails.append(f"{k} {x.get('app')} {x.get('sub')}: {t[:160]}")
    # 2026-12-28 (red team of PR 1006): a record whose FDA letter is a tentative approval (TAltr.pdf) is never in a
    # month's approvals list or counts; it is shown only in the "Tentative approvals" note.
    for k, v in cache.items():
        for x in (v.get("items") or []) if isinstance(v, dict) else []:
            if b.is_tentative(x):
                fails.append(f"{k} {x.get('app')} {x.get('sub')}: tentative-approval letter counted as an approval")
    ta = dict(base, brand="", generic="", app="NDA218328",
              letter="https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/218328Orig1s000TAltr.pdf")
    probe = {"items": [dict(base, brand="Examplo", generic="examplumab"), ta]}
    if not b.split_tentative(probe) or len(probe["items"]) != 1 or len(probe.get("tentative") or []) != 1:
        fails.append("split_tentative did not move a planted TA-letter record out of the items")
    note = text(b.tentative_note(probe["tentative"]))
    if "tentative approval" not in note or "Sehippy (vortioxetine)" not in note or "approved ," in note:
        fails.append("tentative note wording or name wrong: " + note[:200])
    if fails:
        print(f"FAIL: {len(fails)} blank product name(s) on /fda-approvals month pages:")
        for f in fails[:20]:
            print("   " + f)
        return 1
    print(f"OK -- {n} cached approval sentences and 4 planted records print no blank product name.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

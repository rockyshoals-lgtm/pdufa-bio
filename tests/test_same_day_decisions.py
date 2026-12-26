# -*- coding: utf-8 -*-
"""Second decisions on a company's decision day (_same_day_decisions.json) must be visible, and must stay out of the
dataset.

2026-12-25 (OMW, pattern B2 agreed with the upkeep red team). The archive keeps one page per ticker-day, so a second
decision that day (DECNUPAZ on AbbVie's May 27, 2026 LINZESS page) lives in that page's "Also decided this day" block
(inject_same_day_decisions.py). This fails if an entry names a page that does not exist, if the page lacks the block,
or the block lacks the entry's anchor, brand or FDA letter, or if a dataset row carries the same application number,
which would let a page-to-row resolver take the entry's facts for the page's own decision.
"""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")


def _entries():
    return json.load(io.open(os.path.join(HERE, "_same_day_decisions.json"), encoding="utf-8")).get("entries", [])


def _rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def test_same_day_entries_are_shown():
    es = _entries()
    assert es, "no same-day entry found -- guard cannot see"
    bad = []
    for e in es:
        p = os.path.join(SITE, "fda-decision", e["page"], "index.html")
        if not os.path.exists(p):
            bad.append(f"{e['id']}: page {e['page']} missing")
            continue
        doc = io.open(p, encoding="utf-8").read()
        m = re.search(r"<!--SAMEDAY:BEGIN-->(.*?)<!--SAMEDAY:END-->", doc, re.S)
        if not m:
            bad.append(f"{e['id']}: no Also decided this day block on {e['page']}")
            continue
        for need, what in ((f'id="{e.get("anchor")}"', "anchor"), (str(e.get("brand") or ""), "brand"),
                           (str(e.get("letter") or ""), "FDA letter")):
            if not need.strip('id=""') or need not in m.group(1):
                bad.append(f"{e['id']}: block on {e['page']} lacks its {what}")
    assert not bad, "same-day decisions not shown:\n  " + "\n  ".join(bad)


def test_same_day_entries_stay_out_of_the_dataset():
    apps = {re.sub(r"\D", "", str(e.get("app_number") or "")): e["id"] for e in _entries() if e.get("app_number")}
    bad = []
    for r in _rows():
        d = r.get("_d") or {}
        for f in ("app_number", "fda_action_record", "fda_action_source_url"):
            v = str(d.get(f) or "")
            for num, eid in apps.items():
                if num and re.search(r"(?<!\d)" + num + r"(?!\d)", v):
                    bad.append(f"{r['id']} carries {num} ({f}), the application of same-day entry {eid}")
    assert not bad, "\n  ".join(bad)


if __name__ == "__main__":
    test_same_day_entries_are_shown()
    test_same_day_entries_stay_out_of_the_dataset()
    print("PASS: same-day decisions are shown and stay out of the dataset")

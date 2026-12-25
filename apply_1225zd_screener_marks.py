# -*- coding: utf-8 -*-
"""apply_1225zd_screener_marks.py -- patch /screener's DATA in place so each readout whose window has closed carries its mark, as
sync_screener_data.py now writes it on the rebuild. Only the "oc" key of matching readout entries changes; a locally
run sync would also redraw rows that depend on CI-only files. Idempotent."""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sync_screener_data as ssd  # noqa: E402

PAGE = os.path.join(HERE, "pdufa_site_src", "screener", "index.html")
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
PAT = re.compile(r"(const DATA=)(\[.*?\])(;\s*\nconst q=)", re.S)


def marks():
    """entry without its mark (canonical JSON) -> mark, for every readout whose window has closed"""
    src = io.open(DATASET, encoding="utf-8").read()
    out = {}
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        if r.get("type") != "Readout":
            continue
        e = ssd.screener_row(r)
        if "oc" in e:
            oc = e.pop("oc")
            out[json.dumps(e, sort_keys=True)] = oc
    return out


def patch(data, mk):
    n = 0
    for e in data:
        if e.get("type") != "Readout":
            continue
        k = json.dumps({x: y for x, y in e.items() if x != "oc"}, sort_keys=True)
        if k in mk and e.get("oc") != mk[k]:
            e["oc"] = mk[k]
            n += 1
        elif k not in mk and "oc" in e:   # a readout carries no outcome of its own; only a closed window gets a mark
            del e["oc"]
            n += 1
    return n


JSPR_ID = "readout_jspr_2026-10-15"
JSPR_NOTE = ("Jasper released updated BEACON data (Phase 1b/2a, chronic spontaneous urticaria) on Jan 8, 2026, before "
             "the trial's primary completion on Jul 8, 2026; no release after completion was found.")
JSPR_URL = ("https://www.globenewswire.com/news-release/2026/01/08/3215192/0/en/Jasper-Therapeutics-Reports-Positive-"
            "Updated-Data-from-Briquilimab-Studies-in-Chronic-Spontaneous-Urticaria.html")


def jspr_note():
    """Upkeep red team (2026-12-25): the no-topline result on Jasper's BEACON row needs the Jan 8, 2026 interim release
    beside it, read at source."""
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    for r in rows:
        res = (r.get("_d") or {}).get("resolution")
        if r.get("id") == JSPR_ID and res and res.get("note") != JSPR_NOTE:
            res["note"], res["earlier_release_url"] = JSPR_NOTE, JSPR_URL
            io.open(DATASET, "w", encoding="utf-8", newline="").write(
                src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
            return 1
    return 0


def main():
    print(f"{jspr_note()} dataset note(s) added")
    doc = io.open(PAGE, encoding="utf-8").read()
    m = PAT.search(doc)
    raw = m.group(2)
    data = json.loads(raw)
    n = patch(data, marks())
    if n:
        new = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        doc = doc[:m.start(2)] + new + doc[m.end(2):]
        io.open(PAGE, "w", encoding="utf-8", newline="").write(doc)
    print(f"{n} /screener readout entries marked")


if __name__ == "__main__":
    main()

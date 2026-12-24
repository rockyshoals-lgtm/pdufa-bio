# -*- coding: utf-8 -*-
"""apply_1224t_ima_hold.py -- FDA full clinical hold on olevaprubart: ImageneBio's two readout rows leave, /ticker/IMA says why.

Halted-program sweep (every company with an open readout or goal date, filings and releases since 2026-11-01). Read at
the SEC on 2026-12-24 (ET): ImageneBio 8-K, filed December 9, 2026, Item 8.01. On December 7, 2026 the FDA orally
notified the company that it "had placed a full clinical hold on the Company's clinical development program for
olevaprubart"; the company believes it is primarily related to general safety considerations for the OX40/OX40L product
class; "the Company has paused enrollment and dosing in its Phase 2b ADAPTIVE clinical trial" and its recently started
Phase 2 trial in alopecia areata; it expects the FDA's formal letter within 30 days and will "carefully manage its
operating expenditures and evaluate its development plans". It gives no data timing.

The two rows (ADAPTIVE topline in the fourth quarter of 2027, and alopecia areata results in 2028, both from the
November 9, 2026 Q3 release) assumed trials that are now paused, so they leave the upcoming readouts with a /corrections
entry, as apply_1224d_caba_guidance.py did for Cabaletta (review of #855: a "held" mark reached no page, and the hub,
FAQ, /drug/olevaprubart and /readouts kept reading as on track). /ticker/IMA keeps a sourced status line with the old
timing, and /drug/olevaprubart goes to /ticker/IMA through _drug_pages_retired.json. Idempotent. Facts only, not
investment advice.

    python apply_1224t_ima_hold.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
RETIRED = os.path.join(HERE, "_drug_pages_retired.json")
STATUS = os.path.join(HERE, "ticker_status.json")
DAY = eastern_today().isoformat()
URL = "https://www.sec.gov/Archives/edgar/data/1835579/000119312526492219/d164756d8k.htm"
ROWS = ("readout_ima_2027-12-31", "readout_ima_2028-12-31")
LINE = {"date": "2026-12-09",
        "text": ("ImageneBio said the FDA orally notified it on December 7, 2026 that it had placed a full clinical hold on "
                 "its clinical development program for olevaprubart, which the company believes is primarily related to "
                 "general safety considerations for the OX40/OX40L product class. It paused enrollment and dosing in the "
                 "Phase 2b ADAPTIVE trial in atopic dermatitis and its Phase 2 trial in alopecia areata, expects the FDA's "
                 "formal letter within 30 days, and will evaluate its development plans. It gave no new data timing; its "
                 "November 9, 2026 release had expected ADAPTIVE topline data in the fourth quarter of 2027."),
        "label": "8-K", "url": URL}
CORRS = [{
    "page": "/ticker/IMA",
    "was": ("ImageneBio's olevaprubart readouts (Phase 2b ADAPTIVE topline in the fourth quarter of 2027, and the alopecia "
            "areata Phase 2 in 2028) were shown as on track after the company said on December 9, 2026 that the FDA had "
            "placed a full clinical hold on olevaprubart and that it had paused enrollment and dosing in both trials."),
    "now": ("Removed from the upcoming readouts. ImageneBio's 8-K filed December 9, 2026 reports the full clinical hold, "
            "which the FDA gave orally on December 7, the paused trials, and that it will evaluate its development plans; "
            "/ticker/IMA states it."),
    "source": URL,
}]


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    for rid in ROWS:
        r = next((r for r in rows if r["id"] == rid), None)
        if r:
            assert r["t"] == "IMA" and r["st"] == "Guided" and "olevaprubart" in r["name"], r
            rows = [x for x in rows if x["id"] != rid]
            n += 1
            print(f"  {rid}: removed (FDA full clinical hold on olevaprubart; trials paused)")
    rj = json.load(io.open(RETIRED, encoding="utf-8"))
    nr = 0
    if rj["pages"].get("olevaprubart") != "/ticker/IMA":
        rj["pages"]["olevaprubart"] = "/ticker/IMA"
        nr = 1
    st = json.load(io.open(STATUS, encoding="utf-8"))
    items = [x for x in st.setdefault("IMA", {"items": []})["items"] if x.get("url") != URL or x.get("text") == LINE["text"]]
    ns = 0
    if not any(x.get("text") == LINE["text"] for x in items):
        items.append(LINE)
        ns = 1
    items.sort(key=lambda x: x["date"], reverse=True)
    st["IMA"]["items"] = items
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nr:
        io.open(RETIRED, "w", encoding="utf-8").write(json.dumps(rj, indent=1, ensure_ascii=False) + "\n")
    if ns:
        io.open(STATUS, "w", encoding="utf-8").write(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row(s), {nr} retired drug page(s), {ns} status line(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

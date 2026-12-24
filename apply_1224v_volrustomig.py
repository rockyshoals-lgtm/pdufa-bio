# -*- coding: utf-8 -*-
"""apply_1224v_volrustomig.py -- AstraZeneca closed the volrustomig programme; its two readout rows leave (OMW 2026-12-24).

Read at astrazeneca.com on 2026-12-24 (ET): "Update on volrustomig clinical development programme", 22 December 2026:
"AstraZeneca is discontinuing the clinical development programme for volrustomig", citing among other data "a recent
prespecified futility analysis of the eVOLVE-HNSCC Phase III trial"; the programme's Phase III trials named are
eVOLVE-HNSCC, eVOLVE-Cervical and eVOLVE-Meso, plus trials in several solid tumours.

  * readout_azn_2027-12-31-volrustomi (eVOLVE-Cervical, "Data anticipated: H2 2027") and
    readout_azn_2027-12-31-volrustomi-2 (volrustomig + chemotherapy, Phase 2b eVOLVE-01, H2 2027) are removed, as
    apply_1224d_caba_guidance.py did for Cabaletta, each with a /corrections entry.
  * readout_azn_2027-12-31-rilvegosto (Phase 2b GEMINI-Hepatobiliary platform, rilvegostomig and volrustomig
    combinations, H2 2027) is removed too (review of #858): the platform tests volrustomig combinations, and the
    release does not restate timing for any rilvegostomig cohort, so the row's H2 2027 no longer rests on a current
    statement. /ticker/AZN states the discontinuation in a sourced status line.
  * /drug/volrustomig is listed in _drug_pages_retired.json -> /ticker/AZN; if a remaining row still builds the page,
    build_drug_pages.py drops the redirect on its own.
Idempotent. Facts only, not investment advice.

    python apply_1224v_volrustomig.py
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
URL = "https://www.astrazeneca.com/media-centre/press-releases/2026/update-volrustomig-development-programme.html"
ROWS = ("readout_azn_2027-12-31-volrustomi", "readout_azn_2027-12-31-volrustomi-2", "readout_azn_2027-12-31-rilvegosto")
LINE = {"date": "2026-12-22",
        "text": ("AstraZeneca said it is discontinuing the clinical development programme for volrustomig, its PD-1 and "
                 "CTLA-4 bispecific antibody, citing among other data a prespecified futility analysis of the Phase III "
                 "eVOLVE-HNSCC trial; the programme's Phase III trials included eVOLVE-HNSCC, eVOLVE-Cervical and "
                 "eVOLVE-Meso. The release does not mention rilvegostomig."),
        "label": "Release", "url": URL}
CORRS = [{
    "page": "/ticker/AZN",
    "was": ("The AstraZeneca Phase 2b GEMINI-Hepatobiliary platform row (rilvegostomig and volrustomig combinations) still "
            "showed data anticipated in the second half of 2027 after AstraZeneca said on December 22, 2026 that it is "
            "discontinuing the volrustomig programme."),
    "now": ("Removed from the upcoming readouts. The December 22, 2026 release discontinues volrustomig, one of the two drugs "
            "the platform's combinations test, and gives no timing for its rilvegostomig cohorts."),
    "source": URL,
}, {
    "page": "/ticker/AZN",
    "was": ("Two AstraZeneca volrustomig readout rows (Phase III eVOLVE-Cervical, and volrustomig plus chemotherapy in the "
            "Phase 2b eVOLVE-01) still showed data anticipated in the second half of 2027 after AstraZeneca said on "
            "December 22, 2026 that it is discontinuing the volrustomig programme."),
    "now": ("Removed from the upcoming readouts. AstraZeneca's release of December 22, 2026 says it is discontinuing the "
            "clinical development programme for volrustomig."),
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
            assert r["t"] == "AZN" and r["st"] == "Guided" and "volrustomig" in r["name"], r
            rows = [x for x in rows if x["id"] != rid]
            n += 1
            print(f"  {rid}: removed (AstraZeneca discontinued volrustomig, Dec 22)")
    rj = json.load(io.open(RETIRED, encoding="utf-8"))
    nr = 0
    if rj["pages"].get("volrustomig") != "/ticker/AZN":
        rj["pages"]["volrustomig"] = "/ticker/AZN"
        nr = 1
    st = json.load(io.open(STATUS, encoding="utf-8"))
    items = st.setdefault("AZN", {"items": []})["items"]
    ns = 0
    if not any(x.get("date") == LINE["date"] and x.get("url") == URL for x in items):
        items.append(LINE)
        items.sort(key=lambda x: x["date"], reverse=True)
        ns = 1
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

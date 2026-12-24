# -*- coding: utf-8 -*-
"""apply_1224k_azn_ultomiris_day.py -- AstraZeneca's Ultomiris IgA nephropathy page moves to the day the news came out.

OMW 2026-12-24 (Eastern). /fda-decision/AZN-2026-10-21 sat on the FDA's day (Drugs@FDA: BLA 761108 S-046 approved
October 21, 2026) and said AstraZeneca announced it the same day. AstraZeneca's release is dated 22 October 2026 and its
6-K was accepted on EDGAR at 7:10 AM ET that day (read at the SEC on 2026-12-24 ET); the release gives no FDA action
day. A decision page's address is the first US trading day on or after the public news, so the page moves to
AZN-2026-10-22 and its decision-day move is measured on October 22 against the October 21 close.

    python build_decision_page.py --events decision_pages_2026_12_24_azn_ultomiris.json   (first)
    python apply_1224k_azn_ultomiris_day.py [--dry-run]
    sh finalize_decision_page.sh

Reuses apply_1224b_closed_day_pages.py (ledgers, chart events, links, retirement with a /corrections entry). The PDUFA
row's dcd, which keys the page, moves to 2026-10-22. The run-up study row keyed AZN 2026-10-21 measured the move on
October 21; it is re-measured on the October 22 session from the closes the page charts. Idempotent.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224b_closed_day_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
SRC = "https://www.sec.gov/Archives/edgar/data/901832/000165495426009093/a9580z.htm"
B.MOVES = [dict(
    old="AZN-2026-10-21", new="AZN-2026-10-22",
    ann="2026-10-22, before the US open (AstraZeneca release dated 22 October 2026; 6-K filed 7:10 AM ET)",
    src=SRC,
    why="The FDA approved Ultomiris for IgA nephropathy on October 21, 2026 (Drugs@FDA, BLA 761108 S-046). AstraZeneca "
        "announced it in a release dated October 22, 2026, filed as a 6-K at 7:10 AM ET that day. The decision now has "
        "its page on October 22, the first day AstraZeneca's shares traded on the news, and its decision-day move is "
        "measured that day.",
    was="A decision page for the Ultomiris IgA nephropathy approval dated October 21, 2026, the FDA's day, which said "
        "AstraZeneca announced it the same day and measured the share move on October 21.")]


def patch_pages(dry):
    m = B.MOVES[0]
    p = os.path.join(SITE, "fda-decision", m["new"], "index.html")
    doc = io.open(p, encoding="utf-8").read()
    new = doc.replace('<div class="kv"><span>Announced</span><b>2026-10-22</b></div>',
                      f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>')
    if new != doc and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{m['new']}: key facts {'patched' if new != doc else 'already current'}")


def dataset_row(dry):
    p = os.path.join(SITE, "api", "v1", "dataset.mjs")
    src = io.open(p, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next(x for x in rows if x["id"] == "pdufa_azn_2026-12-31")
    if r.get("dcd") == "2026-10-22" and r["_d"].get("announcement") == "AstraZeneca release (6-K)":
        print("pdufa_azn_2026-12-31: already current")
        return
    r["dcd"] = "2026-10-22"
    r["url"] = "/fda-decision/AZN-2026-10-22"
    r["_d"]["announcement_url"] = SRC
    r["_d"]["announcement"] = "AstraZeneca release (6-K)"
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print("pdufa_azn_2026-12-31: dcd -> 2026-10-22")


def study_rows(dry):
    """Re-measure the study row on the October 22 session from the same closes the decision page charts
    (_chart_pxcache.json; recomputing October 21 this way reproduces the old row exactly). vol_ratio needs volume, which
    no local cache holds, so it is left blank rather than carried over from the wrong session."""
    import csv
    p = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
    c = json.load(io.open(os.path.join(HERE, "_chart_pxcache.json"), encoding="utf-8"))["AZN"]
    dates = sorted(c)
    closes = [c[d] for d in dates]
    eve_i = max(i for i, x in enumerate(dates) if x < "2026-10-22")
    eve = closes[eve_i]
    vals = {"pdufa_date": "2026-10-22", "eve_price": eve, "eve_date": dates[eve_i], "cache_key": "AZN_20261022",
            "vol_ratio": ""}
    for n in (30, 21, 14, 7, 5, 3):
        vals[f"runup_{n}d"] = (eve / closes[eve_i - n] - 1) * 100
    for n in (1, 2, 5):
        vals[f"post_{n}d"] = (closes[eve_i + n] / eve - 1) * 100
    for a in (90, 60, 45, 25):
        for b in (7, 3, 1):
            vals[f"T-{a}_T-{b}"] = closes[eve_i - b] / closes[eve_i - a] - 1
    base = closes[eve_i - 120]
    for lbl, b in (("T-120_T-1", 0), ("T-120_T-7", 7), ("T-120_T-3", 3)):
        vals[lbl] = "%.6f" % (closes[eve_i - b] / base - 1)
    vals["T-120_peak"] = "%.6f" % (max(closes[eve_i - 120:eve_i + 1]) / base - 1)
    lines = io.open(p, encoding="utf-8", newline="").read().splitlines(keepends=True)
    hdr = next(csv.reader([lines[0]]))
    n = 0
    for k, ln in enumerate(lines[1:], 1):
        f = next(csv.reader([ln]))
        if f[:1] == ["AZN"] and f[hdr.index("pdufa_date")] == "2026-10-21":
            row = dict(zip(hdr, f))
            row.update({key: str(v) for key, v in vals.items()})
            import io as _io
            buf = _io.StringIO()
            csv.writer(buf, lineterminator=ln[len(ln.rstrip("\r\n")):] or "\n").writerow([row[h] for h in hdr])
            lines[k] = buf.getvalue()
            n += 1
    if n and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write("".join(lines))
    print(f"run-up study: {n} row(s) re-measured on 2026-10-22")


B.patch_pages = patch_pages
B.study_rows = study_rows

if __name__ == "__main__":
    dataset_row("--dry-run" in sys.argv)
    B.main()

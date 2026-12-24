# -*- coding: utf-8 -*-
"""apply_1224zb_rybelsus_day.py -- Novo Nordisk's Rybelsus cardiovascular approval moves to the day the news traded.

OMW 2026-12-24 (Eastern). /fda-decision/NVO-2025-10-15 gave October 15, 2025 as the FDA's decision date, two days
before the FDA acted. Each fact below was read at its source on 2026-12-24 (ET):

  FDA approval letter, NDA 213051 S-024 (with S-028, S-029): signed October 17, 2025, 4:32 PM.
  Novo Nordisk release (PR Newswire): stamped Oct 17, 2025, 17:15 ET, a Friday, after the 4:00 PM close.

A decision page's address is the first US trading day on or after the public news, so the page moves to NVO-2025-10-20.
It states October 17 as both the FDA's day and the announcement day, and October 20 only as the first trading day. Its
decision-day move is measured on the October 20 close against the October 17 close, from the closes the page charts
(_chart_pxcache.json, already in the repo; no new price calls).

    python build_decision_page.py --events decision_pages_2026_12_24_nvo_rybelsus.json   (first)
    python apply_1224zb_rybelsus_day.py [--dry-run]
    sh finalize_decision_page.sh

Reuses apply_1224b_closed_day_pages.py (ledgers, chart events, links, retirement with a 301 and a /corrections entry)
and apply_1224k_azn_ultomiris_day.py's re-measurement. Idempotent. Facts only, not investment advice.
RULE 1: times as printed, Eastern (EDT); the session is the first NYSE session after them.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224b_closed_day_pages as B  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
OLD, NEW, DAY, EVE = "NVO-2025-10-15", "NVO-2025-10-20", "2025-10-20", "2025-10-17"
FDA, ANN_DAY = "2025-10-17", "2025-10-17"
ARCH = {"basis": "OMW 2026-12-24: FDA approval letter read directly (signed 10/17/2025 4:32 PM)", "class": "EFFICACY",
        "name": "Rybelsus (semaglutide) tablets", "record": "NDA 213051 S-024", "terms": ["Rybelsus", "semaglutide"]}
STUDY_FIX = {}     # other study columns the move corrects (column: value)
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/213051Orig1s024,s028,s029ltr.pdf"
SRC = ("https://www.prnewswire.com/news-releases/fda-approves-novo-nordisks-oral-semaglutide-for-cardiovascular-cv-risk-"
       "reduction-in-adults-with-type-2-diabetes-who-are-at-high-risk-including-those-who-have-not-had-a-prior-cv-event-"
       "302588005.html")
B.MOVES = [dict(
    old=OLD, new=NEW,
    ann="2025-10-17, 5:15 PM ET, a Friday, after the US close",
    src=SRC,
    why="The FDA approved Rybelsus for cardiovascular risk reduction in type 2 diabetes on October 17, 2025 (its letter "
        "for NDA 213051 S-024 is signed at 4:32 PM). Novo Nordisk announced it at 5:15 PM ET that day, after the US close. "
        "The decision now has its page on October 20, the first day Novo Nordisk's shares traded on the news, it gives "
        "October 17 as both the FDA's day and the announcement day, and its decision-day move is measured on October 20.",
    was="A decision page for the Rybelsus cardiovascular approval dated October 15, 2025, two days before the FDA acted, "
        "which gave October 15 as the FDA's decision date and measured the share move on October 15.")]


def archive(dry):
    p = os.path.join(HERE, "_fda_action_archive.json")
    a = json.load(io.open(p, encoding="utf-8"))
    want = dict(ARCH, checked="2026-12-24", date=FDA, letter=LETTER, oc="Approved", source_url=LETTER)
    if a.get(NEW) == want:
        print(f"{NEW}: archive already current")
        return
    a[NEW] = want
    a.pop(OLD, None)
    if not dry:
        io.open(p, "w", encoding="utf-8").write(json.dumps(dict(sorted(a.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{NEW}: archive entry written (FDA day {FDA})")


def patch_pages(dry):
    p = os.path.join(SITE, "fda-decision", NEW, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    m = B.MOVES[0]
    new = doc
    for a in (f'<div class="kv"><span>Announced</span><b>{DAY}</b></div>',
              f'<div class="kv"><span>Announced</span><b>{ANN_DAY}</b></div>'):
        new = new.replace(a, f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                             f'<div class="kv"><span>First US trading day</span><b>{DAY}</b></div>')
    if "<span>Announced</span>" not in new:
        k = f'<div class="kv"><span>FDA decision date</span><b>{FDA}</b></div>'
        assert k in new, "FDA decision date key fact not found"
        new = new.replace(k, k + f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                                 f'<div class="kv"><span>First US trading day</span><b>{DAY}</b></div>', 1)
    if new != doc and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{NEW}: key facts {'patched' if new != doc else 'already current'}")


def study_rows(dry):
    """Re-measure the study row on the October 20 session from the closes the page charts. vol_ratio needs volume,
    which no local cache holds, so it is left blank rather than carried over from the wrong session."""
    import csv
    p = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
    c = json.load(io.open(os.path.join(HERE, "_chart_pxcache.json"), encoding="utf-8"))[OLD.split("-")[0]]
    dates = sorted(c)
    closes = [c[d] for d in dates]
    eve_i = max(i for i, x in enumerate(dates) if x < DAY)
    assert dates[eve_i] == EVE and dates[eve_i + 1] == DAY, (dates[eve_i], dates[eve_i + 1])
    eve = closes[eve_i]
    vals = {"pdufa_date": DAY, "eve_price": eve, "eve_date": dates[eve_i], "cache_key": OLD.split("-")[0] + "_" + DAY.replace("-", ""), "vol_ratio": ""}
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
        if f[:1] == [OLD.split("-")[0]] and f[hdr.index("pdufa_date")] == OLD.split("-", 1)[1]:
            row = dict(zip(hdr, f))
            row.update({key: str(v) for key, v in vals.items()})
            row.update(STUDY_FIX)
            import io as _io
            buf = _io.StringIO()
            csv.writer(buf, lineterminator=ln[len(ln.rstrip("\r\n")):] or "\n").writerow([row[h] for h in hdr])
            lines[k] = buf.getvalue()
            n += 1
    if n and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write("".join(lines))
    print(f"run-up study: {n} row(s) re-measured on {DAY} (post_1d {vals['post_1d']:+.2f}%)")


B.patch_pages = patch_pages
B.study_rows = study_rows

if __name__ == "__main__":
    archive("--dry-run" in sys.argv)
    B.main()

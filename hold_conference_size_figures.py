# -*- coding: utf-8 -*-
"""hold_conference_size_figures.py -- hold every figure of the conference run-up study that rests on company size.

2026-12-24 (upkeep red team, relayed by the coordinator): the study's point-in-time sizes (cap_tier_pit / mcap_pit in
conf_study/conference_runup_PUBLISHED.csv, from rebuild_conference_study.py) multiply a close by the latest SEC share
count on or before the anchor day, from conf_study/sec_shares_outstanding.json. That cache merged three XBRL tags with
no tag kept, so a quarter-end CommonStockSharesIssued count could win over the outstanding count (Merck 3,577,103,522
issued against ~2.5 billion outstanding: $311.9B in place of ~$216.7B on 2025-10-24); it also carries XBRL scale errors
(55.3 billion shares for a nano-cap) and ADS counts beside ordinary-share counts. The company-release rows' tiers
(_conference_runup_mcap.json, from FMP) are held with them, because the page sets the two side by side.

Held while _conference_size_hold.json says held (run in CI after hold_size_figures.py, i.e. after every builder):
  * /research/conference-runup: the "By market-cap tier" table and its notes, the nano/micro/small tail sentence,
    the point-in-time tier mix table, the FAQ answer on which tier runs up most (JSON-LD), "market-cap tier" in the
    dataset description, and the tier columns of both CSV downloads;
  * a dated card at the top of the page's Corrections section;
  * every /conference/{CODE} page: the study's "Small caps ... nano caps ..." sentence and the "By company size" block;
  * /research: "by market-cap tier" in the study card.
What is NOT held: every figure that does not use size (overall, by year, by conference, the run-up path).

Also (not part of the hold): the study page said sizes were "as of the day of each presentation", while the code uses
the last close before each row's anchor day; the sentence now says what the code does.

    python hold_conference_size_figures.py [--dry-run]
"""
import argparse
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
FLAG = os.path.join(HERE, "_conference_size_hold.json")
STUDY = os.path.join("research", "conference-runup", "index.html")
CSVS = [os.path.join(SITE, "research", "conference-runup", n)
        for n in ("conference-runup-study.csv", "conference-runup-company-releases.csv")]
NOTE = ('<p class="note" data-conf-size-held style="color:#9db3d4;font-size:13px">The by-size figures are held while '
        'company sizes are re-measured: the share counts behind them mixed shares issued with shares outstanding '
        '(<a href="/corrections" style="color:#f0c86a">correction</a>). The figures above that do not use size are '
        'not affected.</p>')
CORR = ('<div class="card" data-conf-size-held style="border-color:#ff8f6b"><b>2026-12-24: the by-size figures are held.</b>'
        '<div class="sub" style="margin-top:6px">The share counts behind the point-in-time sizes mixed shares '
        'outstanding with shares issued (Merck&rsquo;s quarter-end issued count of 3,577,103,522 against about 2.5 '
        'billion outstanding put it at $311.9B in place of about $216.7B on October 24, 2025), and carried a few '
        'filing scale errors and ADS-versus-ordinary-share counts. The tier table, the tier mix and the tier figures in '
        'the entries below are held until sizes are re-measured from shares outstanding and checked. The figures that '
        'do not use size are not affected.</div></div>')
TIME_OLD = "We now compute market cap <b>as of the day of each presentation</b>"
TIME_NEW = "We now compute market cap <b>as of the last trading day before each row&rsquo;s anchor day</b>"

sys.path.insert(0, HERE)
from hold_size_figures import balanced_end, drop_elements, drop_ld_questions  # noqa: E402


def is_held():
    try:
        return bool(json.load(io.open(FLAG, encoding="utf-8")).get("held"))
    except (OSError, ValueError):
        return False


def study_page(h):
    n = 0
    # the tier table: from its heading to the end of its card, replaced by one note
    m = re.search(r"<h2>By market-cap tier</h2>\s*", h)
    if m:
        c = h.find('<div class="card">', m.end())
        if c == m.end():
            end = balanced_end(h, c)
            if end > 0:
                h = h[:m.start()] + NOTE + h[end:]
                n += 1
    h, k = re.subn(r"<p>Among nano, micro and small-cap presenters \(n=[\d,]+, point-in-time tiers\),[^<]*</p>", "", h)
    n += k
    h, k = re.subn(r'<!--TW:B--><div class="pd-tw"><table><caption>Point-in-time market-cap mix:.*?</table></div><!--TW:E-->',
                   "", h, flags=re.S)
    n += k
    h, k = drop_ld_questions(h, lambda name, ans: name.startswith("Which market-cap tier runs up most"))
    n += k
    h, k = re.subn(r"segmented by year, market-cap tier and conference", "segmented by year and conference", h)
    n += k
    h, k = re.subn(r" \(CC BY 4\.0; ticker, meeting, year, point-in-time tier, and each window(?:'|&#x27;|’)s return\)",
                   " (CC BY 4.0; ticker, meeting, year and each window's return)", h)
    n += k
    anchor = '<h2 id="corrections">Corrections</h2>'
    if anchor in h and 'data-conf-size-held style="border-color' not in h:
        h = h.replace(anchor, anchor + "\n" + CORR, 1)
        n += 1
    if TIME_OLD in h:
        h = h.replace(TIME_OLD, TIME_NEW)
        n += 1
    return h, n


def conference_page(h):
    n = 0
    h, k = re.subn(r" Small caps: [+−-][\d.]+% before \(n=[\d,]+\); nano caps: [+−-][\d.]+% \(n=[\d,]+\)\.", "", h)
    n += k
    h, k = drop_elements(h, r'<div style="margin-top:14px"><div style="font-size:13px;color:#f0c86a;font-weight:700;'
                            r'margin-bottom:4px">By company size')
    n += k
    return h, n


def research_index(h):
    return re.subn(r"median move D-30&rarr;D-1 by market-cap tier, with n and quartiles",
                   "median move D-30&rarr;D-1 by year and by conference, with n and quartiles", h)


def csv_file(src):
    """Drop the tier column (cap_tier_pit) from a CSV download, and the comment line's mention of it. Line endings
    and quoting of the other cells are kept as they are."""
    import csv
    lines = src.splitlines(keepends=True)
    idx, out = None, []
    for raw in lines:
        ln = raw.rstrip("\r\n")
        eol = raw[len(ln):]
        if ln.startswith("#"):
            ln = re.sub(r" ?Tier column is point-in-time market cap\.", "", ln)
            out.append(re.sub(r"; tier is point-in-time market cap\.", ".", ln) + eol)
            continue
        if not ln:
            out.append(raw)
            continue
        cells = next(csv.reader([ln]))
        if idx is None:
            if "cap_tier_pit" not in cells:
                return src
            idx = cells.index("cap_tier_pit")
        if len(cells) <= idx:
            out.append(raw)
            continue
        # cut the cell out of the raw line, so every other cell keeps its exact text
        starts = []
        inq = False
        for ci, ch in enumerate(ln):
            if ch == '"':
                inq = not inq
            elif ch == "," and not inq:
                starts.append(ci)
        a = starts[idx - 1] if idx > 0 else -1
        b = starts[idx] if idx < len(starts) else len(ln)
        out.append((ln[:a + 1] + ln[b + 1:] if idx < len(starts) else ln[:a]) + eol)
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not is_held():
        print("hold_conference_size_figures: _conference_size_hold.json does not hold the figures; nothing to do")
        return 0
    counts = {}
    targets = [(os.path.join(SITE, STUDY), study_page), (os.path.join(SITE, "research", "index.html"), research_index)]
    targets += [(p, conference_page) for p in sorted(glob.glob(os.path.join(SITE, "conference", "*", "index.html")))]
    for p, fn in targets:
        if not os.path.isfile(p):
            continue
        h = io.open(p, encoding="utf-8", errors="replace").read()
        h2, _ = fn(h)
        if h2 != h:
            key = os.path.relpath(p, SITE).split(os.sep)[0]
            counts[key] = counts.get(key, 0) + 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(h2)
    for p in CSVS:
        if os.path.isfile(p):
            s = io.open(p, encoding="utf-8", newline="").read()
            s2 = csv_file(s)
            if s2 != s:
                counts[os.path.basename(p)] = 1
                if not a.dry_run:
                    io.open(p, "w", encoding="utf-8", newline="").write(s2)
    verb = "would change" if a.dry_run else "changed"
    print("hold_conference_size_figures: " + ("; ".join(f"{verb} {k}: {v}" for k, v in sorted(counts.items()))
                                             or "nothing held is on the site (already held)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

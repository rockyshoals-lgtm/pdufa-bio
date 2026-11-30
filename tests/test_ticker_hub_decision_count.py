"""A /ticker hub's decision count must equal the /fda-decision rows it renders.

2026-11-30: after the 2026-11-26 retirement of 76 held decision pages, 29 hubs still said "1 past FDA decision"
(four said 2) over an "FDA decision history (N)" heading with no row under it, and their descriptions promised
"Source document and measured run-up on every one". /ticker/IONI (I-ON Digital Corp.) claimed the Dawnzera approval
that belongs to Ionis (IONS). fix_ticker_hub_counts.py now corrects any such hub on every rebuild; this fails the
rebuild if one is left, and checks itself on planted pages first so a layout change cannot make it pass vacuously.
"""
import glob
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from fix_ticker_hub_counts import counts, wrong, fix_counts, HEAD, STUDY, ZERO_D, ZERO_S, ABOVE  # noqa: E402

SITE = os.path.join(ROOT, "pdufa_site_src")


def self_check():
    row = '<a class="row" href="/fda-decision/X-2025-01-02"><span class="t">Jan 2, 2025</span></a>'
    ok = ('<div class="sub">no upcoming catalyst on file · 1 past FDA decision</div>'
          f'<h2>FDA decision history (1)</h2>{row}<h2>Readouts</h2>')
    stale = ('<meta name="description" content="X (X) FDA catalyst hub. 1 past FDA decision. Source document and '
             'measured run-up on every one."><div class="sub">no upcoming catalyst on file · 1 past FDA decision</div>'
             '<h2>FDA decision history (1)</h2><div style="margin:16px 0"><a class="chip" href="/calendar">x</a></div>'
             '<a class="cta" href="/calendar">x</a>')
    later = ('<div class="sub">x · 1 past FDA decision</div><h2>FDA decision history (1)</h2><h2>Other</h2>'
             f'{row}')    # a row in a later section is not a history row
    assert counts(ok) == (1, 1, 1) and not wrong(ok), counts(ok)
    assert wrong(stale) and wrong(later), (counts(stale), counts(later))
    fixed = fix_counts(stale)
    assert not wrong(fixed) and "FDA decision history" not in fixed, fixed
    assert "no past FDA decision on file" in fixed and "every one" not in fixed, fixed
    table = ('<meta name="description" content="S (S) FDA catalyst hub. 0 past FDA decisions."><div class="sub">S · '
             '0 past FDA decisions</div>S\'s FDA decisions in the run-up study (n=3), so the decision history above '
             'does not list them.')
    assert says_none(table), table


def says_none(doc):
    """A hub with no decision history but a run-up table of study decisions must not say it has none."""
    return not HEAD.search(doc) and bool(STUDY.search(doc)) and bool(
        ZERO_D.search(doc) or ZERO_S.search(doc) or ABOVE.search(doc))


def main():
    self_check()
    hubs = sorted(glob.glob(os.path.join(SITE, "ticker", "*", "index.html")))
    if not hubs:
        print("FAIL: no ticker hubs found")
        return 1
    bad, seen = [], 0
    for p in hubs:
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        h, s, rows = counts(doc)
        seen += h is not None
        if wrong(doc):
            bad.append((os.path.basename(os.path.dirname(p)), h, s, rows))
        elif says_none(doc):
            bad.append((os.path.basename(os.path.dirname(p)), "none", "0 or none, under a run-up table of decisions", rows))
    if not seen:
        print("FAIL: no hub has an 'FDA decision history' heading; the layout changed and this guard reads nothing")
        return 1
    for tk, h, s, rows in bad:
        print(f"  FAIL /ticker/{tk}: heading says {h}, summary says {s}, the page shows {rows} decision row(s)")
    if bad:
        print(f"\n{len(bad)} hub(s) count decisions they do not show. Run fix_ticker_hub_counts.py.")
        return 1
    print(f"  PASS: {len(hubs)} ticker hubs ({seen} with a decision history), every count equals its rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())

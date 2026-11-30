"""A /ticker hub's decision count must equal the /fda-decision rows it renders.

2026-11-30: after the 2026-11-26 retirement of 76 held decision pages, 29 hubs still said "1 past FDA decision"
(four said 2) over an "FDA decision history (N)" heading with no row under it, and their descriptions promised
"Source document and measured run-up on every one". /ticker/IONI (I-ON Digital Corp.) claimed the Dawnzera approval
that belongs to Ionis (IONS). fix_ticker_hub_counts.py now corrects any such hub on every rebuild; this fails the
rebuild if one is left. It checks its own detector on planted snippets first, and fails if no real hub has a history
heading, a summary count or a run-up table, so a layout change that blinds it turns CI red instead of green.
"""
import glob
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from fix_ticker_hub_counts import counts, wrong, fix_counts, HEAD, STUDY, ZERO_D, ZERO_S, ABOVE, ld_lists  # noqa: E402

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
    tail = table.replace('0 past FDA decisions."', '0 past FDA decisions. Source document and measured run-up on every one."')
    assert says_none(tail.replace("<div class=\"sub\">S · 0 past FDA decisions</div>", "").replace(
        ", so the decision history above does not list them.", "")), tail
    # a stale description or JSON-LD count alone is a fault, and the fixer counts the history section only
    desc = ok.replace('<div class="sub">', '<meta name="description" content="X hub. 2 past FDA decisions. Source '
                      'document and measured run-up on every one."><div class="sub">')
    assert wrong(desc) and not wrong(fix_counts(desc)), fix_counts(desc)
    ld = ok + ('<script type="application/ld+json">{"@graph": [{"@type": "ItemList", "numberOfItems": 2, '
               '"itemListElement": [{"position": 1}]}]}</script>')
    assert wrong(ld) and ld_lists(fix_counts(ld)) == [(1, 1)], fix_counts(ld)
    assert counts(fix_counts(later))[0] is None and "no past FDA decision on file" in fix_counts(later), fix_counts(later)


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
    bad, seen, subs, tables = [], 0, 0, 0
    for p in hubs:
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        h, s, rows = counts(doc)
        seen += h is not None
        subs += s is not None
        tables += bool(STUDY.search(doc))
        if wrong(doc):
            bad.append((os.path.basename(os.path.dirname(p)), h, s, rows))
        elif says_none(doc):
            bad.append((os.path.basename(os.path.dirname(p)), "none", "0 or none, under a run-up table of decisions", rows))
    if not seen or not subs or not tables:
        print(f"FAIL: hubs with a history heading {seen}, a summary count {subs}, a run-up table {tables}; "
              "the layout changed and this guard reads nothing")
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

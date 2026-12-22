"""CI guard: a static HTML page must never render a company the data layer doesn't know.

WHY THIS EXISTS — the gap that let P0-A ship twice
The ticker fan-out (BNTX/CTMX/EVAX/MIRM on decisions they weren't parties to) was "fixed" in
api/data.js, and every existing guard read the DATA layer — api/data.js, dataset.mjs, the CSVs.
None read the rendered HTML. So the homepage, screener, month calendars and condition pages kept
rendering the phantom rows while every test passed. The defect was found by hand, not by CI.

This guard closes that gap. The authoritative truth is:
    the SLATE (api/data.js — forward catalysts) + the decisions archive (past decisions).
Every ticker a static listing page renders as a `/pdufa/{TICKER}` row must appear in one of those.
BNTX/CTMX/EVAX/MIRM were in NEITHER (pure join artifacts); ALPMY was removed from the slate when
its event was decided. All five would fail here.

2026-12-22: one narrow exception, by exact page, not by ticker. The slate holds day-dated forward catalysts only,
so a PDUFA row whose sponsor stated just a quarter, half, month or year (dp != "day", e.g. Zealand's dasiglucagon,
"end of the second quarter of 2027") is in dataset.mjs as its OWN row but never in the slate. A company with only such
a row (ZLDPF) has nothing in either list, and its own event page link failed here, holding the Dec 22 rebuild. The
exception admits exactly the /pdufa/{slug} that such an undecided row names as its url and nothing else: no other slug
of that ticker, no ticker-level pass. A join artifact (BNTX/CTMX/EVAX/MIRM) has no row of its own and still fails.

Scope: the forward/listing pages that render catalyst rows. NOT the /pdufa detail pages themselves
(they're being retired/redirected separately), and not backups.

    python tests/test_static_pages_match_slate.py
"""
import json, os, re, sys, glob

SITE = 'pdufa_site_src'
API = os.path.join(SITE, 'api', 'data.js')
DECISIONS = os.path.join(SITE, 'decisions', 'index.html')


def allowed_tickers():
    """Tickers the data layer legitimately knows: forward slate + decisions archive."""
    tk = set()
    src = open(API, encoding='utf-8').read()
    i = src.find('const SLATE=')
    slate, _ = json.JSONDecoder().raw_decode(src[i + len('const SLATE='):])
    for c in slate['catalysts']:
        if c.get('ticker'):
            tk.add(c['ticker'].upper())
    arch = open(DECISIONS, encoding='utf-8').read()
    for t in re.findall(r'/fda-decision/([A-Z]{1,6})-\d{4}-\d{2}-\d{2}', arch):
        tk.add(t.upper())
    return tk


DATASET = os.path.join(SITE, 'api', 'v1', 'dataset.mjs')


def own_row_slugs():
    """/pdufa/{slug}s that an undecided, non-day-precision PDUFA row in dataset.mjs names as its own url.
    These rows are kept out of the day-dated slate by design, so only their exact page is admitted."""
    if not os.path.exists(DATASET):
        return set()
    src = open(DATASET, encoding='utf-8').read()
    rows = json.loads(src[src.index('['):src.rindex(']') + 1])
    out = set()
    for r in rows:
        if r.get('type') != 'PDUFA' or str(r.get('dp') or 'day') == 'day':
            continue
        if str(r.get('st') or '').lower() in ('decided', 'withdrawn'):
            continue
        url, t = str(r.get('url') or ''), str(r.get('t') or '').upper()
        m = re.match(r'/pdufa/([A-Za-z0-9-]+)$', url)
        if m and t and m.group(1).upper().startswith(t + '-'):
            out.add(m.group(1))
    return out


# static listing pages that render catalyst rows (glob + explicit)
def listing_pages():
    pages = ['index.html', 'calendar/index.html', 'screener/index.html']
    pages += [os.path.relpath(p, SITE) for p in glob.glob(os.path.join(SITE, 'calendar', '2026', '*', 'index.html'))]
    pages += [os.path.relpath(p, SITE) for p in glob.glob(os.path.join(SITE, 'calendar', '2027', '*', 'index.html'))]
    pages += [os.path.relpath(p, SITE) for p in glob.glob(os.path.join(SITE, 'condition', '*', 'index.html'))]
    seen, out = set(), []
    for p in pages:
        if p not in seen and os.path.exists(os.path.join(SITE, p)):
            seen.add(p); out.append(p)
    return out


def main():
    if not os.path.exists(API):
        print(f'  SKIP {API} not found'); return 0
    allowed = allowed_tickers()
    own = own_row_slugs()
    fail = 0
    checked = 0
    for rel in listing_pages():
        html = open(os.path.join(SITE, rel), encoding='utf-8').read()
        checked += 1
        # every /pdufa/{slug} link rendered on this page -> leading ticker
        rendered = set()
        for slug in re.findall(r'href="/pdufa/([A-Za-z0-9-]+)"', html):
            if slug in own:
                continue
            m = re.match(r'([A-Za-z]{1,6})', slug)
            if m:
                rendered.add(m.group(1).upper())
        unknown = sorted(t for t in rendered if t not in allowed)
        if unknown:
            print(f'  FAIL {rel}: renders /pdufa rows for tickers absent from the slate AND the '
                  f'decisions archive: {unknown}')
            fail += 1
    if fail:
        print(f'\n{fail} static page(s) render a company the data layer does not know. This is the '
              f'ticker-fan-out class — the page must match the slate. DO NOT PUBLISH.')
        return 1
    print(f'OK -- {checked} listing pages, every rendered /pdufa ticker is in the slate or the '
          f'decisions archive ({len(allowed)} known tickers).')
    return 0


if __name__ == '__main__':
    sys.exit(main())

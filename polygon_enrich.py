# -*- coding: utf-8 -*-
"""polygon_enrich.py (name kept for workflow history; FMP only since 2026-11-10, Polygon code removed 2026-11-13) — make the forward calendar's market data GENUINELY current.

WHY THIS EXISTS
The site advertised "live" data whose every row was stamped 2026-07-11 for twelve days. The badge
was honest-ified to show the real "data through" date, but the real fix is to actually refresh the
data. This does that for the half Polygon can supply: price, market cap -> cap tier, and average
daily volume, for the FORWARD catalysts.

HARD RULE — FORWARD ONLY.
It refreshes ONLY upcoming PDUFA catalysts (status != Decided, date >= today). A decided event's
market_cap is a HISTORICAL snapshot the run-up cohort study depends on; overwriting it with today's
value would corrupt that study. Decided rows are never touched.

WHAT POLYGON CAN'T DO — it has no PDUFA dates, drugs, or approval/CRL outcomes. Catalyst DISCOVERY
stays with catalyst_crawler.py (SEC/FDA/CT.gov). This script only refreshes quantitative fields on
catalysts that already exist.

WRITES (both surfaces, kept in agreement):
  pdufa_site_src/api/data.js         -> SLATE[].price/mcap/cap/adv, SLATE.as_of = today
  pdufa_site_src/api/v1/dataset.mjs  -> forward PDUFA records: _d.market_cap_usd, cap, ua = now

Backs up both first (.bak_polygon). Idempotent — safe to run hourly. Never invents a value: if
Polygon has no data for a ticker (e.g. an unsponsored ADR), the existing value is kept unchanged.

    python polygon_enrich.py [--dry-run] [--tickers MNKD CAPR ...]
"""
import os, re, sys, json, time, argparse
import datetime as dt
import urllib.request, urllib.parse, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, 'pdufa_site_src')
DATA_JS = os.path.join(SITE, 'api', 'data.js')
DATASET = os.path.join(SITE, 'api', 'v1', 'dataset.mjs')
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402
TODAY = eastern_today()   # RULE 1: was dt.date.today() on a UTC runner, so SLATE.as_of read tomorrow after 20:00 ET
NO_FEED = os.path.join(HERE, '_price_no_feed.json')   # tickers no feed carries, each with a reason
NOW_ISO = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')



def cap_tier(mcap):
    if not mcap:
        return None
    m = float(mcap)
    if m < 50e6:  return 'Nano'
    if m < 300e6: return 'Micro'
    if m < 2e9:   return 'Small'
    if m < 10e9:  return 'Mid'
    return 'Large'


def _et_now():
    from zoneinfo import ZoneInfo
    return dt.datetime.now(dt.timezone.utc).astimezone(ZoneInfo('America/New_York'))


def quote_day(rows, now=None):
    """2026-12-31: the session a quote's price comes from. Before 9:30 AM ET on a weekday, or on a weekend, no
    session has traded today, so the quote is the last close: it takes the date of the last daily bar (else the
    weekday before today). The Dec 30, 2026 6 AM ET run stamped Dec 29 closes and market caps "2026-12-30"."""
    from nyse_sessions import is_session   # full-day market closures (New Year's Day, MLK Day, ...)
    now = now or _et_now()
    today = now.date()
    if is_session(today) and (now.hour, now.minute) >= (9, 30):
        return today.isoformat()
    last = [str(r[0])[:10] for r in (rows or []) if str(r[0])[:10] < today.isoformat()]
    if last:
        return last[-1]
    d = today - dt.timedelta(days=1)
    while not is_session(d):
        d -= dt.timedelta(days=1)
    return d.isoformat()


class Feed:
    """2026-11-10: FMP via price_source (one batch call for prices and one for market caps; one daily series per
    ticker for ADV). Polygon is only price_source's fallback for a week. The file keeps its name so the workflow
    history stays readable; the step is now titled "Refresh prices / market caps (FMP ...)"."""

    def __init__(self, tickers):
        import price_source as ps
        self.ps = ps
        self.q = ps.quotes(tickers)
        self.m = ps.market_caps(tickers)
        self.pday = {}

    def price_adv(self, t):
        start = (TODAY - dt.timedelta(days=45)).isoformat()
        rows = self.ps.daily(t, start, TODAY.isoformat())
        vols = [v for _, _, v in rows[-20:] if v]
        adv = round(sum(vols) / len(vols)) if vols else None
        price = (self.q.get(t) or {}).get("price")
        pday = quote_day(rows) if price is not None else None
        if price is None and rows:
            price, pday = rows[-1][1], str(rows[-1][0])[:10]   # a daily close is dated by its own session
        self.pday[t] = pday
        return price, adv

    def mcap(self, t):
        return self.m.get(t)



def read_slate(txt):
    i = txt.find('const SLATE=')
    obj, end = json.JSONDecoder().raw_decode(txt[i + len('const SLATE='):])
    span = (i + len('const SLATE='), i + len('const SLATE=') + end)
    return obj, span


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--tickers', nargs='+')
    ap.add_argument('--plant-missing', help='guard self-test: pretend this ticker returned nothing')
    a = ap.parse_args()
    t0 = time.time()

    djs = open(DATA_JS, encoding='utf-8').read()
    slate, span = read_slate(djs)
    cats = slate['catalysts']
    tickers = list(dict.fromkeys(c['ticker'] for c in cats if c.get('ticker')))
    if a.tickers:
        want = {t.upper() for t in a.tickers}
        tickers = [t for t in tickers if t.upper() in want]
    feed = Feed(tickers)
    try:
        no_feed = json.load(open(NO_FEED, encoding='utf-8')).get('tickers', {})
    except Exception:
        no_feed = {}

    print(f'Price enrich (FMP): {len(tickers)} forward catalysts, as of {TODAY} (Eastern)')
    fresh = {}
    ok = fail = 0
    missing = []
    for t in tickers:
        price, adv = feed.price_adv(t)
        mc = feed.mcap(t)
        if a.plant_missing and t.upper() == a.plant_missing.upper():
            price = mc = None
        if price is None and mc is None:
            fail += 1
            if t not in no_feed:
                missing.append(t)
            print(f'  {t:6s} no price data from any feed — keeping existing'
                  + (f' (known: {no_feed[t]})' if t in no_feed else '  <-- NOT on _price_no_feed.json'))
            continue
        fresh[t] = {'price': price, 'adv': adv, 'mcap': mc, 'pday': feed.pday.get(t) or quote_day(None)}
        ok += 1
        tier = cap_tier(mc)
        mcs = f'{round(mc/1e6)}M' if mc else 'kept'
        print(f'  {t:6s} price={price} mcap={mcs} tier={tier or "kept"} adv={adv}')

    # ---- patch data.js SLATE (forward only; keep any field Polygon couldn't supply) ----
    changed = 0
    for c in cats:
        f = fresh.get(c.get('ticker'))
        if not f:
            continue
        # 2026-12-23: each value carries the Eastern day it was refreshed. A ticker no feed answered keeps its old
        # price and market cap (issue 813: 54 tickers while FMP was over its allowance), and the API served those
        # under a slate as_of of today with nothing saying how old they were. A kept value keeps its old stamp, so
        # its age shows; a value refreshed before this stamp existed has none (null: age unknown).
        if f['price'] is not None:
            c['price'] = round(float(f['price']), 2); c['price_as_of'] = f['pday']
        if f['adv']   is not None: c['adv'] = f['adv']
        if f['mcap']  is not None:
            c['mcap'] = float(f['mcap']); c['cap'] = cap_tier(f['mcap']) or c.get('cap')
            c['mcap_as_of'] = f['pday']   # the session the market cap is from (quote_day), not the run's day
        changed += 1
    slate['as_of'] = TODAY.isoformat()
    new_djs = djs[:span[0]] + json.dumps(slate, separators=(',', ':')) + djs[span[1]:]

    # ---- patch dataset.mjs (forward PDUFA records only: mcap + cap + ua) ----
    dtxt = open(DATASET, encoding='utf-8').read()
    s = dtxt.index('['); e = dtxt.rindex(']') + 1
    arr = json.loads(dtxt[s:e])
    drecs = 0
    for r in arr:
        if r.get('type') != 'PDUFA' or r.get('st') == 'Decided':
            continue
        d = str(r.get('d', ''))[:10]
        if d < TODAY.isoformat():
            continue
        f = fresh.get(r.get('t'))
        if not f:
            continue
        if f['mcap'] is not None:
            r.setdefault('_d', {})['market_cap_usd'] = float(f['mcap'])
            r['_d']['market_cap_as_of'] = f['pday']   # the session it is from (quote_day; see the slate note above)
            r['cap'] = cap_tier(f['mcap']) or r.get('cap')
        r['ua'] = NOW_ISO          # this record's market data was genuinely refreshed just now
        drecs += 1
    new_dtxt = dtxt[:s] + json.dumps(arr, separators=(',', ':')) + dtxt[e:]

    import price_source as ps
    print(f'\nrefreshed: {ok} tickers ok, {fail} no-data | data.js rows {changed} | '
          f'dataset.mjs forward PDUFA rows {drecs} | {time.time() - t0:.0f}s | {ps.summary()}')
    if a.dry_run:
        print('DRY RUN — nothing written')
    else:
        for path, new in ((DATA_JS, new_djs), (DATASET, new_dtxt)):
            open(path + '.bak_polygon', 'w', encoding='utf-8').write(open(path, encoding='utf-8').read())
            open(path, 'w', encoding='utf-8').write(new)
        print(f'wrote data.js + dataset.mjs (backups: *.bak_polygon). ua stamped {NOW_ISO}')
    # Guard (audit 2026-11-09 §4c.3): never an empty-close silent skip. Everything that did refresh is written above,
    # so the site still deploys current prices; the step then fails NAMING the tickers, and the workflow opens one
    # PRICES issue. A ticker no feed carries goes on _price_no_feed.json with a reason instead.
    # 2026-12-31: the cause goes with the list, so price_alert.py keeps one PRICES issue and speaks up only when the
    # cause changes (19 issues opened Dec 10-30 for the same FMP plan limit, one per change in the ticker list).
    cause = ('feed_refused' if (ps.fmp_tripped() or (missing and ok == 0)) else 'symbols') if missing else ''
    open(os.path.join(HERE, '_price_missing.json'), 'w', encoding='utf-8').write(
        json.dumps({'as_of': TODAY.isoformat(), 'missing': missing, 'cause': cause}, indent=1))
    if missing:
        print(f'::error::price feed returned nothing for {len(missing)} forward ticker(s): {", ".join(missing)}')
        sys.exit(3)


if __name__ == '__main__':
    main()

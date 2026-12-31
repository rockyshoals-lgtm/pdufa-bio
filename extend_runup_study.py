# -*- coding: utf-8 -*-
"""extend_runup_study.py -- add every newly-decided PDUFA to the run-up dataset.

The run-up study is the site's proprietary asset: 1,705 PDUFA events with real daily price behaviour
from T-90 into the decision. It had gone stale at PDUFA date 2026-02-21 while the decisions archive
kept growing -- 122 decided PDUFAs (118 of them 2026) were missing, including every July approval.
Every decision we publish and never fold back into the study is data the moat does not compound.

This reads the decisions archive (the canonical published record), finds what the study lacks, pulls
daily bars from Polygon, and computes the same metrics with the same conventions as the existing rows:

  eve_date    last trading day strictly before the decision date
  eve_price   close on eve_date
  runup_Nd    PERCENT return from the close N trading days before eve -> eve close
  post_Nd     PERCENT return from eve close -> close N trading days after
  T-A_T-B     FRACTION return from A trading days before eve -> B trading days before eve
              (kept as a fraction because that is how the existing 1,705 rows store it)
  vol_ratio   decision-day volume / mean volume over the 30 sessions before eve

Rows are appended, never rewritten, and a row is skipped unless Polygon returns enough history to
compute it honestly -- a partial row would silently corrupt the study's aggregates.

    python extend_runup_study.py [--dry-run] [--limit N]
"""
import argparse, csv, json, os, re, sys, time
import datetime as dt
import urllib.request, urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
DECISIONS = os.path.join(SITE, "decisions", "index.html")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")


def load_key():
    for p in (os.path.join(HERE, "Odin Perfection", ".env_master"), os.path.join(HERE, ".env")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return os.environ.get("FMP_API_KEY")   # 2026-11-13: prices come from price_source (FMP)


KEY = load_key()


def bars(t, start, end):
    """[(date, close, volume)] ascending, split-adjusted. 2026-11-10: price_source (FMP primary, Polygon fallback)."""
    import price_source
    b = price_source.daily(t, start, end)
    if b:
        return b
    return saved_bars(t, start, end)


_SAVED = None


def saved_bars(t, start, end):
    """[(date, close, 0)] from the closes already committed in this repo, when the feed returns nothing (FMP's data cap,
    2026-12-09 on). Two sources only, never spliced:
      stock_runup_cache.json                          Polygon closes recorded before the 2026-11-10 cutover
      _chart_pxcache.json, conf_study/px_fmp.json     FMP closes saved by earlier builds
    One series must run from the T-90 session (main() refuses a shorter one) to at least nine calendar days after the
    decision (`end` is 20 days after it); if it starts too late for T-120, that figure stays blank. Where a second series covers the same days, every
    shared close has to agree within 1%, or the window is refused. Tickers in _price_hold.json use Polygon only.
    Volume is not on file, so vol_ratio stays blank."""
    global _SAVED
    if _SAVED is None:
        _SAVED = []
        for f in ("stock_runup_cache.json", "_chart_pxcache.json", os.path.join("conf_study", "px_fmp.json")):
            try:
                _SAVED.append((f, json.load(open(os.path.join(HERE, f), encoding="utf-8"))))
            except (OSError, ValueError):
                pass
        try:
            hold = json.load(open(os.path.join(HERE, "_price_hold.json"), encoding="utf-8"))
        except (OSError, ValueError):
            hold = {}
        _SAVED.append(("hold", hold))
    hold = _SAVED[-1][1].get(t) or {}
    lo = (dt.date.fromisoformat(start) + dt.timedelta(days=100)).isoformat()
    hi = (dt.date.fromisoformat(end) - dt.timedelta(days=11)).isoformat()
    series = []
    for f, data in _SAVED[:-1]:
        raw = data.get(t)
        if not raw or (f != "stock_runup_cache.json" and hold.get("before", "") > start):
            continue
        pts = raw.items() if isinstance(raw, dict) else [(x[0], x[1]) for x in raw]
        w = sorted((d[:10], float(c)) for d, c in pts if c and start <= d[:10] <= end)
        if w:
            series.append((f, w))
    full = [(f, w) for f, w in series if w[0][0] <= lo and w[-1][0] >= hi]
    if not full:
        return []
    f0, best = full[0]
    for f, w in series:
        if f == f0:
            continue
        m = dict(w)
        off = [d for d, c in best if d in m and abs(m[d] / c - 1) > 0.01]
        if off:
            print(f"   saved closes refused for {t} {start}..{end}: {f0} and {f} differ on {len(off)} day(s), first {off[0]}")
            return []
    return [(d, c, 0) for d, c in best]


def mcap_tier(mcap):
    if not mcap:
        return ""
    m = float(mcap)
    if m < 50e6:
        return "Nano (<$50M)"
    if m < 300e6:
        return "Micro ($50M-$300M)"
    if m < 2e9:
        return "Small ($300M-$2B)"
    if m < 10e9:
        return "Mid ($2B-$10B)"
    return "Large (>$10B)"


def _fmp_tier(tk, eve):
    try:
        from fmp_mcap import mcap_on
        return mcap_tier(mcap_on(tk, eve))
    except Exception:  # noqa: BLE001
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    existing = list(csv.DictReader(open(CSVF, encoding="utf-8-sig", errors="replace")))
    cols = list(existing[0].keys())
    have = {(r["ticker"], r["pdufa_date"][:10]) for r in existing}

    # canonical published decisions + their outcome
    html = open(DECISIONS, encoding="utf-8", errors="replace").read()
    dec = {}
    for m in re.finditer(r'href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"', html):
        tk, d = m.group(1), m.group(2)
        tail = html[m.end():m.end() + 260].lower()
        if "not approvable" in tail:
            continue   # 2026-11-13: a device PMA letter (NVCR) is not a PDUFA event; it would have been read as APPROVAL
        oc = "CRL" if ("crl" in tail or "complete response" in tail) else "APPROVAL"
        dec.setdefault((tk, d), oc)

    # drug / company / mcap context from the API dataset where we have it
    meta = {}
    try:
        src = open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
        arr, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
        for r in arr:
            if r.get("t"):
                meta.setdefault(r["t"], r)
    except Exception:
        pass

    # 2026-11-18: only primary-sourced decisions enter, labelled from their own page (runup_study_events.py). A
    # page that is unverified today and sourced later enters then; a second page for a price event already in
    # the study (same ticker, same eve close) never does.
    from runup_study_events import (decision_facts, eligibility, excluded_keys, load_decision_sources,
                                    load_exclusions)
    excl = load_exclusions()
    # curate_runup_study.py removed these as a second row of one FDA action or one price event; don't re-price them
    same = excluded_keys("same ") | excluded_keys("no fresh US price")
    # 2026-12-31: decisions with no page, each with a dated announcement (runup_study_decision_sources.json)
    sourced = {}
    for k, e in load_decision_sources().items():
        tk, d = k.split("-", 1)
        if e.get("in_study") and (tk, d) not in dec:
            sourced[(tk, d)] = e
            dec[(tk, d)] = e["outcome"]
    have_eve = {(r["ticker"], (r.get("eve_date") or "")[:10]) for r in existing}
    facts = {}
    for k in list(dec):
        if f"{k[0]}_{k[1].replace('-', '')}" in same:
            dec.pop(k)
            continue
        f = decision_facts(*k)
        ok, why = eligibility(k[0], k[1], f, excl)
        if not ok:
            dec.pop(k)
            continue
        facts[k] = f or ({"drug": sourced[k]["drug"], "indication": sourced[k].get("indication", "")}
                         if k in sourced else None)
        if f and f["outcome"] in ("APPROVAL", "CRL"):
            dec[k] = f["outcome"]
    todo = sorted([k for k in dec if k not in have], key=lambda x: x[1])
    if a.limit:
        todo = todo[:a.limit]
    print(f"study rows: {len(existing)}  (through {max(r['pdufa_date'][:10] for r in existing)})")
    print(f"archive decisions: {len(dec)}  |  MISSING from study: {len(todo)}")
    if not todo:
        print("nothing to add."); return

    added, skipped = [], []
    for n, (tk, d) in enumerate(todo, 1):
        pd = dt.date.fromisoformat(d)
        b = bars(tk, (pd - dt.timedelta(days=260)).isoformat(),
                 (pd + dt.timedelta(days=20)).isoformat())
        if len(b) < 95:
            skipped.append((tk, d, f"only {len(b)} bars")); continue
        dates = [x[0] for x in b]; closes = [x[1] for x in b]; vols = [x[2] for x in b]
        # eve = last session strictly before the decision date
        eve_i = None
        for i, dd in enumerate(dates):
            if dd < d:
                eve_i = i
            else:
                break
        if eve_i is None or eve_i < 92 or eve_i + 1 >= len(closes):
            skipped.append((tk, d, "insufficient window around eve")); continue
        # 2026-12-31: the eve and the next bar must be the sessions on either side of the decision. A feed that omits
        # days without a trade would otherwise measure the move over the wrong days.
        from sync_decision_runup_chip import nyse_closed
        prev, nxt = pd - dt.timedelta(days=1), pd
        while nyse_closed(prev.isoformat()):
            prev -= dt.timedelta(days=1)
        while nyse_closed(nxt.isoformat()):
            nxt += dt.timedelta(days=1)
        if dates[eve_i] != prev.isoformat() or dates[eve_i + 1] != nxt.isoformat():
            skipped.append((tk, d, f"no close on {prev} or {nxt}")); continue
        eve_p = closes[eve_i]

        def pct(back):
            j = eve_i - back
            return (eve_p / closes[j] - 1) * 100 if j >= 0 and closes[j] else ""

        def post(fwd):
            j = eve_i + fwd
            return (closes[j] / eve_p - 1) * 100 if j < len(closes) and eve_p else ""

        def frac(a_back, b_back):
            ia, ib = eve_i - a_back, eve_i - b_back
            return (closes[ib] / closes[ia] - 1) if ia >= 0 and ib >= 0 and closes[ia] else ""

        base = [v for v in vols[max(0, eve_i - 30):eve_i] if v]
        dec_vol = vols[eve_i + 1] if eve_i + 1 < len(vols) else vols[eve_i]
        vr = (dec_vol / (sum(base) / len(base))) if base else ""
        # 2026-12-31: a foreign share quoted over the counter can go days without a US trade; the feed repeats the last
        # close. That is not a price reaction (curate_runup_study.no_trade_reason removes any such row on file).
        if (base and not dec_vol) or (len(closes) > eve_i + 1 and len(set(closes[max(0, eve_i - 5):eve_i + 2])) == 1):
            skipped.append((tk, d, "no fresh US price on the decision day")); continue

        if (tk, dates[eve_i]) in have_eve:
            skipped.append((tk, d, f"same price event as a study row (eve {dates[eve_i]})")); continue
        m = meta.get(tk, {})
        f = facts.get((tk, d)) or {}
        row = {c: "" for c in cols}
        row.update({
            # labels from THIS decision's page; meta is only the ticker's company name (its first dataset row
            # can be another product entirely: the 2026-11-18 tebipenem-for-neladalkib mislabel)
            "ticker": tk, "company": m.get("company", "") or "", "asset": f.get("drug", "") or "",
            "indication": f.get("indication", "") or "",
            "pdufa_date": d, "outcome": dec[(tk, d)],
            "outcome_bin": "1" if dec[(tk, d)] == "APPROVAL" else "0",
            "eve_price": eve_p, "eve_date": dates[eve_i],
            "runup_30d": pct(30), "runup_21d": pct(21), "runup_14d": pct(14),
            "runup_7d": pct(7), "runup_5d": pct(5), "runup_3d": pct(3),
            "post_1d": post(1), "post_2d": post(2), "post_5d": post(5),
            "vol_ratio": vr,
            # 2026-11-03: the dataset field almost never exists, so 97 rows shipped untiered and every by-size
            # figure silently excluded them. FMP's market cap on the eve date is the fallback (fmp_mcap.py).
            # FMP's market cap ON THE EVE DATE; the dataset field is today's cap of whichever row came first
            "mcap_tier": _fmp_tier(tk, dates[eve_i]),
            "cache_key": f"{tk}_{d.replace('-', '')}",
            "T-90_T-7": frac(90, 7), "T-90_T-3": frac(90, 3), "T-90_T-1": frac(90, 1),
            "T-60_T-7": frac(60, 7), "T-60_T-3": frac(60, 3), "T-60_T-1": frac(60, 1),
            "T-45_T-7": frac(45, 7), "T-45_T-3": frac(45, 3), "T-45_T-1": frac(45, 1),
            "T-25_T-7": frac(25, 7), "T-25_T-3": frac(25, 3), "T-25_T-1": frac(25, 1),
        })
        import add_t120_baseline as t120
        if not t120.held(tk, d):   # the same measurement add_t120_baseline.py makes, from the closes already in hand
            for c, v in t120.compute([(x[0], x[1]) for x in b], d).items():
                if c in cols:
                    row[c] = f"{v:.6f}"
        added.append(row)
        have_eve.add((tk, dates[eve_i]))
        if n % 20 == 0:
            print(f"  {n}/{len(todo)}  ({len(added)} computed, {len(skipped)} skipped)")
        time.sleep(0.09)

    print(f"\ncomputed {len(added)} new rows | skipped {len(skipped)} (no usable price history)")
    for s in skipped[:40]:
        print(f"   skip {s[0]:6s} {s[1]}  {s[2]}")
    if skipped[40:]:
        print(f"   ... and {len(skipped)-40} more")
    if added:
        yr = {}
        for r in added:
            yr[r["pdufa_date"][:4]] = yr.get(r["pdufa_date"][:4], 0) + 1
        print("  new rows by year:", dict(sorted(yr.items())))
        print(f"  study would go {len(existing)} -> {len(existing)+len(added)} rows, "
              f"through {max(r['pdufa_date'] for r in added)}")

    if a.dry_run:
        print("\nDRY RUN -- not written."); return
    if not added:
        return
    import shutil
    shutil.copyfile(CSVF, CSVF + ".bak_extend")
    with open(CSVF, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        allrows = existing + added
        allrows.sort(key=lambda r: str(r.get("pdufa_date") or ""))
        w.writerows(allrows)
    print(f"\nwrote {CSVF} ({len(existing)+len(added)} rows; backup .bak_extend)")


if __name__ == "__main__":
    main()

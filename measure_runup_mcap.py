# -*- coding: utf-8 -*-
"""measure_runup_mcap.py -- each run-up study row's market cap MEASURED at its own eve date from SEC filings.

Why (2026-12-24): 940 of the 1,165 rows in pdufa_runup_bifrost_v2.csv carry a word in `mcap` ("micro", "large", ...)
copied from an old file; their `mcap_tier` was never measured at the decision. Every "by market cap" figure on the
site rests on those tiers. This script measures them from SEC's free XBRL data instead of guessing:

    mcap = shares outstanding (dei:EntityCommonStockSharesOutstanding, the filing cover count) x eve_price

  * the count used is the latest one whose as-of date ('end') is ON OR BEFORE the row's eve_date, and no more than
    STALE_DAYS (200) before it, else the row is unmeasured ('stale count');
  * classes of common stock reported for the same filing and date are summed (preferred is never summed), and the
    classes summed are recorded; several unlabeled counts for one filing are not summed ('unlabeled multiple counts');
    a later 10-Q/10-K filed before the eve with no cover count (a company that moved to per-class tagging, which the
    companyfacts feed leaves out) leaves the row unmeasured ('later filing has no count');
  * eve_price (2026-12-24, coordinator's choice): the FMP split-adjusted, NOT dividend-adjusted close on the eve date
    already saved in conf_study/px_fmp.json (historical-price-eod/light; no new FMP calls). The study CSV's own
    eve_price is not used: for the 2020-2025 research rows it is also dividend-adjusted (Pfizer 2020-02-25: $24.64
    against a close of about $33). 2026-12-24: when px_fmp.json has no close for the eve, the same-convention closes
    saved in _chart_pxcache.json (FMP, for the charts) and then stock_runup_cache.json (Polygon) are read; a held
    ticker's FMP closes (_price_hold.json) are skipped. A row with no saved close is unmeasured ('no as-traded close
    on file'). 2026-12-25: a row decided on or after CSV_CLOSE_FROM with no saved close takes its own CSV eve_price,
    which extend_runup_study.py wrote from Polygon's split-adjusted bars (the same convention; it matches the saved
    closes on all 156 such rows that have one). Each record names its price source;
  * the count is as reported then, the close is split-adjusted to the day it was saved: a split ratio fact dated
    after the count, a jump of more than 3x / less than 1/3 between consecutive counts after it, or (with the saved
    closes) a change of more than SPLIT_JUMP between consecutive counts after the eve, leaves the row unmeasured
    ('possible split') rather than guessing a ratio; a 3-for-2 split is not caught by counts alone;
  * foreign filers and ADRs (20-F/40-F/6-K counts, OTC Y/F tickers, known ADS lines) are unmeasured
    ('foreign filer / ADR'); ADR ratios are never guessed;
  * a ticker with no CIK in sec_ticker_cik.json, or whose SEC name does not match the study's company (a reused
    ticker, a rename), is unmeasured.
A row that cannot be measured confidently gets NO tier. Tier thresholds: fmp_mcap.tier_label (one owner).

Data: https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json, read only with --fetch (CI; User-Agent from env
SEC_USER_AGENT, <= ~6 requests a second). Only what the measurement needs is kept, in _sec_shares_cache.json
(committed), so reruns need no network. No paid data, no FMP calls.

Outputs: _runup_mcap_measured.json keyed "TICKER|pdufa_date". With --write-csv: measured rows get numeric mcap and
mcap_tier; unmeasured rows whose mcap is a word (or blank) get mcap='' and mcap_tier=''; rows already numeric from
FMP keep theirs (a different SEC tier is reported, not written). Idempotent.

    python measure_runup_mcap.py [--dry-run|--write-csv] [--fetch] [--inspect TICKER]
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fmp_mcap import tier_label  # noqa: E402

CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
CIKF = os.path.join(HERE, "sec_ticker_cik.json")
CACHEF = os.path.join(HERE, "_sec_shares_cache.json")
OUTF = os.path.join(HERE, "_runup_mcap_measured.json")
SEC_UA = os.environ.get("SEC_USER_AGENT", "").strip() or "pdufa.bio research support@pdufa.bio"

STALE_DAYS = 200
JUMP = 3.0
SPLIT_JUMP = 1.9              # with the saved split-adjusted closes: a 2-for-1 split (or 1-for-2) shows in the counts
PXF = os.path.join(HERE, "conf_study", "px_fmp.json")
PRICE_SOURCE = "FMP split-adjusted close (historical-price-eod/light), saved in conf_study/px_fmp.json"
SPLIT_FILED_WINDOW = 100      # a split fact filed after the count, for a period ending this close before it
REFETCH_DAYS = 7
SHARES = "EntityCommonStockSharesOutstanding"
FOREIGN_FORMS = {"20-F", "20-F/A", "40-F", "40-F/A", "6-K", "6-K/A", "20FR12B", "40FR12B"}
PERIODIC = {"10-K", "10-Q", "10-KT", "10-QT"}
SPLIT_RE = re.compile(r"StockSplit|ReverseSplit", re.I)
# Lines that trade as American Depositary Shares (ADS) while the SEC count is of ordinary shares, including some
# 10-K filers (BeiGene/BeOne, DBV, Autolus, Immunocore, Teva). The ratio is not in companyfacts; never guessed.
KNOWN_ADS = {"ONC", "BGNE", "DBVT", "AUTL", "IMCR", "MESO", "TEVA", "LEGN", "HCM", "GLPG", "GMAB", "ASND", "ARGX",
             "BNTX", "VALN", "NVO", "AZN", "GSK", "SNY", "NVS", "TAK", "RDY", "ALC", "PHAR", "RDHL", "MDWD", "TLX",
             "ZLAB", "BCYC", "SLN", "NBTX", "ABVX"}
NAME_STOP = {"inc", "corp", "corporation", "co", "company", "plc", "ltd", "limited", "llc", "lp", "sa", "nv", "ag",
             "se", "as", "ab", "the", "and", "holdings", "holding", "group", "pharmaceuticals", "pharmaceutical",
             "pharma", "therapeutics", "biosciences", "bioscience", "biotherapeutics", "biopharma", "biotech",
             "biologics", "sciences", "science", "medical", "medicines", "health", "healthcare", "labs",
             "laboratories", "international", "technologies", "de", "of", "a", "class", "new", "com"}


def _d(s):
    return dt.date.fromisoformat(s[:10])


# ------------------------------------------------------------------------------------------------------- extraction
def _label(entry):
    """Class label of a count, if the feed carries one (segment/class/dimension), else None."""
    for k in ("segment", "segments", "class", "dimensions"):
        v = entry.get(k)
        if not v:
            continue
        if isinstance(v, dict):
            v = v.get("member") or v.get("value") or json.dumps(v, sort_keys=True)
        elif isinstance(v, list):
            v = "+".join(str(x.get("member", x)) if isinstance(x, dict) else str(x) for x in v)
        return str(v)
    return None


def extract(facts):
    """Compact what the measurement needs from a companyfacts JSON."""
    out = {"name": facts.get("entityName", ""), "shares": [], "splits": [], "filings": []}
    seen = {}
    for tax, concepts in (facts.get("facts") or {}).items():
        for concept, body in concepts.items():
            for unit, rows in (body.get("units") or {}).items():
                for r in rows:
                    accn, form, filed = r.get("accn"), r.get("form", ""), r.get("filed", "")
                    if accn and accn not in seen:
                        seen[accn] = [accn, form, filed]
                    if concept == SHARES and tax == "dei":
                        e = {k: r[k] for k in ("end", "val", "accn", "form", "filed") if k in r}
                        lab = _label(r)
                        if lab:
                            e["cls"] = lab
                        out["shares"].append(e)
                    elif SPLIT_RE.search(concept) and isinstance(r.get("val"), (int, float)):
                        out["splits"].append({"concept": f"{tax}:{concept}", "end": r.get("end", ""),
                                              "start": r.get("start", ""), "val": r["val"], "filed": filed,
                                              "accn": accn})
    keep = PERIODIC | {f + "/A" for f in PERIODIC} | FOREIGN_FORMS
    out["filings"] = sorted((v for v in seen.values() if v[1] in keep), key=lambda v: (v[2], v[0]))
    out["shares"].sort(key=lambda e: (e.get("end", ""), e.get("accn", ""), e.get("cls", "")))
    return out


# ---------------------------------------------------------------------------------------------------- measurement
def _groups(co):
    """{(accn, end): [entries]} for share counts."""
    g = defaultdict(list)
    for e in co.get("shares", []):
        if e.get("end") and isinstance(e.get("val"), (int, float)):
            g[(e.get("accn", ""), e["end"])].append(e)
    return g


def _total(entries):
    """(shares, classes, problem) for the counts of one filing and date."""
    labeled = [e for e in entries if e.get("cls")]
    if labeled:
        by = {}
        for e in labeled:
            if "preferred" in e["cls"].lower():
                continue
            if e["cls"] in by and by[e["cls"]] != e["val"]:
                return None, None, "conflicting counts"
            by[e["cls"]] = e["val"]
        unl = {e["val"] for e in entries if not e.get("cls")}
        if unl and not (len(unl) == 1 and unl.pop() == sum(by.values())):
            return None, None, "unlabeled multiple counts"   # a total that is not the sum of the classes
        if not by:
            return None, None, "no common-stock count"
        return sum(by.values()), sorted(by), None
    vals = {e["val"] for e in entries}
    if len(vals) > 1:
        return None, None, "unlabeled multiple counts"
    return vals.pop(), ["common (one count)"], None


def _series(co):
    """Per-filing totals sorted by as-of date (only clean groups)."""
    s = []
    for (accn, end), ents in _groups(co).items():
        n, _, prob = _total(ents)
        if n and not prob:
            s.append((end, n, accn))
    s.sort()
    return s


def _split_after(co, asof, accn=None):
    """Evidence of a split after the count date, or None. A ratio fact in the count's own filing that ends before the
    count date is a split the cover count already reflects."""
    a = _d(asof)
    for f in co.get("splits", []):
        if f.get("val") in (None, 0, 1, 1.0) or not f.get("end"):
            continue
        end = _d(f["end"])
        filed = _d(f["filed"]) if f.get("filed") else end
        if end > a or (filed > a and f.get("accn") != accn and (a - end).days <= SPLIT_FILED_WINDOW):
            return f"{f['concept']} {f['val']} ({f['end']})"
    s = _series(co)
    for (e0, n0, _), (e1, n1, _) in zip(s, s[1:]):
        if e1 > asof and n0 and (n1 / n0 > JUMP or n1 / n0 < 1 / JUMP):
            return f"count {n0:,} ({e0}) -> {n1:,} ({e1})"
    return None


def _norm_tokens(name):
    t = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower().replace("&", " and ")).split()
    return [w for w in t if w not in NAME_STOP and len(w) > 1]


def names_match(study_company, *sec_names):
    a = _norm_tokens(study_company)
    if not a:
        return True
    for n in sec_names:
        b = _norm_tokens(n)
        if b and (a[0] == b[0] or a[0] in b or b[0] in a):
            return True
    return False


def foreign_ticker(t):
    t = t.upper()
    return t in KNOWN_ADS or (len(t) == 5 and t[-1] in "YF")


_PX = None
_CH = None
_POL = None
_HOLD = None
# 2026-12-24 (OMW, coordinator: carry on with the free SEC share counts): when conf_study/px_fmp.json has no close for
# the eve, two other saved series of the same convention (split-adjusted, NOT dividend-adjusted) are read, in order:
#   _chart_pxcache.json   FMP historical-price-eod/full closes saved by price_source.py for the decision charts; on the
#                         61,838 ticker-days both files hold, they agree to the cent on all but one (SNSE 2026-06-15)
#   stock_runup_cache.json Polygon adjusted=true closes recorded before the 2026-11-10 cutover
# A ticker's FMP closes before its _price_hold.json date are never used (AstraZeneca, before February 2, 2026).
CHF = os.path.join(HERE, "_chart_pxcache.json")
POLF = os.path.join(HERE, "stock_runup_cache.json")
HOLDF = os.path.join(HERE, "_price_hold.json")
PRICE_SOURCE_CHART = "FMP split-adjusted close (historical-price-eod/full), saved in _chart_pxcache.json"
PRICE_SOURCE_POLYGON = "Polygon split-adjusted close (adjusted=true), saved in stock_runup_cache.json before 2026-11-10"


def _load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _num(v):
    try:
        return float(v) if v else None
    except (TypeError, ValueError):
        return None


# 2026-12-25 (OMW): rows decided on or after CSV_CLOSE_FROM were appended by extend_runup_study.py, whose eve_price is
# the eve-date close from Polygon's split-adjusted daily bars (no dividend adjustment), the same convention as the
# saved closes. On all 156 such rows that also have a saved close, the two agree within 0.5% (153 FMP, 3 Polygon).
# Where no saved close exists (the newest decisions, not yet in the saved series), that row's own eve_price is used
# and named. The 2020-2025 research rows' eve_price is dividend-adjusted and is never used.
CSV_CLOSE_FROM = "2026-02-22"
PRICE_SOURCE_CSV = ("eve_price in pdufa_runup_bifrost_v2.csv (Polygon split-adjusted daily close, written by "
                    "extend_runup_study.py)")


def _fmp_held(t, day):
    global _HOLD
    if _HOLD is None:
        h = _load(HOLDF)
        _HOLD = {k.upper(): v for k, v in h.items() if isinstance(v, dict)} if isinstance(h, dict) else {}
    spec = _HOLD.get(t.upper())
    return bool(spec and day < str(spec.get("before") or ""))


def saved_close_src(t, day):
    """(close, source) from the saved split-adjusted series, or (None, None)."""
    global _PX, _CH, _POL
    if _PX is None:
        _PX = _load(PXF)
    if not _fmp_held(t, day):
        v = _num((_PX.get(t) or {}).get(day))
        if v:
            return v, PRICE_SOURCE
        if _CH is None:
            _CH = _load(CHF)
        v = _num((_CH.get(t) or {}).get(day))
        if v:
            return v, PRICE_SOURCE_CHART
    if _POL is None:
        _POL = _load(POLF)
    s = _POL.get(t)
    if s:
        v = _num(dict(s).get(day) if isinstance(s, list) else s.get(day))
        if v:
            return v, PRICE_SOURCE_POLYGON
    return None, None


def saved_close(t, day):
    """The saved split-adjusted close for t on day, or None."""
    return saved_close_src(t, day)[0]


def measure(row, co, sec_title=""):
    """Record for one study row. `co` is the compact cache entry (or None)."""
    t, eve = row["ticker"].upper(), row["eve_date"]
    rec = {"shares": None, "shares_asof": None, "classes": None, "form": None, "accession": None, "eve_date": eve,
           "eve_price": None, "price_source": None, "mcap": None, "tier": None, "status": "unmeasured", "reason": ""}
    price, src = saved_close_src(t, eve)
    if not price and str(row.get("pdufa_date") or "") >= CSV_CLOSE_FROM:
        price, src = _num(row.get("eve_price")), PRICE_SOURCE_CSV
    price = price or 0.0
    rec["eve_price"] = price or None
    rec["price_source"] = src if price else None

    def un(reason):
        rec["reason"] = reason
        return rec
    if foreign_ticker(t):
        return un("foreign filer / ADR")
    if co is None:
        return un("no CIK" if not sec_title else "no SEC data cached")
    if co.get("missing"):
        return un("no SEC companyfacts")
    if not names_match(row.get("company", ""), sec_title, co.get("name", "")):
        return un("ticker/CIK name mismatch")
    if not eve:
        return un("no eve date")
    if not price:
        return un("no as-traded close on file")
    groups = _groups(co)
    cands = sorted({end for (_, end) in groups if end <= eve}, reverse=True)
    if not cands:
        return un("no count on or before eve")
    end = cands[0]
    rec["shares_asof"] = end
    if (_d(eve) - _d(end)).days > STALE_DAYS:
        return un("stale count")
    totals = {}
    for (accn, e), ents in groups.items():
        if e == end:
            totals[accn] = (_total(ents), ents)
    if len({v[0][0] for v in totals.values()}) > 1 or any(v[0][2] for v in totals.values()):
        prob = next((v[0][2] for v in totals.values() if v[0][2]), "conflicting counts")
        return un(prob)
    accn = sorted(totals, key=lambda a: (totals[a][1][0].get("filed", ""), a))[0]   # the original filing
    (n, classes, _), ents = totals[accn]
    form = ents[0].get("form", "")
    rec.update(shares=n, classes=classes, form=form, accession=accn)
    if form in FOREIGN_FORMS:
        return un("foreign filer / ADR")
    filed0 = ents[0].get("filed", "") or end
    has_count = {a for (a, _) in groups}
    for a, f, filed in co.get("filings", []):
        if f in PERIODIC and filed0 < filed <= eve and a not in has_count:
            return un("later filing has no count")
    sp = _split_after(co, end, accn)
    if not sp:
        s = _series(co)
        for (e0, n0, _), (e1, n1, _) in zip(s, s[1:]):
            if e1 > eve and n0 and (n1 / n0 > SPLIT_JUMP or n1 / n0 < 1 / SPLIT_JUMP):
                sp = f"count {n0:,} ({e0}) -> {n1:,} ({e1}) after the eve"
                break
    if sp:
        rec["split_evidence"] = sp
        return un("possible split")
    rec["mcap"] = round(n * price)
    rec["tier"] = tier_label(rec["mcap"])
    rec["status"] = "measured"
    # 2026-12-25 (red team on 918): a size within 5% of a tier line is stated as such (records only).
    for b, lo, hi in ((50e6, "Nano", "Micro"), (300e6, "Micro", "Small"), (2e9, "Small", "Mid"), (10e9, "Mid", "Large")):
        if abs(rec["mcap"] - b) / b <= 0.05:
            amt = f"${b / 1e9:g}B" if b >= 1e9 else f"${b / 1e6:g}M"
            rec["tier_note"] = (f"within 5% of the {amt} line between {lo} and {hi}; a small change in the share count "
                                f"or the close would put it in the other tier")
    return rec


# ---------------------------------------------------------------------------------------------------------- inputs
def load_cik():
    m = {}
    for v in json.load(open(CIKF, encoding="utf-8")).values():
        m.setdefault(str(v["ticker"]).upper(), (int(v["cik_str"]), v.get("title", "")))
    return m


def load_cache():
    if os.path.exists(CACHEF):
        return json.load(open(CACHEF, encoding="utf-8"))
    return {}


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": SEC_UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch(rows, cikmap, cache, today, budget=240.0, max_fail_run=5):
    """Read companyfacts for each needed CIK whose cache is missing or behind its latest eve date.

    A slow or failing SEC must not hold up the rebuild: the reads stop once `budget` seconds have passed, or after
    `max_fail_run` failures in a row, and whatever was read is kept. The companies not reached are read on the next
    run, since their cache entries are still missing or old."""
    t0 = time.monotonic()
    fail_run = 0
    need = defaultdict(str)
    for r in rows:
        t = r["ticker"].upper()
        if t in cikmap and not foreign_ticker(t):
            need[cikmap[t][0]] = max(need[cikmap[t][0]], r["eve_date"])
    read = failed = 0
    stopped = ""
    for cik, last_eve in sorted(need.items()):
        k = str(cik)
        c = cache.get(k)
        if c and c.get("fetched"):
            latest = max((e.get("end", "") for e in c.get("shares", [])), default="")
            if latest >= last_eve or (today - _d(c["fetched"])).days < REFETCH_DAYS:
                continue
        if time.monotonic() - t0 > budget:
            stopped = f"time budget of {budget:.0f}s used"
            break
        if fail_run >= max_fail_run:
            stopped = f"{fail_run} failures in a row"
            break
        time.sleep(0.17)   # SEC fair access: under 6 requests a second
        try:
            facts = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
            cache[k] = extract(facts)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[k] = {"missing": True, "name": "", "shares": [], "splits": [], "filings": []}
            else:
                failed += 1
                fail_run += 1
                print(f"::warning::SEC companyfacts CIK {cik}: HTTP {e.code}; keeping the cached entry")
                continue
        except Exception as e:  # noqa: BLE001
            failed += 1
            fail_run += 1
            print(f"::warning::SEC companyfacts CIK {cik}: {e.__class__.__name__}; keeping the cached entry")
            continue
        fail_run = 0
        cache[k]["fetched"] = today.isoformat()
        read += 1
    if stopped:
        print(f"::warning::SEC reads stopped early ({stopped}); the rest are read on the next run")
    print(f"fetched {read} companyfacts, {failed} failed, {len(need)} companies needed")
    return cache


def is_num(s):
    try:
        float(s)
        return True
    except (TypeError, ValueError):
        return False


# ------------------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--write-csv", action="store_true")
    ap.add_argument("--fetch", action="store_true", help="read SEC companyfacts (CI)")
    ap.add_argument("--budget", type=float, default=240.0, help="seconds of SEC reads per run (default 240)")
    ap.add_argument("--inspect", metavar="TICKER", help="print the cached share counts for one ticker")
    a = ap.parse_args(argv)

    with open(CSVF, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    cikmap = load_cik()
    cache = load_cache()
    today = dt.date.today()
    if a.fetch:
        cache = fetch(rows, cikmap, cache, today, budget=a.budget)
        save_json(CACHEF, cache)
    if a.inspect:
        t = a.inspect.upper()
        cik, title = cikmap.get(t, (None, ""))
        co = cache.get(str(cik)) if cik else None
        print(f"{t} CIK {cik} {title!r} cached={co is not None}")
        for e in (co or {}).get("shares", []):
            print("  ", e)
        for s in (co or {}).get("splits", []):
            print("   split fact", s)
        return 0

    out, reasons, changes, fmp_diff = {}, Counter(), Counter(), []
    for r in rows:
        t = r["ticker"].upper()
        cik, title = cikmap.get(t, (None, ""))
        co = cache.get(str(cik)) if cik else None
        rec = measure(r, co, title)
        if cik:
            rec["cik"] = cik
        out[f"{t}|{r['pdufa_date']}"] = rec
        reasons[rec["reason"] or "measured"] += 1
        old_tier, new_tier = r.get("mcap_tier", ""), rec["tier"] or ""
        if is_num(r.get("mcap")):
            if new_tier and tier_label(float(r["mcap"])) != new_tier:
                fmp_diff.append(f"{t} {r['pdufa_date']}: FMP {tier_label(float(r['mcap']))} vs SEC {new_tier}")
            continue
        if old_tier != new_tier:
            changes[f"{old_tier or '(none)'} -> {new_tier or '(none)'}"] += 1
        if a.write_csv:
            if rec["status"] == "measured":
                r["mcap"], r["mcap_tier"] = str(rec["mcap"]), new_tier
            else:
                r["mcap"], r["mcap_tier"] = "", ""

    save_json(OUTF, out)
    n_meas = reasons.get("measured", 0)
    print(f"{len(rows)} rows: {n_meas} measured, {len(rows) - n_meas} unmeasured")
    for k, v in reasons.most_common():
        if k != "measured":
            print(f"  unmeasured {v:4d}  {k}")
    print("tier changes (rows not already numeric from FMP):")
    for k, v in changes.most_common():
        print(f"  {v:4d}  {k}")
    if fmp_diff:
        print(f"{len(fmp_diff)} FMP-numeric rows where the SEC tier differs (not overwritten):")
        for x in fmp_diff:
            print("  " + x)
    if a.write_csv:
        tmp = CSVF + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)   # default CRLF, as the file is written elsewhere
            w.writeheader()
            w.writerows(rows)
        os.replace(tmp, CSVF)
        print(f"wrote {os.path.basename(CSVF)}")
    else:
        print("dry run: CSV unchanged (use --write-csv)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

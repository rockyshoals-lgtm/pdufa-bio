# -*- coding: utf-8 -*-
"""build_sponsor_cash.py -- each open PDUFA event page shows the sponsor's cash as its latest SEC filing tags it (2026-12-06).

Facts only, read from the SEC's XBRL company facts (data.sec.gov/api/xbrl/companyfacts), never from a data vendor:

  * cash and cash equivalents (us-gaap CashAndCashEquivalentsAtCarryingValue) at the period end of the sponsor's latest
    10-Q or 10-K, and short-term investments tagged in the SAME filing at the SAME date (the first of ShortTermInvestments,
    MarketableSecuritiesCurrent and the other current-investment concepts in STI below; never two of them added, since
    one can contain another);
  * operating cash flow (NetCashProvidedByUsedInOperatingActivities) for the single quarter that ends on that date: as
    reported when the filing tags a three-month figure, otherwise the filing's year-to-date figure minus the previous
    filing's year-to-date figure from the same fiscal-year start (both named and linked). A year-to-date figure is never
    shown as a quarter, and a quarter is never compared with a year-to-date figure;
  * the filing's own cash-plus-short-term-investments total (CashCashEquivalentsAndShortTermInvestments) when it tags one.

No quarters-of-cash division: the SEC data showed sponsors tagging investments under many names (uniQure's
$570 million and Vanda's $79 million under none of the usual ones), so any total we built could leave money out.
The rules are on /methodology#sponsor-cash.

Every figure carries its form, period end and a link to its filing. Anything that does not fit these rules is left out
rather than estimated; a sponsor that files no 10-Q/10-K in us-gaap XBRL (most non-US companies) shows no block, and a
period end more than 200 days before today is too old to show.

    python build_sponsor_cash.py --fetch     (CI; reads SEC with SEC_USER_AGENT and writes _sponsor_cash.json)
    python build_sponsor_cash.py             (writes the marker blocks on the event pages from _sponsor_cash.json)

The fetch is advisory in the rebuild: if SEC cannot be read, the last cache stays and the render shows what it holds,
each figure dated. tests/test_sponsor_cash.py recomputes the blocks and self-tests the arithmetic.
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CACHE = os.path.join(HERE, "_sponsor_cash.json")
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402

B, E = "<!--CASH:B-->", "<!--CASH:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
KF = '<h2>Key facts</h2><div class="card">'
FORMS = ("10-Q", "10-K")
CASH = "CashAndCashEquivalentsAtCarryingValue"
STI = [("ShortTermInvestments", "Short-term investments"),
       ("MarketableSecuritiesCurrent", "Marketable securities, current"),
       ("AvailableForSaleSecuritiesDebtSecuritiesCurrent", "Available-for-sale debt securities, current"),
       ("DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent", "Available-for-sale debt securities, current"),
       ("AvailableForSaleSecuritiesCurrent", "Available-for-sale securities, current"),
       ("HeldToMaturitySecuritiesCurrent", "Held-to-maturity securities, current"),
       ("DebtSecuritiesCurrent", "Debt securities, current"),
       ("OtherShortTermInvestments", "Other short-term investments")]
TOTAL = "CashCashEquivalentsAndShortTermInvestments"
OCF = "NetCashProvidedByUsedInOperatingActivities"
MAX_AGE_DAYS = 200
QUARTER_DAYS = (80, 100)
SEC_UA = os.environ.get("SEC_USER_AGENT", "").strip() or "pdufa.bio research support@pdufa.bio"
MONTHS = U.MONTHS
EXPLAIN = "--explain" in sys.argv


# ---------------------------------------------------------------------------------------------------------- compute
def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


def _usd(facts, concept):
    try:
        rows = facts["facts"]["us-gaap"][concept]["units"]["USD"]
    except (KeyError, TypeError):
        return []
    return [r for r in rows if r.get("form") in FORMS and isinstance(r.get("val"), (int, float))
            and re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("end", ""))) and r.get("accn")]


def _original(rows, **match):
    """The earliest-filed fact matching every key=value: the filing that first reported it, not a later comparative."""
    hits = [r for r in rows if all(str(r.get(k)) == str(v) for k, v in match.items())]
    return min(hits, key=lambda r: (r.get("filed", ""), r["accn"])) if hits else None


def _ref(r):
    return {"accn": r["accn"], "form": r["form"], "filed": r.get("filed", "")}


def compute(facts):
    """The cash record for one company's companyfacts JSON, or None. Pure: tests/test_sponsor_cash.py drives it."""
    cash_rows = _usd(facts, CASH)
    if not cash_rows:
        return None
    end = max(r["end"] for r in cash_rows)
    cash = _original(cash_rows, end=end)
    accn = cash["accn"]
    rec = {"cik": str(facts.get("cik", "")), "entity": facts.get("entityName", ""), "end": end,
           "cash": cash["val"], "filing": _ref(cash)}
    for concept, label in STI:
        s = _original(_usd(facts, concept), end=end, accn=accn)
        if s and "start" not in s:
            rec["sti"], rec["sti_label"], rec["sti_concept"] = s["val"], label, concept
            break
    t = _original(_usd(facts, TOTAL), end=end, accn=accn)
    if t and "start" not in t:
        rec["total"] = t["val"]
    ocf_rows = [r for r in _usd(facts, OCF) if r.get("start")]
    cur = [r for r in ocf_rows if r["end"] == end and r["accn"] == accn]
    q = next((r for r in cur if QUARTER_DAYS[0] <= (_d(r["end"]) - _d(r["start"])).days <= QUARTER_DAYS[1]), None)
    if q:
        rec["ocf"] = {"val": q["val"], "start": q["start"], "end": end, "how": "reported"}
    else:
        ytd = [r for r in cur if (_d(r["end"]) - _d(r["start"])).days > QUARTER_DAYS[1]]
        if len(ytd) == 1:
            y = ytd[0]
            prior = [r for r in ocf_rows if r["start"] == y["start"]
                     and QUARTER_DAYS[0] <= (_d(end) - _d(r["end"])).days <= QUARTER_DAYS[1]]
            prior_ends = {r["end"] for r in prior}
            if len(prior_ends) == 1:
                p = _original(prior, end=prior_ends.pop(), start=y["start"])
                if p["accn"] != accn:
                    rec["ocf"] = {"val": y["val"] - p["val"], "start": p["end"], "end": end, "how": "derived",
                                  "ytd": {"val": y["val"], "start": y["start"], "end": end, **_ref(y)},
                                  "prior": {"val": p["val"], "start": p["start"], "end": p["end"], **_ref(p)}}
    return rec


# ------------------------------------------------------------------------------------------------------------ fetch
def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": SEC_UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def open_tickers():
    recs = U.records(U.load_rows(), U.eastern_today())
    return sorted({x["ticker"].upper() for x in recs if x["event"] == "PDUFA goal date" and x["ticker"]})


def fetch():
    tickers = open_tickers()
    try:
        table = _get("https://www.sec.gov/files/company_tickers.json")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::SEC ticker table unreadable ({e}); keeping the last _sponsor_cash.json")
        return 0
    cik = {}
    for row in table.values():
        cik.setdefault(str(row.get("ticker", "")).upper(), int(row["cik_str"]))
    old = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {"companies": {}}
    out, read, failed = {}, 0, []
    for t in tickers:
        if t not in cik:
            continue
        time.sleep(0.25)   # SEC fair access: well under 10 requests a second
        try:
            facts = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[t]:010d}.json")
        except Exception as e:  # noqa: BLE001
            failed.append(f"{t} ({e.__class__.__name__})")
            if t in old.get("companies", {}):
                out[t] = old["companies"][t]   # last good read, still dated by its own filing
            continue
        read += 1
        rec = compute(facts)
        if EXPLAIN and rec and "sti" not in rec:
            us = facts.get("facts", {}).get("us-gaap", {})
            cand = sorted(c for c, v in us.items() if re.search(r"Invest|Securit|Marketable|Deposit", c)
                          and not re.search(r"Noncurrent|Income|Gain|Loss|Proceeds|Payments|Purchase|Sale[s]?Of", c)
                          and any(r.get("accn") == rec["filing"]["accn"] and r.get("end") == rec["end"]
                                  and "start" not in r for r in v.get("units", {}).get("USD", [])))
            print(f"  explain {t}: no investment line found; same-filing instant concepts: {cand}")
        if rec:
            rec["fetched"] = U.eastern_today().isoformat()
            out[t] = rec
    body = {"source": "SEC XBRL company facts (data.sec.gov/api/xbrl/companyfacts)", "companies": out}
    io.open(CACHE, "w", encoding="utf-8", newline="\n").write(json.dumps(body, indent=1, sort_keys=True) + "\n")
    print(f"SEC cash: {sum(t in cik for t in tickers)} of {len(tickers)} open-PDUFA sponsor(s) have a CIK; read {read}; "
          f"{len(out)} with figures; no CIK: {', '.join(t for t in tickers if t not in cik) or 'none'}"
          + (f"; unreadable: {', '.join(failed)}" if failed else ""))
    for t, r in sorted(out.items()):
        o = r.get("ocf") or {}
        print(f"  {t:6} end {r['end']} {r['filing']['form']} cash {r['cash']:>16,} sti {r.get('sti', 0):>16,} "
              f"total {r.get('total', 0):>16,} ocf {o.get('val', 0):>16,} {o.get('how', '-')}")
    return len(out)


# ----------------------------------------------------------------------------------------------------------- render
def money(v):
    a = abs(v)
    if a >= 1e9:
        return f"${a / 1e9:,.2f} billion"
    if a >= 1e6:
        return f"${a / 1e6:,.1f} million"
    return f"${a:,.0f}"


def day(s):
    d = _d(s)
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def filing_url(cik, accn):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace('-', '')}/{accn}-index.htm"


def esc(s):
    return html.escape(str(s), quote=True)


def flink(cik, f):
    return (f'<a href="{esc(filing_url(cik, f["accn"]))}" rel="noopener">{esc(f["form"])} filed '
            f'{esc(day(f["filed"]))}</a>')


def showable(rec, today):
    return bool(rec) and (today - _d(rec["end"])).days <= MAX_AGE_DAYS and rec.get("cik", "").isdigit()


def block(company, rec):
    cik, end = rec["cik"], rec["end"]
    kv = [("Cash and cash equivalents", f"{money(rec['cash'])} at {day(end)}")]
    if "sti" in rec:
        kv.append((rec["sti_label"], f"{money(rec['sti'])} at {day(end)}"))
    if "total" in rec:
        kv.append(("Cash, cash equivalents and short-term investments (the filing's total)",
                   f"{money(rec['total'])} at {day(end)}"))
    o = rec.get("ocf")
    if o:
        verb = "Cash used in operations" if o["val"] < 0 else "Cash provided by operations"
        how = ("as reported" if o["how"] == "reported" else
               f"{flink(cik, o['ytd'])} year to date less {flink(cik, o['prior'])} year to date")
        kv.append((f"{verb}, quarter ended {day(o['end'])}", f"{money(o['val'])} ({how})"))
    rows = "".join(f'<div class="kv"><span>{esc(k)}</span><b>{v if "<a " in v else esc(v)}</b></div>' for k, v in kv)
    return (f'{B}<p class="sub" style="margin-top:14px"><b>Cash in {esc(company)}&rsquo;s latest SEC filing</b> '
            f'({flink(cik, rec["filing"])}, period ended {esc(day(end))}), as the company tagged it in its XBRL '
            f'filing data. Investments the filing lists under other names, or as long-term, are not shown; its balance '
            f'sheet has them all (<a href="/methodology#sponsor-cash">how we read these</a>).</p><div class="card">{rows}</div>{E}')


def load_cache():
    if not os.path.exists(CACHE):
        return {}
    return json.load(io.open(CACHE, encoding="utf-8")).get("companies", {})


def wanted(today=None):
    """{event page file: (company, record)} for every open PDUFA page whose sponsor has a showable record."""
    today = today or U.eastern_today()
    cache = load_cache()
    want = {}
    for x in U.records(U.load_rows(), today):
        if x["event"] != "PDUFA goal date":
            continue
        rec = cache.get(x["ticker"].upper())
        p = x["pdufa_bio_page"].replace(U.BASE, "")
        f = os.path.join(SITE, p.strip("/"), "index.html") if p.startswith("/pdufa/") and ".." not in p else ""
        if f and os.path.exists(f) and f not in want and showable(rec, today):
            want[f] = (x["company"], rec)
    return want


def render(dry=False):
    want = wanted()
    placed = changed = 0
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and f not in want:
            continue
        base = STRIP.sub("", doc)
        new = base
        i = base.find(KF)
        if f in want and i >= 0:
            j = base.find("</div></div>", i)
            inner = base[i + len(KF):j + 6]
            if j > 0 and "<div" not in inner.replace('<div class="kv">', ""):
                k = j + len("</div></div>")
                new = base[:k] + block(*want[f]) + base[k:]
                placed += 1
        if new != doc:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)
    print(f"SEC cash: {placed} of {len(want)} event page(s) with a showable record carry it; {changed} file(s) changed")
    return placed, len(want)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    else:
        render("--dry-run" in sys.argv)

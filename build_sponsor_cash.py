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
No total and no quarters-of-cash division: the SEC data showed sponsors tagging investments under many names (uniQure's
$570 million under none of the us-gaap current-investment concepts), so any total we built could leave money out; and the "cash and short-term investments" totals some filings tag
(Agios $907 million, Praxis $1.3 billion) are rounded narrative figures that can include long-term holdings.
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
       ("DebtSecuritiesCurrent", "Debt securities, current"),
       ("AvailableForSaleSecuritiesDebtSecuritiesCurrent", "Available-for-sale debt securities, current"),
       ("DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent", "Available-for-sale debt securities, current"),
       ("AvailableForSaleSecuritiesCurrent", "Available-for-sale securities, current"),
       ("HeldToMaturitySecuritiesCurrent", "Held-to-maturity securities, current"),
       ("OtherShortTermInvestments", "Other short-term investments")]
OCF = "NetCashProvidedByUsedInOperatingActivities"
MAX_AGE_DAYS = 200
QUARTER_DAYS = (80, 100)
SEC_UA = os.environ.get("SEC_USER_AGENT", "").strip() or "pdufa.bio research support@pdufa.bio"
MONTHS = U.MONTHS
EXPLAIN = "--explain" in sys.argv


# ---------------------------------------------------------------------------------------------------------- compute
def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _all(facts, concept):
    """Every USD fact for a concept, amendments included, with well-formed dates."""
    try:
        rows = facts["facts"]["us-gaap"][concept]["units"]["USD"]
    except (KeyError, TypeError, AttributeError):
        return []
    return [r for r in rows if isinstance(r, dict) and isinstance(r.get("val"), (int, float)) and r.get("accn")
            and DATE.match(str(r.get("end", ""))) and DATE.match(str(r.get("filed", "")))
            and ("start" not in r or DATE.match(str(r.get("start", ""))))]


def _usd(facts, concept):
    return [r for r in _all(facts, concept) if r.get("form") in FORMS]


def _original(rows, **match):
    """The earliest-filed fact matching every key=value: the filing that first reported it, not a later comparative."""
    hits = [r for r in rows if all(str(r.get(k)) == str(v) for k, v in match.items())]
    return min(hits, key=lambda r: (r.get("filed", ""), r["accn"])) if hits else None


def _clean(facts, concept, r):
    """True when no filing (amendments and later comparatives included) gives this concept a different value for the
    same period: a restated, recast or doubly tagged figure is left out rather than guessed between."""
    return all(o["val"] == r["val"] for o in _all(facts, concept)
               if o["end"] == r["end"] and o.get("start") == r.get("start"))


def _ref(r):
    return {"accn": r["accn"], "form": r["form"], "filed": r["filed"]}


def latest_filing(facts):
    """(accn, filed) of the newest 10-Q/10-K that tags any us-gaap USD fact, or None."""
    best = None
    for concept in (facts.get("facts", {}).get("us-gaap") or {}):
        for r in _usd(facts, concept):
            k = (r["filed"], r["accn"])
            best = k if best is None or k > best else best
    return best


def compute(facts, today=None):
    """The cash record for one company's companyfacts JSON, or None. Pure: tests/test_sponsor_cash.py drives it.

    The filing is the company's newest 10-Q/10-K; its period end is the latest end of that filing's operating cash flow
    (a duration fact, so never a 'cash as of the filing date' note); the cash fact must come from that filing at that
    end, filed on or after it and not in the future. Otherwise nothing."""
    today = today or U.eastern_today()
    lf = latest_filing(facts)
    if not lf:
        return None
    filed, accn = lf
    ocf_rows = [r for r in _usd(facts, OCF) if r.get("start")]
    cur_all = [r for r in ocf_rows if r["accn"] == accn]
    if not cur_all:
        return None
    end = max(r["end"] for r in cur_all)
    if not (end <= filed <= today.isoformat()):
        return None
    cash = _original(_usd(facts, CASH), end=end, accn=accn)
    if not cash or "start" in cash or not _clean(facts, CASH, cash):
        return None
    rec = {"cik": str(facts.get("cik", "")), "entity": facts.get("entityName", ""), "end": end,
           "cash": cash["val"], "filing": _ref(cash)}
    for concept, label in STI:
        s = _original(_usd(facts, concept), end=end, accn=accn)
        if s and "start" not in s:
            if _clean(facts, concept, s):
                rec["sti"], rec["sti_label"], rec["sti_concept"] = s["val"], label, concept
            break
    cur = [r for r in cur_all if r["end"] == end]
    q = [r for r in cur if QUARTER_DAYS[0] <= (_d(r["end"]) - _d(r["start"])).days <= QUARTER_DAYS[1]]
    if q:
        if len(q) == 1 and _clean(facts, OCF, q[0]):
            rec["ocf"] = {"val": q[0]["val"], "start": q[0]["start"], "end": end, "how": "reported"}
    else:
        ytd = [r for r in cur if (_d(r["end"]) - _d(r["start"])).days > QUARTER_DAYS[1]]
        if len(ytd) == 1 and _clean(facts, OCF, ytd[0]):
            y = ytd[0]
            prior = [r for r in ocf_rows if r["start"] == y["start"]
                     and QUARTER_DAYS[0] <= (_d(end) - _d(r["end"])).days <= QUARTER_DAYS[1]]
            prior_ends = {r["end"] for r in prior}
            if len(prior_ends) == 1:
                p = _original(prior, end=prior_ends.pop(), start=y["start"])
                if p["accn"] != accn and _clean(facts, OCF, p):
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
    old = {"companies": load_cache()}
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
        try:
            rec = compute(facts)
        except Exception as e:  # noqa: BLE001  one odd filing never stops the others
            failed.append(f"{t} (compute {e.__class__.__name__})")
            rec = None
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
    tmp = CACHE + ".tmp"   # write then rename: a timeout mid-write never leaves a half file for the render
    io.open(tmp, "w", encoding="utf-8", newline="\n").write(json.dumps(body, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, CACHE)
    print(f"SEC cash: {sum(t in cik for t in tickers)} of {len(tickers)} open-PDUFA sponsor(s) have a CIK; read {read}; "
          f"{len(out)} with figures; no CIK: {', '.join(t for t in tickers if t not in cik) or 'none'}"
          + (f"; unreadable: {', '.join(failed)}" if failed else ""))
    for t, r in sorted(out.items()):
        o = r.get("ocf") or {}
        print(f"  {t:6} end {r['end']} {r['filing']['form']} cash {r['cash']:>16,} sti {r.get('sti', 0):>16,} "
              f"ocf {o.get('val', 0):>16,} {o.get('how', '-')}")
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
    try:
        age = (today - _d(rec["end"])).days
        return 0 <= age <= MAX_AGE_DAYS and str(rec.get("cik", "")).isdigit() and isinstance(rec["cash"], (int, float))
    except (TypeError, KeyError, ValueError):
        return False


def span(start, end):
    """'nine months to September 30, 2026' for a year-to-date period."""
    n = round((_d(end) - _d(start)).days / 30.44)
    words = {3: "three", 6: "six", 9: "nine", 12: "twelve"}
    return f"{words.get(n, str(n))} months to {day(end)}"


def flow(v):
    return ("cash used " if v < 0 else "cash provided ") + money(v)


def block(company, rec):
    cik, end = rec["cik"], rec["end"]
    kv = [("Cash and cash equivalents", f"{money(rec['cash'])} at {day(end)}")]
    if "sti" in rec:
        kv.append((rec["sti_label"], f"{money(rec['sti'])} at {day(end)}"))
    o = rec.get("ocf")
    if o:
        verb = "Cash used in operations" if o["val"] < 0 else "Cash provided by operations"
        if o["how"] == "reported":
            how = "as reported for the quarter"
        else:
            y, p = o["ytd"], o["prior"]
            how = (f"{span(y['start'], y['end'])}, {flow(y['val'])} ({flink(cik, y)}), less "
                   f"{span(p['start'], p['end'])}, {flow(p['val'])} ({flink(cik, p)})")
        kv.append((f"{verb}, quarter ended {day(o['end'])}", f"{money(o['val'])}: {how}"))
    rows = "".join(f'<div class="kv"><span>{esc(k)}</span><b>{v if "<a " in v else esc(v)}</b></div>' for k, v in kv)
    return (f'{B}<p class="sub" style="margin-top:14px"><b>Cash in {esc(company)}&rsquo;s SEC filing for the period ended {esc(day(end))}</b> '
            f'({flink(cik, rec["filing"])}), as the company tagged it in its XBRL '
            f'filing data. Investments the filing lists under other names, or as long-term, are not shown; its balance '
            f'sheet has them all (<a href="/methodology#sponsor-cash">how we read these</a>).</p><div class="card">{rows}</div>{E}')


def load_cache():
    try:
        c = json.load(io.open(CACHE, encoding="utf-8")).get("companies", {})
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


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
            if slot(io.open(f, encoding="utf-8", errors="replace").read()) is not None:
                want[f] = (x["company"], rec)
    return want


def slot(doc):
    """Index just after the Key facts card (a card of kv rows only), in doc without a cash block; None if no such card."""
    base = STRIP.sub("", doc)
    i = base.find(KF)
    if i < 0:
        return None
    j = base.find("</div></div>", i)
    if j < 0 or "<div" in base[i + len(KF):j + 6].replace('<div class="kv">', ""):
        return None
    return j + len("</div></div>")


def render(dry=False):
    want = wanted()
    placed = changed = 0
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and f not in want:
            continue
        base = STRIP.sub("", doc)
        new = base
        k = slot(base)
        if f in want and k is not None:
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

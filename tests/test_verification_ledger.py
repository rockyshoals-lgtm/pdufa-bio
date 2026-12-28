# -*- coding: utf-8 -*-
"""/verified (build_verification_ledger.py) recounted from _date_checks.json and the dataset with its own code.

  1. The day table, the verdict totals and the lede match the ledger's check records (latest entries plus the
     "prior" entries some rows keep).
  2. Every open PDUFA goal date and company-guided readout is listed once, with its own latest check day, result
     and source link, and the CSV says the same.
  3. No note text leaks: a ledger note or a sweep reason quotes documents a person has not read yet, so none of it
     may reach the page or the CSV. Only the verdict, the day and the source link are published.
  4. Every on-site link resolves to a built page; every source link is the ledger's own URL.

    python tests/test_verification_ledger.py
"""
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "verified", "index.html")
CSV = os.path.join(SITE, "verified", "pdufa-verification-ledger.csv")
LEDGER = os.path.join(HERE, "_date_checks.json")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
VERDICTS = ["CONFIRMED", "FIXED", "RESOLVED", "HELD", "STOPPED"]
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]


def _doc():
    return io.open(PAGE, encoding="utf-8").read()


def _text(d=None):
    d = d or _doc()
    d = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", d)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", d)))


def _pretty(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MON[d.month]} {d.day}, {d.year}"


def _ledger():
    return json.load(io.open(LEDGER, encoding="utf-8"))


def _records(checks):
    out = []
    for e in checks.values():
        out.append(e)
        if isinstance(e.get("prior"), dict) and e["prior"].get("checked"):
            out.append(e["prior"])
    return out


def _page_day():
    m = re.search(r"Updated (\w+) (\d+), (\d{4})\.", _text())
    assert m, "the lede must state the day it was built"
    return dt.date(int(m.group(3)), MON.index(m.group(1)), int(m.group(2)))


def _open(today):
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    out = []
    for r in rows:     # the re-check's own rule (recheck_upcoming_dates.open_rows), written out again here
        if r.get("type") == "PDUFA" and r.get("st") in ("Upcoming", "Under review"):
            out.append(r)
        elif r.get("type") == "Readout" and r.get("st") == "Guided" and r.get("d", "") >= today.isoformat():
            out.append(r)
    return out


def _csv():
    with io.open(CSV, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_day_table_and_totals_match_ledger():
    recs = _records(_ledger()["checks"])
    t = _text()
    days = {}
    for e in recs:
        days.setdefault(e["checked"], []).append(e)
    for d, es in days.items():
        cells = [len(es)] + [sum(1 for e in es if e["verdict"] == v) for v in VERDICTS] + \
                [sum(1 for e in es if str(e.get("by") or "").startswith("auto re-check")) ]
        assert f"{_pretty(d)} " + " ".join(map(str, cells)) + " " in t, (d, cells)
    tot = [sum(1 for e in recs if e["verdict"] == v) for v in VERDICTS]
    script = sum(1 for e in recs if str(e.get("by") or "").startswith("auto re-check"))
    assert f"All days {len(recs)} " + " ".join(map(str, tot)) + f" {script} " in t
    assert (f"The ledger holds {len(recs)} check records from {_pretty(min(days))} to {_pretty(max(days))}: "
            f"{tot[0]} confirmed, {tot[1]} fixed, {tot[2]} resolved, {tot[3]} held and {tot[4]} stopped.") in t


def test_sweep_totals_match_ledger():
    sw = _ledger().get("sweep") or {}
    if not sw.get("last"):
        return
    t = _text()
    assert (f"Latest weekly sweep, {_pretty(sw['last'])}: the re-check script re-read {sw['read']} open dates "
            f"against their sources and confirmed {sw['confirmed']} . {sw['for_a_person']} rows") in t
    assert f"and {sw['left']} were left for the next sweep" in t


def test_every_open_row_listed_with_its_latest_check():
    today = _page_day()
    rows = _open(today)
    checks = _ledger()["checks"]
    t = _text()
    n_pd = sum(1 for r in rows if r["type"] == "PDUFA")
    assert f"Open PDUFA goal dates ({n_pd})" in t
    assert f"Open company-guided readouts ({len(rows) - n_pd})" in t
    chk = [r for r in rows if r["id"] in checks]
    n30 = sum(1 for r in chk if (today - dt.date.fromisoformat(checks[r["id"]]["checked"])).days <= 30)
    assert (f"{len(chk)} of the {len(rows)} open PDUFA goal dates and company-guided readouts on pdufa.bio have a "
            f"re-check on file, {n30} of them within the last 30 days.") in t
    c = _csv()
    assert sorted(x["row_id"] for x in c) == sorted(r["id"] for r in rows), "the CSV must list every open row once"
    for x in c:
        e = checks.get(x["row_id"])
        if e is None:
            assert x["last_checked"] == "" and x["result"] == "not yet re-checked" and x["source_url"] == "", x
            continue
        assert x["last_checked"] == e["checked"], x["row_id"]
        assert x["result"].upper() == e["verdict"], x["row_id"]
        src = e.get("source") or ""
        assert x["source_url"] == (src if src.startswith(("http://", "https://")) else ""), x["row_id"]
    # the HTML table carries one row per open row (header rows aside)
    d = _doc()
    blk = d[d.index("Open PDUFA goal dates"):d.index("Download (CSV")]
    assert blk.count("<tr><td>") == len(rows)


def test_no_note_or_reason_text_published():
    led = _ledger()
    texts = []
    for e in led["checks"].values():
        texts.append(e.get("note") or "")
        if isinstance(e.get("prior"), dict):
            texts.append(e["prior"].get("note") or "")
    texts += [h.get("why") or "" for h in (led.get("sweep") or {}).get("held") or [] if isinstance(h, dict)]
    page = _text()
    raw_csv = re.sub(r"\s+", " ", io.open(CSV, encoding="utf-8").read())
    n = 0
    for s in texts:
        s = re.sub(r"\s+", " ", re.sub(r"https?://\S+", " ", s)).strip()   # a source URL may be published
        if len(s) < 40:
            continue
        for i in (0, len(s) // 2 - 20, len(s) - 40):
            chunk = s[i:i + 40]
            assert chunk not in page, f"note text on the page: {chunk!r}"
            assert chunk not in raw_csv, f"note text in the CSV: {chunk!r}"
        n += 1
    assert n > 100, "the leak check must actually test the notes"


def test_every_link_resolves():
    d = _doc()
    try:
        red = {r["source"]: r["destination"] for r in json.load(io.open(os.path.join(SITE, "vercel.json"),
                                                                        encoding="utf-8")).get("redirects", [])}
    except (OSError, ValueError):
        red = {}
    sources = {e.get("source") for e in _ledger()["checks"].values()}
    blk = d[d.index("<!--VLEDGER:BEGIN-->"):d.index("<!--VLEDGER:END-->")]
    for href in set(re.findall(r'href="([^"]+)"', blk)):
        h = html.unescape(href)
        if h.startswith("/"):
            path = h.split("#")[0].split("?")[0]
            assert path not in red, f"{h} goes through a redirect"
            if path.endswith(".csv"):
                assert os.path.isfile(os.path.join(SITE, path.lstrip("/"))), f"missing download {h}"
            else:
                assert os.path.isfile(os.path.join(SITE, path.strip("/"), "index.html")), f"dead link {h}"
        else:
            assert h.startswith(("http://", "https://")) and h in sources, f"source link not from the ledger: {h}"


def test_linked_from_corrections_coverage_methodology():
    for p in ("corrections", "coverage", "methodology"):
        f = os.path.join(SITE, p, "index.html")
        assert 'href="/verified"' in io.open(f, encoding="utf-8").read(), f"/{p} does not link /verified"


def test_csv_not_gitignored_and_no_advice_language():
    gi = io.open(os.path.join(HERE, ".gitignore"), encoding="utf-8").read()
    assert "!pdufa_site_src/verified/*.csv" in gi, "*.csv in .gitignore would keep the download out of git"
    t = _text(_doc().split("<footer")[0]).lower()
    for bad in ("will be approved", "likely to", "probability of approval", "we expect", "buy ", "sell "):
        assert bad not in t, bad
    assert "not a prediction about any application or trial" in t


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = []
    for t in tests:
        try:
            t()
        except (AssertionError, OSError, ValueError) as e:
            fails.append(f"{t.__name__}: {str(e)[:300]}")
    if fails:
        print(f"FAIL test_verification_ledger: {len(fails)} problem(s); fix: python build_verification_ledger.py")
        for f in fails:
            print("  " + f)
        return 1
    print(f"PASS test_verification_ledger: {len(tests)} checks, /verified recounted from _date_checks.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

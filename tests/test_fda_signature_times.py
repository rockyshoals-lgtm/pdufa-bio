# -*- coding: utf-8 -*-
"""CI guard: /research/fda-letter-signing-times (build_fda_signature_times.py) counts the FDA's e-signature stamps rightly.

  * Recounted here from the newest raw CRL corpus with this test's own parser: one row per Complete Response Letter
    (a record repeating another's date, type, application numbers and text counted once), the last stamp on the
    signature page, a stamp of exactly 12:00:00 AM or dated other than the letter left out, and letters the site
    has checked as corrected (an FDA action date in _crl_letter_findings.json other than the printed date) left out.
  * Every cell of the hour, weekday and year tables, the lede, the 4 PM / 5 PM / noon / Friday / weekend figures and
    the not-counted figures match the recount, on the page and in the CSV.
  * The time zone is stated (US Eastern, EDT or EST) and the "not a forecast" line is there.
  * Public-only rule: every per-letter row, and every letter the weekend sentence names, links a decision page of
    this site that carries that same FDA letter; no company name from the corpus appears in a row.
  * No em or en dash in the page's own text.

PLANT=1 drops one stamped letter from the recount and must FAIL; PLANT=2 reads the stamps one hour later (as if
they were Central time) and must FAIL.

    python tests/test_fda_signature_times.py      (fix: python build_fda_signature_times.py)
"""
import collections
import csv
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys
from urllib.parse import unquote

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
ROOT = os.path.join(SITE, "research", "fda-letter-signing-times")
PAGE = os.path.join(ROOT, "index.html")
CSV = os.path.join(ROOT, "data", "fda-letter-signing-times.csv")
PLANT = os.environ.get("PLANT", "")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)


def newest():
    fs = [f for f in glob.glob(os.path.join(HERE, "CRL_corpus_openFDA_*.json"))
          if re.search(r"_\d{4}-\d{2}-\d{2}\.json$", f)]
    return max(fs, key=lambda f: f[-15:-5])


def recount():
    raw = json.load(io.open(newest(), encoding="utf-8"))
    recs = raw["results"]
    try:
        act = {x["file_name"]: x["fda_action_date"] for x in
               json.load(io.open(os.path.join(HERE, "_crl_letter_findings.json"), encoding="utf-8"))["letters"]
               if x.get("fda_action_date")}
    except FileNotFoundError:
        act = {}
    seen, kept, n_cr = set(), [], 0
    out = collections.Counter()
    for r in recs:
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})", str(r.get("letter_date") or ""))
        if not m:
            continue
        d = dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        text = " ".join(str(r.get("text") or "").split())
        key = (d, str(r.get("letter_type")), tuple(sorted(str(x).strip() for x in (r.get("application_number") or []))),
               text.lower())
        if key in seen:
            continue
        seen.add(key)
        if str(r.get("letter_type")) != "COMPLETE RESPONSE":
            continue
        n_cr += 1
        head = "manifestations of any and all electronic signatures for this electronic record"
        i = text.find(head)
        stamps = []
        if i >= 0:
            for mo, da, yr, hh, mi, ss, ap in re.findall(r"(\d\d)/(\d\d)/(\d{4}) (\d\d?):(\d\d):(\d\d) ?(AM|PM)", text[i:]):
                h = int(hh) % 12 + (12 if ap == "PM" else 0)
                stamps.append(dt.datetime(int(yr), int(mo), int(da), h, int(mi), int(ss)))
        if not stamps:
            out["no_time"] += 1
            continue
        t = max(stamps)
        if t.time() == dt.time(0, 0):
            out["midnight"] += 1
            continue
        if t.date() != d:
            out["other_date"] += 1
            continue
        fn = str(r.get("file_name") or "")
        if act.get(fn) and act[fn] != d.isoformat():
            out["corrected"] += 1
            continue
        if PLANT == "2":
            t = t + dt.timedelta(hours=1)
        kept.append({"t": t, "file": fn, "apps": ", ".join(r.get("application_number") or []),
                     "company": str(r.get("company_name") or "").strip()})
    if PLANT == "1":
        kept = kept[1:]
    return kept, n_cr, out, raw


def pc(k, n):
    x = 100.0 * k / n
    return f"{x:.1f}%" if 0 < x < 1 else f"{x:.0f}%"


def hl(h):
    a = h % 12 or 12
    return f"{a}:00 to {a}:59 {'AM' if h < 12 else 'PM'}"


def main():
    if not os.path.exists(PAGE) or not os.path.exists(CSV):
        print("FAIL: page or CSV missing (run python build_fda_signature_times.py)")
        return 1
    kept, n_cr, out, raw = recount()
    N = len(kept)
    doc = io.open(PAGE, encoding="utf-8").read()
    body = doc[doc.find("<h1"):]
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text = re.sub(r"\s+", " ", text)
    ts = [k["t"] for k in kept]
    hour = collections.Counter(t.hour for t in ts)
    day = collections.Counter(t.weekday() for t in ts)
    at4 = sum(t.hour >= 16 for t in ts)
    at5 = sum(t.hour >= 17 for t in ts)
    noon = sum(t.hour < 12 for t in ts)

    # page tables
    def table(name):
        m = re.search(r'<table data-signtimes="' + name + r'">(.*?)</table>', doc, re.S)
        check(m, f"table {name} missing")
        rows = re.findall(r"<tr>(.*?)</tr>", m.group(1) if m else "", re.S)
        return [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td>(.*?)</td>", r, re.S)]
                for r in rows if "<td>" in r]

    ht = {r[0]: r[1:] for r in table("hour")}
    for h in range(24):
        if hour[h]:
            check(ht.get(hl(h)) == [str(hour[h]), pc(hour[h], N)], f"hour row {hl(h)}: page {ht.get(hl(h))}, recount {hour[h]}")
        else:
            check(hl(h) not in ht, f"hour row {hl(h)} on page but no letters in the recount")
    check(ht.get("All") == [str(N), "100%"], f"hour table total {ht.get('All')} != {N}")
    wt = {r[0]: r[1:] for r in table("weekday")}
    for i, d in enumerate(DAYS):
        check(wt.get(d) == [str(day[i]), pc(day[i], N)], f"weekday {d}: page {wt.get(d)}, recount {day[i]}")
    yt = {r[0]: r[1:] for r in table("year")}
    by_year = collections.defaultdict(list)
    for t in ts:
        by_year[t.year].append(t)
    check(set(yt) == {str(y) for y in by_year}, f"year rows {sorted(yt)} != {sorted(by_year)}")
    for y, v in by_year.items():
        a4 = sum(t.hour >= 16 for t in v)
        fr = sum(t.weekday() == 4 for t in v)
        row = yt.get(str(y)) or ["", "", "", ""]
        check(row[0] == str(len(v)) and row[2] == f"{a4} ({pc(a4, len(v))})" and row[3] == f"{fr} ({pc(fr, len(v))})",
              f"year {y}: page {row}, recount {len(v)}, {a4}, {fr}")

    # lede and figures
    check(f"Of {N} FDA Complete Response Letters" in text, "lede count")
    check(f"{at4} ({pc(at4, N)}) were e-signed at or after 4:00 PM Eastern time and {day[4]} ({pc(day[4], N)}) on a Friday"
          in text, "lede 4 PM / Friday figures")
    check(f"{at5} ({pc(at5, N)}) at or after 5:00 PM" in text and f"{noon} ({pc(noon, N)}) were signed before noon" in text,
          "5 PM / noon figures")
    check(f"The release holds {n_cr} Complete Response Letters. {N} print a signing time" in text, "not-counted lede")
    check(n_cr == N + sum(out.values()), f"letters {n_cr} != counted {N} + not counted {dict(out)}")
    wk = day[5] + day[6]
    check(f"{wk} of the {N} letters were signed on a Saturday or Sunday" in text, "weekend count")

    # zone and framing
    check("US Eastern time" in text and "EDT in summer, EST in winter" in text, "time zone not stated")
    check("not a forecast" in text, "'not a forecast' line missing")
    check(not re.search("[\u2013\u2014]", text), "em or en dash in page text")

    # CSV
    rows = list(csv.DictReader(io.open(CSV, encoding="utf-8")))
    cv = {(r["table"], r["group"]): int(r["letters"]) for r in rows}
    for h in range(24):
        if hour[h]:
            check(cv.get(("hour_of_day", hl(h))) == hour[h], f"CSV hour {hl(h)}")
    for i, d in enumerate(DAYS):
        check(cv.get(("weekday", d)) == day[i], f"CSV weekday {d}")
    check(sum(v for (tb, _), v in cv.items() if tb == "hour_of_day") == N, "CSV hour total")
    check(cv.get(("summary", "signed at or after 4:00 PM")) == at4, "CSV 4 PM")
    check(cv.get(("summary", "signed on a Friday")) == day[4], "CSV Friday")
    check(sum(v for (tb, _), v in cv.items() if tb == "not_counted") == n_cr - N, "CSV not-counted total")
    check(all("Eastern" in r["time_zone"] for r in rows if r["table"] != "not_counted"), "CSV time zone column")

    # public-only: every per-letter link is a decision page carrying that same letter
    carries = {}
    for p in glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html")):
        d_ = io.open(p, encoding="utf-8", errors="replace").read()
        m = re.search(r'<!--CRLSRC:BEGIN-->.*?href="https://download\.open\.fda\.gov/crl/([^"]+)"', d_, re.S)
        if m:
            carries.setdefault(os.path.basename(os.path.dirname(p)), unquote(m.group(1)))
    m = re.search(r'<table data-signtimes="rows">(.*?)</table>', doc, re.S)
    n_rows = 0
    if m:
        for r in re.findall(r"<tr>(.*?)</tr>", m.group(1), re.S):
            if "<td>" not in r:
                continue
            n_rows += 1
            s = re.search(r'href="/fda-decision/([^"]+)"', r)
            pdf = re.search(r'href="https://download\.open\.fda\.gov/crl/([^"]+)"', r)
            check(s and pdf and carries.get(s.group(1)) == unquote(pdf.group(1)),
                  f"per-letter row not backed by a decision page carrying its letter: {r[:160]}")
        names = {k["company"] for k in kept if len(k["company"]) > 6}
        for nm in names:
            check(html.escape(nm) not in m.group(1) and nm not in m.group(1), f"company name in a per-letter row: {nm}")
    on_pages = {k["file"] for k in kept} & set(carries.values())
    check(n_rows == len(on_pages), f"per-letter rows {n_rows} != letters on decision pages {len(on_pages)}")
    wm = re.search(r'<p class="sub" data-signtimes="weekend">(.*?)</p>', doc, re.S)
    for s in re.findall(r'href="/fda-decision/([^"]+)"', wm.group(1) if wm else ""):
        check(s in carries, f"weekend sentence links {s}, which carries no letter")

    if fails:
        print("FAIL test_fda_signature_times:\n  " + "\n  ".join(fails[:25]))
        return 1
    print(f"OK test_fda_signature_times: {N} stamped of {n_cr} CRLs, {at4} at/after 4 PM, {day[4]} Friday, "
          f"{n_rows} per-letter rows on decision pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())

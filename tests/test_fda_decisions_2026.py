# -*- coding: utf-8 -*-
"""CI guard: /research/fda-decisions-2026 (build_fda_decisions_2026.py) states figures that match their source files.

Every figure is recounted here from the source file with this test's own parser, not the builder's code:
  * decisions: the 2026 section of /decisions (pdufa_site_src/decisions/index.html), approvals and CRLs, and the
    same three numbers in the /decisions/2026 title where that page is built;
  * goal-date extensions: pdufa_extensions_sourced.json and decision_timing_2024_2025.json, rows with both dates and
    both quotes and sources, one per (ticker, extended date), whose extension document is dated 2026; how many ended
    in an action (approved, CRL, split) and how many have none; plus the dataset's other recorded goal-date changes
    (prior_pdufa_date or a sourced date_history on a day-precision PDUFA row) whose earlier date was in 2026;
  * timing: margin_days in research/fda-decision-timing/fda-decision-timing-2026.csv (before, on, after; CRLs too),
    and the timing page states the same n;
  * novel approvals: _fda_novel_approvals.json rows dated 2026, latest date and read date;
  * CRLs: letters dated 2026 in the newest CRL_corpus_openFDA_*.json, a record repeating another's date, type,
    application numbers and text counted once; and of those, the ones whose signature page prints a time (last stamp,
    not 12:00:00 AM, dated the letter's date, not a letter checked as corrected), at or after 4 PM and on a Friday.
The page states each figure in its section and its FAQ; every FAQPage answer is shown on the page word for word; one
H1; title under 60 characters, description under 158; no em or en dash; the not-a-forecast and not-investment-advice
lines are there; each section links the page that lists its rows.

PLANT=1 drops one 2026 decision row from the recount and must FAIL; PLANT=2 counts the timing census's on-the-day
decisions as early and must FAIL.

    python tests/test_fda_decisions_2026.py      (fix: python build_fda_decisions_2026.py)
"""
import csv
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "research", "fda-decisions-2026", "index.html")
PLANT = os.environ.get("PLANT", "")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)


def read(*p):
    return io.open(os.path.join(SITE, *p), encoding="utf-8", errors="replace").read()


def visible(doc):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", doc, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


def dec_rows():
    doc = read("decisions", "index.html")
    m = re.search(r'<div class="mhead">2026[^<]*</div><div class="grid">(.*?)</div>(?=<div class="mhead">|<!--TICKERIDX)',
                  doc, re.S)
    rows = re.findall(r'<a class="row"[^>]*>.*?</a>', m.group(1), re.S) if m else []
    if PLANT == "1":
        rows = rows[1:]
    ok = crl = 0
    for r in rows:
        d = r.split('class="d"', 1)[-1][:60]
        if 'class="ok">Approved' in r or '<span class="ok">' in d:
            ok += 1
        elif 'class="no">CRL' in r or '<span class="no">' in d or '<span class="bad">CRL</span>' in d:
            crl += 1
    return len(rows), ok, crl


def ext_counts():
    src = []
    try:
        src += json.load(io.open(os.path.join(HERE, "decision_timing_2024_2025.json"), encoding="utf-8"))["actions"]
    except FileNotFoundError:
        pass
    src += json.load(io.open(os.path.join(HERE, "pdufa_extensions_sourced.json"), encoding="utf-8")).get("rows") or []
    seen, all_, keys = set(), [], set()
    for a in sorted(src, key=lambda a: (str(a.get("goal_date_extended") or ""),
                                        str((a.get("tickers") or [a.get("ticker") or ""])[0] if isinstance(
                                            a.get("tickers"), list) and a.get("tickers") else a.get("ticker") or "").upper()),
                    reverse=True):
        if not a.get("extended"):
            continue
        old, new = str(a.get("goal_date_original") or ""), str(a.get("goal_date_extended") or "")
        if not (ISO.match(old) and ISO.match(new) and old != new):
            continue
        if not (str(a.get("goal_original_url") or "").startswith("http") and
                str(a.get("goal_extended_url") or "").startswith("http") and a.get("goal_original_quote")
                and a.get("goal_extended_quote")):
            continue
        tk = a.get("tickers") if isinstance(a.get("tickers"), list) else ([a["ticker"]] if a.get("ticker") else [])
        t = (tk[0] if tk else "").upper()
        drug = str(a.get("drug") or a.get("name") or "").split(" (")[0].split(" - ")[0].strip().lower()
        k = (t or drug, new)
        if k in seen:
            continue
        seen.add(k)
        keys.add((t, new))
        all_.append(a)
    yr = [a for a in all_ if str(a.get("goal_extended_doc_date") or "")[:4] == "2026"]
    out = {"approved": 0, "crl": 0, "split": 0}
    acted = 0
    for a in yr:
        o = str(a.get("outcome") or a.get("action_outcome") or "").strip().lower()
        if ISO.match(str(a.get("action_date") or "")) and (o.startswith("approv") or o.startswith("crl") or o == "split"):
            acted += 1
            out["approved" if o.startswith("approv") else "crl" if o.startswith("crl") else "split"] += 1
    # other recorded changes from the dataset rows
    s = read("api", "v1", "dataset.mjs").replace("\x00", "")
    rows = json.loads(s[s.index("["):s.rindex("]") + 1])
    others = 0
    for r in rows:
        d = r.get("_d") or {}
        prior, now = str(d.get("prior_pdufa_date") or "")[:10], str(r.get("d") or "")[:10]
        if not ISO.match(prior) and r.get("type") == "PDUFA" and r.get("dp") == "day":
            h = [x for x in (d.get("date_history") or []) if isinstance(x, dict)]
            if len(h) >= 2 and h[-1].get("url") and h[-1].get("date") == now:
                prior = str(h[0].get("date") or "")[:10]
        if ISO.match(prior) and ISO.match(now) and prior != now and prior[:4] == "2026" \
                and (str(r.get("t") or "").upper(), now) not in keys:
            others += 1
    return len(all_), len(yr), acted, out, len(yr) - acted, others


def timing():
    rows = list(csv.DictReader(io.open(os.path.join(SITE, "research", "fda-decision-timing",
                                                    "fda-decision-timing-2026.csv"), encoding="utf-8")))
    m = [int(r["margin_days"]) for r in rows]
    if PLANT == "2":
        m = [-1 if x == 0 else x for x in m]
    c = [int(r["margin_days"]) for r in rows if r["outcome"].strip().upper() == "CRL"]
    return (len(m), sum(x < 0 for x in m), sum(x == 0 for x in m), sum(x > 0 for x in m),
            len(c), sum(x < 0 for x in c), sum(x == 0 for x in c), sum(x > 0 for x in c))


def crl_counts():
    fs = [f for f in glob.glob(os.path.join(HERE, "CRL_corpus_openFDA_*.json")) if re.search(r"_\d{4}-\d{2}-\d{2}\.json$", f)]
    raw = json.load(io.open(max(fs, key=lambda f: f[-15:-5]), encoding="utf-8"))
    try:
        act = {x["file_name"]: x["fda_action_date"] for x in json.load(io.open(os.path.join(
            HERE, "_crl_letter_findings.json"), encoding="utf-8"))["letters"] if x.get("fda_action_date")}
    except FileNotFoundError:
        act = {}
    seen, n, first, last, stamped = set(), 0, None, None, []
    for r in raw["results"]:
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})", str(r.get("letter_date") or ""))
        if not m:
            continue
        d = dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        text = " ".join(str(r.get("text") or "").split())
        k = (d, str(r.get("letter_type")), tuple(sorted(str(x).strip() for x in (r.get("application_number") or []))),
             text.lower())
        if k in seen:
            continue
        seen.add(k)
        if str(r.get("letter_type")) != "COMPLETE RESPONSE" or d.year != 2026:
            continue
        n += 1
        first, last = min(first or d, d), max(last or d, d)
        i = text.find("electronic signatures for this electronic record")
        st = []
        if i >= 0:
            for mo, da, yr, hh, mi, ss, ap in re.findall(r"(\d\d)/(\d\d)/(\d{4})\s+(\d\d?):(\d\d):(\d\d)\s*(AM|PM)", text[i:]):
                st.append(dt.datetime(int(yr), int(mo), int(da), int(hh) % 12 + (12 if ap == "PM" else 0), int(mi), int(ss)))
        if not st:
            continue
        t = max(st)
        fn = str(r.get("file_name") or "")
        if t.time() == dt.time(0, 0) or t.date() != d or (act.get(fn) and act[fn] != d.isoformat()):
            continue
        stamped.append(t)
    return n, first, last, len(stamped), sum(t.hour >= 16 for t in stamped), sum(t.weekday() == 4 for t in stamped)


def para(doc, key):
    m = re.search(rf'data-dec2026="{key}"[^>]*>(.*?)</(?:p|table)>', doc, re.S)
    return visible(m.group(1)) if m else ""


def main():
    if not os.path.exists(PAGE):
        print("FAIL test_fda_decisions_2026: page not built (python build_fda_decisions_2026.py)")
        return 1
    doc = io.open(PAGE, encoding="utf-8").read()
    vis = visible(doc)

    n, ok, crl = dec_rows()
    p = para(doc, "decisions")
    check(f"tracks {n} FDA decisions with a 2026 action date on the PDUFA-dated applications it follows: {ok} "
          f"approvals and {crl} Complete Response Letters" in p,
          f"decisions: page does not state {n} / {ok} / {crl}: {p[:200]}")
    # red team 2026-12-31: the tracked set is not every FDA action, and late-December decisions may lag
    check("not every FDA action in 2026" in p and "last days of December may not be recorded here yet" in p,
          "decisions: scope or late-December sentence missing")
    check('href="/fda-approvals/2026"' in doc, "decisions: no link to /fda-approvals/2026")
    for parts in (("decisions", "2026"), ("fda-approvals", "2026")):
        lp = os.path.join(SITE, *parts, "index.html")
        if os.path.exists(lp) and "<!--DEC2026-LINK:BEGIN-->" in io.open(lp, encoding="utf-8").read():
            check('href="/research/fda-decisions-2026"' in io.open(lp, encoding="utf-8").read(),
                  f"/{'/'.join(parts)}: link block without the link")
    check('href="/decisions/2026"' in doc, "decisions: no link to /decisions/2026")
    yp = os.path.join(SITE, "decisions", "2026", "index.html")
    if os.path.exists(yp):
        tt = re.search(r"<title>([^<]*)", io.open(yp, encoding="utf-8").read())
        check(tt and f"{n} PDUFA Outcomes, {ok} Approvals, {crl} CRLs" in tt.group(1),
              f"decisions: /decisions/2026 title {tt.group(1) if tt else ''!r} does not match {n}/{ok}/{crl}")

    listed, ne, acted, out, pend, others = ext_counts()
    p = para(doc, "extensions")
    check(f"{ne} of the {listed} sourced goal-date extensions" in p, f"extensions: not {ne} of {listed}: {p[:200]}")
    check(f"{acted} of them ended in an FDA action on record" in p, f"extensions: acted {acted} not stated")
    for k, w in (("approved", "approval"), ("crl", "Complete Response Letter"), ("split", "split action")):
        if out[k]:
            check(f"{out[k]} {w}{'' if out[k] == 1 else 's'}" in p, f"extensions: {k} {out[k]} not stated")
    check(f"; {pend} ha" in p, f"extensions: pending {pend} not stated")
    if others:
        check(f"lists {others} more goal-date change" in p, f"extensions: {others} other changes not stated")
    check('href="/pdufa-date-changes"' in doc, "extensions: no link to /pdufa-date-changes")

    tn, te, to, tl, cn, ce, co, cl = timing()
    p = para(doc, "timing-note")
    check(f"of the {tn} decisions of 2026 whose outcome, PDUFA goal date and FDA action date are checked against a "
          f"primary source, {te} came before the goal date, {to} on it and {tl} after it" in p,
          f"timing: not {tn}: {te}/{to}/{tl}: {p[:240]}")
    tab = para(doc, "timing")
    for lab, a, b in (("Before the goal date", te, ce), ("On the goal date", to, co), ("After the goal date", tl, cl),
                      ("All (n)", tn, cn)):
        check(f"{lab} {a} {b}" in tab, f"timing table row {lab!r} not {a} / {b}: {tab[:200]}")
    tp = visible(read("research", "fda-decision-timing", "index.html"))
    check(f"Of the {tn} 2026 FDA decisions" in tp, f"timing: /research/fda-decision-timing does not state n={tn}")
    check('href="/research/fda-decision-timing"' in doc, "timing: no link to the timing study")

    nov = json.load(io.open(os.path.join(HERE, "_fda_novel_approvals.json"), encoding="utf-8"))
    nr = [r for r in nov["rows"] if str(r.get("date"))[:4] == "2026"]
    if nr:
        p = para(doc, "novel")
        last = dt.date.fromisoformat(max(r["date"] for r in nr))
        rd = dt.date.fromisoformat(nov["read_at"][:10])
        check(f"listed {len(nr)} novel drugs, the latest approved {last:%B} {last.day}, {last.year}, when this site "
              f"read it on {rd:%B} {rd.day}, {rd.year}" in p, f"novel: not {len(nr)} / {last} / {rd}: {p[:200]}")
        check(nov["source"] in doc and 'href="/fda-approval-rate"' in doc, "novel: FDA list or /fda-approval-rate not linked")

    cn_, f_, l_, sg, a4, fr = crl_counts()
    p = para(doc, "crl")
    check(f"holds {cn_} letters dated in 2026, from {f_:%B} {f_.day}, 2026 to {l_:%B} {l_.day}, 2026" in p,
          f"CRLs: not {cn_} ({f_} to {l_}): {p[:200]}")
    cp = os.path.join(SITE, "crl", "2026", "index.html")
    if os.path.exists(cp):
        ct = re.search(r"<title>([^<]*)", io.open(cp, encoding="utf-8").read())
        check(ct and f"{cn_} Released" in ct.group(1), f"CRLs: /crl/2026 title does not say {cn_} Released")
    p = para(doc, "signing")
    check(f"{sg} are counted in the signing-times study, which times each letter by the stamp on its signature page: "
          f"{a4} were e-signed at or after 4:00 PM Eastern time, {fr} on a Friday" in p,
          f"signing: not {sg} / {a4} / {fr}: {p[:200]}")
    sp = io.open(os.path.join(SITE, "research", "fda-letter-signing-times", "index.html"), encoding="utf-8").read()
    check(re.search(rf"<tr><td>2026</td><td>{sg}</td><td>[^<]*</td><td>{a4} \(", sp) is not None,
          f"signing: the signing-times page's 2026 row is not {sg} letters, {a4} at or after 4 PM")
    check('href="/crl/2026"' in doc and 'href="/research/fda-letter-signing-times"' in doc, "CRLs: links missing")

    # FAQ, head, wording
    faq = None
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        j = json.loads(m.group(1))
        if j.get("@type") == "FAQPage":
            faq = j
    check(faq and 3 <= len(faq["mainEntity"]) <= 4, "FAQPage missing or not 3 or 4 questions")
    for q in (faq or {}).get("mainEntity", []):
        a = q["acceptedAnswer"]["text"]
        check(re.sub(r"\s+", " ", q["name"]) in vis, f"FAQ question not shown: {q['name']}")
        check(re.sub(r"\s+", " ", a) in vis, f"FAQ answer not shown word for word: {a[:80]}")
    fa = " ".join(q["acceptedAnswer"]["text"] for q in (faq or {}).get("mainEntity", []))
    for want in (f"{n} FDA decisions", f"{ok} approvals", f"{crl} Complete Response Letters", f"of the {tn} decisions",
                 f"{te} came before", f"holds {cn_} letters"):
        check(want in fa, f"FAQ answers do not state {want!r}")
    check(len(re.findall(r"<h1[\s>]", doc)) == 1, "not exactly one H1")
    t = html.unescape(re.search(r"<title>([^<]*)", doc).group(1))
    d = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', doc).group(1))
    check(len(t) < 60, f"title {len(t)} characters: {t}")
    # red team 2026-12-31: /decisions/2026 owns "FDA decisions 2026"; this page leads with the year in review
    check("Year in Review" in t and not t.startswith("FDA Decisions"), f"title competes with /decisions/2026: {t}")
    lede = para(doc, "lede")
    check(f"{ne} sourced PDUFA goal-date extensions were announced in 2026" in lede and f"{n} FDA decisions" not in lede,
          f"lede does not open with the year's summary figures: {lede[:160]}")
    check(len(d) < 158, f"description {len(d)} characters: {d}")
    check(f"{ne} goal-date extensions" in d and f"{cn_} released CRLs" in d,
          "description does not carry the year-in-review figures")
    check(not re.search("[\u2013\u2014]", vis + t + d), "em or en dash on the page")
    check("not a forecast for any pending application" in vis, "not-a-forecast line missing")
    check("Not investment advice" in vis or "not investment advice" in vis, "not-investment-advice line missing")
    check(re.search(r"As of the data built [A-Z][a-z]+ \d{1,2}, \d{4} \(US Eastern date\)", vis), "build date missing")
    hub = read("research", "index.html")
    check('href="/research/fda-decisions-2026"' in hub and f"{n} FDA decisions tracked in 2026" in hub,
          "/research card missing or stale")

    if fails:
        print("FAIL test_fda_decisions_2026:\n  " + "\n  ".join(fails[:25]))
        return 1
    print(f"OK test_fda_decisions_2026: {n} decisions ({ok} approvals, {crl} CRLs); extensions {ne} of {listed} "
          f"({acted} acted, {pend} none), {others} other changes; timing n={tn} {te}/{to}/{tl}; novel {len(nr)}; "
          f"CRLs {cn_}, {sg} stamped, {a4} at/after 4 PM, {fr} Friday")
    return 0


if __name__ == "__main__":
    sys.exit(main())

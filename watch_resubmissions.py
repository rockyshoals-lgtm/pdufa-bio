# -*- coding: utf-8 -*-
"""watch_resubmissions.py -- hear a resubmission after a complete response letter, though no open row is armed.

2026-12-24 (OMW, coordinator): Disc Medicine resubmitted the bitopertin NDA on December 23, 2026 and the site did not
hear it. Every watcher (watch_fmp_press, watch_sponsor_newswire, watch_edgar_8k, the Vercel fast lane) listens only
for sponsors with an open PDUFA row, and a complete response letter closes the row. A first sweep by hand of the
2025-26 letters then found three more applications back under review (AbbVie trenibotE, Telix Zircaix, Regeneron
Ordspono).

This watches the other side: every complete response letter page on the site (/fda-decision/{T}-{date}, title
"<drug> CRL ...") from the last LOOKBACK days whose application has NO open row (Upcoming / Under review) and no later
decision page for the same ticker naming the same drug. For each such sponsor with an SEC CIK it reads the 8-K / 6-K
filings of the last --days days (the same reads as watch_edgar_8k.py) and raises a LEAD when one sentence names the
drug together with a resubmission that has happened ("has resubmitted", "accepted the resubmission", a new PDUFA or
target action date), not a plan ("plans to resubmit", "potential resubmission").

A lead is never published: it goes to quarantine_leads.py like every other watcher's (one HELD issue to verify by
hand). Its row id is "resub:{T}-{date}", the letter's page, which no dataset row carries, so nothing on the site is
held by it. Non-events are acked in _resub_watch_ack.json with a reason. Sponsors with no SEC filings (Roche, Camurus,
Hansa) are listed as not covered; the hand sweep in every OMW accuracy pass still covers them.
Times: EDGAR filingDate is the Eastern calendar date (RULE 1).

    python watch_resubmissions.py [--days 10] [--lookback 730] [--list]
"""
import argparse
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import watch_sponsor_newswire as W  # noqa: E402
import watch_edgar_8k as E8  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_resub_watch_ack.json")
APP = re.compile(r"\b(FDA|Food and Drug Administration|NDA|BLA|sNDA|sBLA|New Drug Application|"
                 r"Biologics License Application)\b")
DONE = re.compile(r"\b(ha(?:s|ve) (?:now )?resubmitted|resubmitted (?:its|the|our|a)\b|"
                  r"(?:accepted|acknowledged|received) (?:\w+\s+){0,5}resubmission|"
                  r"resubmission (?:\w+\s+){0,5}(?:was|has been|is) (?:accepted|filed|submitted|complete)|"
                  r"class (?:1|2|one|two) resubmission|"
                  r"(?:new|revised|assigned|set|established) (?:a |an )?(?:PDUFA|target action|goal) "
                  r"(?:target |goal )?(?:action )?date)", re.I)
PLAN = re.compile(r"\b(plan(?:s|ned)? to|intend(?:s|ed)? to|expect(?:s|ed)? to|anticipat\w+|potential|"
                  r"seek(?:s|ing)? to|would|if (?:the )?resubmission)\b", re.I)
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
SLUG = re.compile(r"^(?P<t>[A-Z0-9.]+)-(?P<d>\d{4}-\d{2}-\d{2})$")


def page_title(path):
    try:
        head = io.open(path, encoding="utf-8", errors="replace").read(6000)
    except OSError:
        return ""
    m = TITLE.search(head)
    return html.unescape(m.group(1)).strip() if m else ""


# Words in a letter page's drug label that name a form, a class or a partner, never the drug itself.
NOT_DRUG = {"solution", "ophthalmic", "injection", "injectable", "biosimilar", "insulin", "tablets", "tablet", "oral",
            "decision", "extended", "release", "subcutaneous", "intravenous", "hospira", "sodium", "chloride",
            "hydrochloride", "acetate", "suspension", "cream", "capsules", "film", "kit", "monotherapy"}


def terms(drug):
    """Match terms for a letter's drug label: the words before any partner (" with ", " plus ", " + ", " - "), each
    5+ letters or a code with a digit (RP1, UX111), never a form or class word. "MIST FDA Decision" gives none."""
    head = re.split(r"\s+(?:with|plus|and|\+)\s+|\s+-\s+|,", str(drug or ""), maxsplit=1)[0]
    out = []
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]*", head):
        lw = w.lower()
        if lw in NOT_DRUG or lw.upper() in W.STOP or lw in out:
            continue
        if len(w) >= 5 or (len(w) >= 3 and re.search(r"\d", w) and re.search(r"[A-Za-z]", w)):
            out.append(lw)
    return out[:6]


def page_text(slug, limit=60000):
    p = os.path.join(SITE, "fda-decision", slug, "index.html")
    try:
        h = io.open(p, encoding="utf-8", errors="replace").read(limit)
    except OSError:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", h, flags=re.S))))


def decision_pages():
    """[(ticker, date, outcome word, drug, slug)] for every /fda-decision/{T}-{date} page."""
    out = []
    for p in glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html")):
        slug = os.path.basename(os.path.dirname(p))
        m = SLUG.match(slug)
        if not m:
            continue
        t = page_title(p)
        k = re.search(r"\s(CRL|Approved|Not approvable|Refuse)\b", t)
        if not k:
            continue
        out.append((m.group("t"), m.group("d"), k.group(1), t[:k.start()].strip(" :|"), slug))
    return out


def watch_list(rows, pages, today, lookback):
    """The letters to watch: CRL pages in the window with no open row and no later decision for the same drug."""
    since = (today - dt.timedelta(days=lookback)).isoformat()
    open_rows = [r for r in rows if r.get("type") == "PDUFA"
                 and str(r.get("st", "")).lower() in ("upcoming", "under review")]
    latest = {}
    for t, d, kind, drug, slug in pages:
        if kind != "CRL" or d < since:
            continue
        tl = [x.lower() for x in terms(drug)]
        if not tl:
            continue
        named = lambda s: any(re.search(r"(?<![a-z0-9])" + re.escape(x) + r"(?![a-z0-9])", s.lower()) for x in tl)
        # the letter's own page already says the FDA later approved the application (decision_pages notes, PR 917)
        if re.search(r"\bThe FDA (?:later )?approved (?:BLA|NDA|sBLA|sNDA) \d{6}", page_text(slug)):
            continue
        # an open row of the same ticker that names the drug anywhere (name, brand, indication, sources)
        if any(r.get("t") == t and named(json.dumps(r, ensure_ascii=False)) for r in open_rows):
            continue
        # a later decision page of the same ticker whose own text names the drug (an approval under a new brand
        # still names the code or generic in its body: FAYUVI names UX111, TUDRIQEV names RP1)
        if any(t2 == t and d2 > d and (named(drug2) or named(page_text(s2))) for t2, d2, _k, drug2, s2 in pages):
            continue
        key = (t, tuple(tl))
        if key not in latest or latest[key][1] < d:          # one entry per application: its newest letter
            latest[key] = (t, d, drug, slug, tl)
    return sorted(latest.values(), key=lambda x: (x[0], x[1]))


def sentences(text):
    """Sentences, not split after "U.S.", "Inc.", "No." and the like (EDGAR exhibits say "the U.S. Food and Drug
    Administration" in nearly every resubmission sentence)."""
    return re.split(r"(?<!\bU\.S\.)(?<!\bInc\.)(?<!\bNo\.)(?<!\bCo\.)(?<!\bLtd\.)(?<!\bCorp\.)(?<!\bDr\.)"
                    r"(?<!\bvs\.)(?<=[.!?])\s+(?=[A-Z\"(])", text)


def leads_in(text, tl):
    """[(term, sentence)] for sentences naming the drug with a resubmission that has happened."""
    out = []
    for s in sentences(text):
        if len(s) > 600 or not APP.search(s) or not DONE.search(s):
            continue
        if PLAN.search(s[:DONE.search(s).end()]):          # "plans to ... resubmit", "if the resubmission is accepted"
            continue
        for x in tl:
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])", s, re.I):
                out.append((x, s.strip()[:300]))
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=10)
    ap.add_argument("--lookback", type=int, default=730)
    ap.add_argument("--list", action="store_true", help="print the watch list and read nothing")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1].replace("\x00", ""))
    today = W.eastern_today()
    wl = watch_list(rows, decision_pages(), today, a.lookback)
    by_tk = {}
    for t, d, drug, slug, tl in wl:
        by_tk.setdefault(t, []).append((d, drug, slug, tl))
    print(f"resubmission watch: {len(wl)} letter(s) since {today - dt.timedelta(days=a.lookback)} with no open row "
          f"and no later decision, {len(by_tk)} sponsor(s)")
    if a.list:
        for t, d, drug, slug, tl in wl:
            print(f"   {slug}  {drug[:60]}  terms={tl}")
        return 0
    ack = set(json.load(io.open(ACK, encoding="utf-8")).get("acked", [])) if os.path.exists(ACK) else set()
    ciks, titles = E8.cik_map()
    since = (today - dt.timedelta(days=a.days)).isoformat()
    leads, uncovered, blind, nfil = [], [], [], 0
    for t, items in sorted(by_tk.items()):
        cik = None if t in E8.NO_SEC else E8.find_cik(t, "", ciks, titles)
        if not cik:
            uncovered.append(t)
            continue
        j = E8.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        time.sleep(0.15)
        if not j:
            blind.append(t)
            continue
        rec = json.loads(j)["filings"]["recent"]
        for i, form in enumerate(rec.get("form", [])):
            if form not in ("8-K", "6-K", "8-K/A", "6-K/A"):
                continue
            fdate = rec["filingDate"][i]
            if fdate < since:
                break
            nfil += 1
            acc = rec["accessionNumber"][i]
            base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}"
            idx = E8.get(base + "/index.json")
            time.sleep(0.15)
            names = [x["name"] for x in json.loads(idx).get("directory", {}).get("item", [])
                     if re.search(r"\.htm[l]?$", x["name"], re.I)] if idx else []
            for dn in sorted(names, key=lambda n: (0 if re.search(r"ex-?99|ex99|press", n, re.I) else 1, n))[:4]:
                body = E8.get(f"{base}/{dn}")
                time.sleep(0.15)
                if not body:
                    continue
                text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))
                for d, drug, slug, tl in items:
                    for term, s in leads_in(text, tl):
                        key = f"resub:{slug}|{acc}"
                        if key not in ack and key not in {k for *_x, k in leads}:
                            leads.append((slug, drug, term, s, fdate, f"{base}/{dn}", form, key))
    print(f"resubmission watch: {nfil} 8-K/6-K filing(s) since {since} read"
          + (f"; no SEC filings (hand sweep only): {', '.join(uncovered)}" if uncovered else "")
          + (f"; BLIND: {', '.join(blind)}" if blind else ""))
    for slug, drug, term, s, fdate, url, form, key in leads:
        print(f"   LEAD {slug} {drug[:40]}: {form} filed {fdate} [{term}] \"{s[:200]}\" {url}\n      ack key: {key}")
        W._emit_lead("resubmission_watch", f"resub:{slug}", key, f"{form} {fdate} [{term}] {s[:200]} {url}")
    return 1 if leads else 0


if __name__ == "__main__":
    sys.exit(main())

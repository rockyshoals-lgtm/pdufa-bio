# -*- coding: utf-8 -*-
"""pdufa_evidence.py -- read each open PDUFA row's own sources for its application type and filed indication.

WHY (2026-12-06, David: "can we do it and remain factual?")
Every open PDUFA row will show an application-type pill (NDA, BLA, sNDA, sBLA) and the filed indication next to its
date. A pill nobody can trace is worse than no pill, so each row carries the sponsor's or the FDA's own words for both
(`_d.app_type_quote`, `_d.indication_quote`), the page they were read on (`_d.evidence_source_url`, else
`_d.source_url`), and the day they were read (`_d.verified_at`). tests/test_pdufa_publish_gate.py refuses an open row without them.

Two modes, both read-only on the dataset:

    python pdufa_evidence.py --harvest _pdufa_evidence_harvest.json
        For every open PDUFA row, fetch its cited pages (source_url, source_url_2, goal_source_url,
        date_provenance, announcement_url, decision_source_url, evidence_source_url) and list, word for word, every sentence that
        names an application type and every sentence that names the indication. A person picks from these.

    python pdufa_evidence.py --verify [--strict]
        Re-read each quote's own record (app_type_source_url / indication_source_url, else evidence_source_url,
        else source_url) and confirm that the stored quotes are still on it, word for word
        (same normaliser as the date re-check). Advisory unless --strict: a site that blocks the build server
        confirms nothing and is listed, not failed.

SEC pages are read with SEC_USER_AGENT when it is set (fair-access rule), else the site's own research agent.
Facts only; not investment advice.
"""
import argparse
import datetime as dt
import html
import io
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from date_quote_match import norm  # noqa: E402

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
OPEN = ("Upcoming", "Under review", "Awaiting")
SEC_UA = os.environ.get("SEC_USER_AGENT", "").strip() or "pdufa.bio research support@pdufa.bio"
WEB_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/126.0 Safari/537.36 pdufa.bio-source-check")
TYPE_RE = re.compile(r"\b(s?NDA|s?BLA|supplemental (?:new drug|biologics? license) application|"
                     r"new drug application|biologics? license application|marketing application)s?\b", re.I)
URL_KEYS = ("source_url", "source_url_2", "goal_source_url", "date_provenance", "announcement_url",
            "decision_source_url", "evidence_source_url")
STOP = {"with", "from", "that", "this", "patients", "patient", "adults", "adult", "treatment", "aged", "years",
        "older", "children", "disease", "after", "their", "receiving", "previously", "treated", "application",
        "approval", "full", "class", "resubmission", "accelerated", "pathway", "label", "expansion"}


def load_rows():
    s = io.open(DATASET, encoding="utf-8").read()
    return json.loads(s[s.index("["):s.rindex("]") + 1])


def open_pdufa(rows):
    return [r for r in rows if r.get("type") == "PDUFA" and r.get("st") in OPEN]


WHY = {}   # url -> why the last read failed (HTTP status or error kind), printed with "unreadable"


def fetch(url, tries=2):
    """Plain text of a page or PDF, or None when it cannot be read."""
    ua = SEC_UA if "sec.gov" in url else WEB_UA
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read()
                ctype = r.headers.get("Content-Type", "")
            if raw[:4] == b"%PDF" or "pdf" in ctype:
                try:
                    from pypdf import PdfReader
                    rd = PdfReader(io.BytesIO(raw))
                    return re.sub(r"\s+", " ", " ".join((p.extract_text() or "") for p in rd.pages))
                except Exception:  # noqa: BLE001
                    WHY[url] = "PDF not parsed"
                    return None
            t = raw.decode("utf-8", errors="replace")
            t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
            t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</td>|</h\d>", ". ", t)
            t = re.sub(r"<[^>]+>", " ", t)
            return re.sub(r"\s+", " ", html.unescape(t)).replace(" .", ".")
        except Exception as e:  # noqa: BLE001
            WHY[url] = (f"HTTP {e.code}" if hasattr(e, "code") else type(e).__name__)
            time.sleep(2 + 3 * k)
    return None


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+(?=[A-Z(\"“])", text or "") if 20 <= len(s.strip()) <= 700]


def ind_tokens(row):
    d = row.get("_d") or {}
    words = re.findall(r"[a-z0-9][a-z0-9'-]{3,}", str(d.get("filed_indication") or d.get("indication") or "").lower())
    return [w for w in words if w not in STOP][:6]


def harvest(out_path):
    rows = open_pdufa(load_rows())
    out = {"_comment": "Sentences read word for word from each open PDUFA row's cited pages. Picking source for "
                       "_d.app_type_quote / _d.indication_quote. Generated by pdufa_evidence.py --harvest.",
           "read_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), "rows": {}}
    cache = {}
    for r in rows:
        d = r.get("_d") or {}
        urls = []
        for k in URL_KEYS:
            u = str(d.get(k) or "")
            if u.startswith("http") and u not in urls and "clinicaltrials.gov" not in u:
                urls.append(u)
        toks = ind_tokens(r)
        rec = {"name": r.get("name"), "date": r.get("d"), "indication_now": d.get("indication"), "pages": []}
        for u in urls[:5]:
            if u not in cache:
                cache[u] = fetch(u)
                time.sleep(0.4 if "sec.gov" in u else 0.2)
            t = cache[u]
            pg = {"url": u, "read": t is not None, "type_sentences": [], "indication_sentences": []}
            if t:
                drug = [w for w in re.findall(r"[a-z]{5,}", str(r.get("name") or "").lower())][:3]
                for s in sentences(t):
                    low = s.lower()
                    if TYPE_RE.search(s) and (not drug or any(w in low for w in drug) or "pdufa" in low):
                        if s not in pg["type_sentences"]:
                            pg["type_sentences"].append(s)
                    if toks and sum(w in low for w in toks) >= max(1, min(2, len(toks))):
                        if s not in pg["indication_sentences"]:
                            pg["indication_sentences"].append(s)
                pg["type_sentences"] = pg["type_sentences"][:8]
                pg["indication_sentences"] = pg["indication_sentences"][:8]
            rec["pages"].append(pg)
        out["rows"][r["id"]] = rec
        print(f"  {r['id']}: {sum(p['read'] for p in rec['pages'])}/{len(rec['pages'])} pages read, "
              f"{sum(len(p['type_sentences']) for p in rec['pages'])} type sentences", flush=True)
    io.open(out_path, "w", encoding="utf-8").write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    return 0


_MARKS = re.compile(r"\s*[\u00ae\u2122\u00a9\u2120]")   # (R), TM, (C), SM: a sponsor page sets them in their own tag


def _fold(s):
    """2026-12-31 (issue #135): marks and quote styles are typography, not words. "Yeztugo<sup>®</sup>" reads
    "Yeztugo ®" once tags become spaces, and a page's curly quotes never matched a stored straight one, so six
    quotes that were on their pages read NOT FOUND. Both the page and the quote are folded the same way."""
    s = _MARKS.sub("", re.sub(r"[\u00ae\u2122\u00a9\u2120](?=[A-Za-z0-9])", " ", s or ""))   # "Brand ®X" stays two words
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u201e", '"').replace("\u2033", '"')
    return s.replace("\u2018", "'").replace("\u2019", "'").replace("\u2032", "'")


def quote_on_page(quote, text):
    page = norm(_fold(text))
    frags = [norm(_fold(f)).strip(" .,;") for f in re.split(r"\.\.\.|…|\[\.\.\.\]", html.unescape(quote or ""))]
    frags = [f for f in frags if len(f) >= 8]
    return bool(frags) and all(f in page for f in frags)


def verify(strict=False):
    rows = open_pdufa(load_rows())
    cache, bad, unread, ok = {}, [], [], 0
    for r in rows:
        d = r.get("_d") or {}
        for qk in ("app_type_quote", "indication_quote"):
            q = d.get(qk)
            if not q:
                continue
            # 2026-12-31: a quote read on its own record (app_type_source_url, e.g. the FDA letter that carries
            # Aquestive's NDA number) is re-read there, not on the row's press release.
            u = d.get(qk.replace("_quote", "_source_url")) or d.get("evidence_source_url") or d.get("source_url")
            if not u:
                bad.append(f"{r['id']}.{qk}: no source URL to re-read")
                continue
            if u not in cache:
                cache[u] = fetch(u)
            t = cache[u]
            if t is None:
                unread.append(f"{r['id']}.{qk}: {u}" + (f" ({WHY[u]})" if WHY.get(u) else ""))
            elif quote_on_page(q, t):
                ok += 1
            else:
                bad.append(f"{r['id']}.{qk}: not found on {u}: \"{q[:120]}\"")
    print(f"evidence re-read: {ok} quotes found on their pages, {len(bad)} NOT found, {len(unread)} pages unreadable")
    for b in bad:
        print("  NOT FOUND  " + b)
    for u in unread:
        print("  unreadable " + u)
    if bad:
        print("*** PDUFA EVIDENCE NEEDS A HUMAN - a stored application-type or indication quote is not on its page ***")
    return 1 if (strict and bad) else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harvest")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    if a.harvest:
        return harvest(a.harvest)
    return verify(a.strict)


if __name__ == "__main__":
    sys.exit(main())

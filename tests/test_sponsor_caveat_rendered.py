# -*- coding: utf-8 -*-
"""Every sponsor caveat in the dataset is RENDERED on every event page for that application.

Audit 2026-09-07 item 5 (carried from 09-06 ORDER 2): the 09-06 ack claimed the Scholar Rock
Catalent Indiana / second fill-finish caveat on both /pdufa/SRRK-apitegromab and /pdufa/SRRK.
Live, only the slug page had it: build_pdufa_ticker_index.py regenerates /pdufa/{TICKER} from
a bare shell and ran AFTER inject_sponsor_caveat.py in CI, so the index page lost the block
every run. A guard asserts the render, not the process: for each PDUFA row carrying
`_d.sponsor_caveat`, each existing event page (bare ticker + drug slug) must contain the
CAVEAT marker AND the caveat's own opening words.

Proved 0 -> 1 -> 0 on 2026-09-07 by deleting the block from /pdufa/SRRK/index.html.
"""
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s[:30].rstrip("-")


def test_sponsor_caveat_rendered():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    bad, checked = [], 0
    for r in rows:
        d = r.get("_d") or {}
        caveat = str(d.get("sponsor_caveat") or "").strip()
        if not caveat or r.get("type") != "PDUFA":
            continue
        tk = str(r.get("t") or "").upper()
        nm = slugify(re.split(r"\s*[-(]", str(r.get("name") or ""))[0])
        pages = [os.path.join(SITE, "pdufa", tk, "index.html")]
        own = str(r.get("url") or "")
        if own.startswith("/pdufa/"):           # the row's own event page (2026-12-08, COGT)
            pages.append(os.path.join(SITE, own.strip("/"), "index.html"))
        elif nm:
            pages.append(os.path.join(SITE, "pdufa", f"{tk}-{nm}", "index.html"))
        head = re.sub(r"\s+", " ", caveat)[:40]
        for p in pages:
            if not os.path.isfile(p):
                continue
            checked += 1
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            flat = re.sub(r"\s+", " ", doc)
            if "<!--CAVEAT:BEGIN-->" not in doc or head.replace("'", "&#x27;") not in flat \
                    and head not in flat:
                bad.append(f"/pdufa/{os.path.basename(os.path.dirname(p))}: sponsor caveat "
                           f"for {tk} not rendered ('{head}...')")
    assert checked > 0, "no event page carries a dataset sponsor caveat -- guard cannot see"
    assert not bad, "sponsor caveat missing from event page(s):\n  " + "\n  ".join(bad)


def test_sponsor_caveat_calendar_tag():
    """2026-12-08 (COGT): a row with `_d.sponsor_caveat_cal` shows that tag on its /calendar row (and on its month page
    when that page lists the row), and no row without the field carries one."""
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    want = {str(r.get("url")): str(r["_d"]["sponsor_caveat_cal"]) for r in rows
            if r.get("type") == "PDUFA" and (r.get("_d") or {}).get("sponsor_caveat_cal")
            and str(r.get("url") or "").startswith("/pdufa/")}
    pages = [os.path.join(SITE, "calendar", "index.html")] + sorted(
        glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "**", "index.html"), recursive=True))
    bad, seen = [], set()
    for p in pages:
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r'<a class="row" href="([^"]+)"[^>]*>(.*?)</a>', doc, re.S):
            url, body = m.group(1), m.group(2)
            k = body.count('<span class="scav">')
            has = k > 0
            if url in want:
                seen.add((url, p.endswith(os.path.join("calendar", "index.html"))))
                if not has or want[url].replace("(", "").split(" ")[0] not in body:
                    bad.append(f"{os.path.relpath(p, SITE)}: {url} has no sponsor-caveat tag")
                elif k > 1:   # 2026-12-08: the first CI run doubled the tag (remover missed a tag with no leading space)
                    bad.append(f"{os.path.relpath(p, SITE)}: {url} carries the sponsor-caveat tag {k} times")
            elif has:
                bad.append(f"{os.path.relpath(p, SITE)}: {url} carries a sponsor-caveat tag with no dataset field")
    # the tag is page text, never part of an Event name in the calendar ItemList or month FAQ
    for p in pages:
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
            for txt in want.values():
                if txt[:30] in m.group(1):
                    bad.append(f"{os.path.relpath(p, SITE)}: sponsor-caveat tag text inside JSON-LD")
    # 2026-12-24 (ORGO, April 2027): /calendar lists only the nearer dates, so a later row is checked on the calendar
    # pages that list it (its year and month pages); every tagged row must appear tagged on at least one.
    for url in want:
        if not any(u == url for u, _ in seen):
            bad.append(f"no calendar page lists {url} (tagged row expected)")
    assert not bad, "sponsor-caveat calendar tags wrong:\n  " + "\n  ".join(bad)


def test_sponsor_caveat_on_drug_pages():
    """2026-12-24 (upkeep red team, ORGO): /drug/amnuvx carried none of Organogenesis's words that /ticker/ORGO and
    the event page carried. Every drug page that links an upcoming row with a sponsor statement carries the quote box
    (its marker and the statement's opening words); where the statement is about that date, the FAQ answer carries
    the short note. PLANT=1 deletes one box and must FAIL."""
    sys.path.insert(0, HERE)
    from inject_sponsor_caveat import date_caveat
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    drug = sorted(glob.glob(os.path.join(SITE, "drug", "*", "index.html")))
    docs = {p: io.open(p, encoding="utf-8", errors="replace").read() for p in drug}
    if os.environ.get("PLANT") == "1":
        for p, doc in docs.items():
            m = re.search(r"<!--DCAVEAT:BEGIN:[^>]*-->.*?<!--DCAVEAT:END:[^>]*-->", doc, re.S)
            if m:
                docs[p] = doc.replace(m.group(0), "", 1)
                break
    bad, checked = [], 0
    for r in rows:
        d = r.get("_d") or {}
        caveat = str(d.get("sponsor_caveat") or "").strip()
        own = str(r.get("url") or "")
        if (not caveat or r.get("type") != "PDUFA" or str(r.get("st") or "") == "Decided"
                or not own.startswith("/pdufa/")):
            continue
        head = re.sub(r"\s+", " ", caveat)[:40]
        note = date_caveat(r)
        for p, doc in docs.items():
            if f'href="{own}"' not in doc:
                continue
            checked += 1
            slug = os.path.basename(os.path.dirname(p))
            if f"<!--DCAVEAT:BEGIN:{r.get('id')}-->" not in doc or (head not in doc and head.replace("'", "&#x27;") not in doc):
                bad.append(f"/drug/{slug}: no sponsor statement for {r.get('t')} ('{head}...')")
            if note and (note[0].upper() + note[1:]) not in doc:
                bad.append(f"/drug/{slug}: FAQ lacks '{note}'")
    assert checked > 0, "no drug page links a row with a sponsor statement -- guard cannot see"
    assert not bad, "sponsor statements missing from drug page(s):\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_sponsor_caveat_rendered()
    test_sponsor_caveat_calendar_tag()
    test_sponsor_caveat_on_drug_pages()
    print("OK")

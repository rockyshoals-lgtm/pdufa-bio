# -*- coding: utf-8 -*-
"""apply_1222d_retire_duplicates.py -- two decision pages that repeat one FDA action each are retired.

OMW 2026-12-22 (Eastern), from the night's live checks (/ticker/VNDA listed Bysanti's approval on Feb 20 AND Feb 21,
2026). A scan of /decisions for same-ticker, same-outcome pages within three days found one more:

  VNDA-2026-02-21  Bysanti: the FDA letter for NDA 220358 ORIG-1 is dated February 20, 2026 and VNDA-2026-02-20
                   already carries it (and the -5.6% study move). This page said "Approved Feb 21" from the goal date
                   and showed a +41.5% move that is not from the run-up study.
  ASND-2026-02-28  TransCon CNP is navepegritide (YUVIWEL): the FDA letter for NDA 219164 ORIG-1 is dated February 27,
                   2026 and ASND-2026-02-27 already carries it. This page said "Approved Feb 28" (the goal date).
Both were already excluded from the run-up study as second pages (runup_study_exclusions.json says so for VNDA).
The other pairs the scan found are distinct FDA actions (different drugs or indications) and stay.

Same mechanics as apply_1118_retire_decisions.py, imported from it: delete the page, add a permanent redirect to the
surviving page, unlink it everywhere, mark its verification entry retracted, prune it from the ledgers, add a
/corrections entry, and join RETRACTED in tests/test_no_retracted_claims.py. Idempotent. Facts only.

    python apply_1222d_retire_duplicates.py [--dry-run]
"""
import argparse
import io
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
TODAY = "2026-12-22"

# slug -> (redirect destination, one-line reason, source)
RETIRE = {
    "VNDA-2026-02-21": ("/fda-decision/VNDA-2026-02-20", "A second page for the Bysanti (milsaperidone) approval. The FDA approval letter for NDA 220358 is dated February 20, 2026, the date of the surviving page; February 21 was the PDUFA goal date. The +41.5% move this page showed was not from the run-up study; the surviving page's -5.6% (February 20 close against February 19) is.", "FDA approval letter, NDA 220358 ORIG-1, February 20, 2026", "A second Vanda decision page dated 2026-02-21 listing Bysanti as approved February 21, 2026, with a +41.5% decision-day move."),
    "ASND-2026-02-28": ("/fda-decision/ASND-2026-02-27", "A second page for the YUVIWEL (navepegritide, formerly TransCon CNP) approval. The FDA approval letter for NDA 219164 is dated February 27, 2026, the date of the surviving page; February 28 was the PDUFA goal date.", "FDA approval letter, NDA 219164 ORIG-1, February 27, 2026", "A second Ascendis decision page dated 2026-02-28 listing TransCon CNP as approved February 28, 2026, with a +3.7% move."),
}
SKIP_FILES = {os.path.join("corrections", "index.html"), os.path.join("changelog", "index.html")}


def jload(p):
    return json.load(io.open(os.path.join(HERE, p), encoding="utf-8"))


def jsave(p, d, indent=1):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(
        json.dumps(d, indent=indent, ensure_ascii=False) + "\n")


def _prune_items(node, gone_urls):
    """Drop ListItems that point at a retired page from any itemListElement; renumber positions."""
    changed = False
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if k == "itemListElement" and isinstance(v, list):
                keep = []
                for it in v:
                    u = ""
                    if isinstance(it, dict):
                        u = str(it.get("url") or it.get("item") or "")
                        if isinstance(it.get("item"), dict):
                            u = str(it["item"].get("@id") or it["item"].get("url") or "")
                    if any(u.endswith(g) for g in gone_urls):
                        changed = True
                        continue
                    keep.append(it)
                if changed:
                    for i, it in enumerate(keep, 1):
                        if isinstance(it, dict) and "position" in it:
                            it["position"] = i
                    node[k] = keep
            if _prune_items(v, gone_urls):
                changed = True
    elif isinstance(node, list):
        for v in node:
            if _prune_items(v, gone_urls):
                changed = True
    return changed


def unlink(doc, slug):
    href = re.escape(f"/fda-decision/{slug}")
    pats = [
        rf'<a class="row" href="{href}"[^>]*>(?:(?!<a\b).)*?</a>',
        rf'<li[^>]*>\s*<a [^>]*href="{href}"[^>]*>[^<]*</a>\s*</li>',
        rf'\s*&middot;\s*<a [^>]*href="{href}"[^>]*>[^<]*</a>',
        rf'<a [^>]*href="{href}"[^>]*>[^<]*</a>\s*&middot;\s*',
        rf'\s*·\s*<a [^>]*href="{href}"[^>]*>[^<]*</a>',
        rf'<a [^>]*href="{href}"[^>]*>[^<]*</a>\s*·\s*',
        rf'<url>\s*<loc>https://www\.pdufa\.bio{href}/?</loc>.*?</url>\s*',
        rf'<tr[^>]*>(?:(?!</tr>).)*?href="{href}".*?</tr>',
    ]
    for p in pats:
        doc = re.sub(p, "", doc, flags=re.S)
    return doc


def fix_jsonld(doc, gone_urls):
    def rep(m):
        body = m.group(2)
        if not any(g in body for g in gone_urls):
            return m.group(0)
        try:
            j = json.loads(body)
        except Exception:  # noqa: BLE001
            return m.group(0)
        if _prune_items(j, gone_urls):
            return m.group(1) + json.dumps(j, ensure_ascii=False) + m.group(3)
        return m.group(0)
    return re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', rep, doc, flags=re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    gone_urls = [f"/fda-decision/{s}" for s in RETIRE]

    # 1. pages
    deleted = [s for s in RETIRE if os.path.isdir(os.path.join(SITE, "fda-decision", s))]
    for s in deleted:
        if not a.dry_run:
            shutil.rmtree(os.path.join(SITE, "fda-decision", s))
    print(f"pages deleted: {len(deleted)}")

    # 2. redirects (and repoint any older redirect that landed on a retired page)
    vp = os.path.join(SITE, "vercel.json")
    v = json.load(io.open(vp, encoding="utf-8"))
    reds = v.setdefault("redirects", [])
    have = {r["source"] for r in reds}
    for r in reds:
        for s, (dst, *_r) in RETIRE.items():
            if r["destination"].rstrip("/") == f"/fda-decision/{s}":
                r["destination"] = dst
    added = 0
    for s, (dst, *_r) in RETIRE.items():
        if f"/fda-decision/{s}" not in have:
            reds.append({"source": f"/fda-decision/{s}", "destination": dst, "permanent": True})
            added += 1
    if not a.dry_run:
        io.open(vp, "w", encoding="utf-8").write(json.dumps(v, indent=1, ensure_ascii=False) + "\n")
    print(f"redirects added: {added}")

    # 3. every link, every surface
    touched, left = 0, []
    for root, _, files in os.walk(SITE):
        for fn in files:
            if not fn.endswith((".html", ".xml", ".json", ".js", ".mjs")):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, SITE)
            if rel in SKIP_FILES or rel == "vercel.json":
                continue
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            if "/fda-decision/" not in doc or not any(g in doc for g in gone_urls):
                continue
            new = doc
            for s in RETIRE:
                if s in new:
                    new = unlink(new, s)
            new = fix_jsonld(new, gone_urls)
            if new != doc:
                touched += 1
                if not a.dry_run:
                    io.open(p, "w", encoding="utf-8", newline="").write(new)
            for g in gone_urls:
                if re.search(re.escape(g) + r'(?![\w-])', new):
                    left.append(f"{rel}: {g}")
    print(f"files unlinked: {touched}")
    for x in left:
        print("   STILL LINKED", x)

    if a.dry_run:
        return

    # 4. ledgers
    ver = jload("_decision_verification.json")
    for s, (_, why, src, *_r) in RETIRE.items():
        e = ver["results"].get(s)
        if e and e.get("status") != "retracted":
            e["status_before_retraction"] = e.get("status")
            e["status"] = "retracted"
            e["retracted"] = {"date": TODAY, "why": why, "source": src}
    jsave("_decision_verification.json", ver)
    for f in ("_decision_published.json", "_decision_first_recorded.json", "_fda_action_archive.json"):
        p = os.path.join(HERE, f)
        if not os.path.exists(p):
            continue
        j = jload(f)
        n = 0
        if isinstance(j, dict):
            for s in RETIRE:
                for k in (s, f"/fda-decision/{s}", f"fda-decision/{s}", f"https://www.pdufa.bio/fda-decision/{s}"):
                    if k in j:
                        j.pop(k)
                        n += 1
            for k in list(j):
                if isinstance(j[k], dict):
                    for s in RETIRE:
                        for kk in (s, f"/fda-decision/{s}", f"fda-decision/{s}"):
                            if kk in j[k]:
                                j[k].pop(kk)
                                n += 1
        if n:
            jsave(f, j)
        print(f"{f}: {n} entr(ies) pruned")
    # 2026-12-22: the hand-read goal-date ledger keys pages too; a retired page leaves it (test_decision_goal_manual).
    gm = jload("_decision_goal_dates_manual.json")
    n = sum(1 for s in RETIRE if gm.pop(s, None) is not None)
    if n:
        jsave("_decision_goal_dates_manual.json", gm)
    print(f"_decision_goal_dates_manual.json: {n} entr(ies) pruned")
    lp = os.path.join(HERE, "_sitemap_lastmod.json")
    raw = io.open(lp, encoding="utf-8").read()
    lm = json.loads(raw)
    n = sum(1 for s in RETIRE if lm.pop(f"pdufa_site_src/fda-decision/{s}/index.html", None) is not None)
    if n:
        io.open(lp, "w", encoding="utf-8", newline="").write(
            json.dumps(lm, indent=0, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f"_sitemap_lastmod.json: {n} entr(ies) pruned")
    ev = jload("_chart2026_events.json")
    keep = [e for e in ev if f"{e.get('ticker')}-{e.get('date')}" not in RETIRE]
    if len(keep) != len(ev):
        io.open(os.path.join(HERE, "_chart2026_events.json"), "w", encoding="utf-8").write(
            json.dumps(keep, indent=0, ensure_ascii=False))
    print(f"_chart2026_events.json: {len(ev) - len(keep)} removed")

    # 5. /corrections
    cor = jload("_corrections.json")
    pages = {e.get("page") for e in cor["entries"] if e.get("date") == TODAY}
    n = 0
    for e in cor["entries"]:                      # first pass wrote "A IRON FDA decision page ..."
        m = re.match(r"A ([A-Z]{1,6}) FDA decision page dated (\d{4}-\d{2}-\d{2}), labelled", e.get("was") or "")
        if e.get("date") == TODAY and m:
            e["was"] = f"A decision page for {m.group(1)} dated {m.group(2)}, labelled" + e["was"][m.end():]
    for s, (dst, why, src, *was) in RETIRE.items():
        page = f"/fda-decision/{s}"
        if page in pages:
            continue
        tk, d = s.split("-", 1)
        cor["entries"].append({"date": TODAY, "page": page,
                               "was": was[0] if was else f"A decision page for {tk} dated {d}, labelled as verified from an SEC filing.",
                               "now": why + " The page is retired and redirects to " + dst + ".",
                               "source": src})
        n += 1
    jsave("_corrections.json", cor)
    print(f"/corrections: {n} entr(ies) added")


if __name__ == "__main__":
    main()

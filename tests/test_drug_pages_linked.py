# -*- coding: utf-8 -*-
"""Drug pages are linked from the pages that list their FDA catalysts, and only from those.

SEO thread 2026-12-23: Google had crawled one /drug/ page of eleven inspected; no hub, /pdufa/ or /fda-decision/
page linked any drug page. link_drug_pages.py writes a DRUGLNK block from each drug page's own Catalyst history
(build_drug_pages.py). This asserts the render:

  1. every DRUGLNK link lands on an existing, indexable /drug/ page with its own canonical;
  2. on a /pdufa/ or /fda-decision/ page, every drug it names lists that page (or, for a decided /pdufa/ page, the
     decision page its banner names) among its own FDA catalysts: never another drug's page;
  3. every page links every drug page the generator computes for it now (no page left without its links);
  4. a drug page's Readout or Conference row never links an /fda-decision/ page (the Dec 11, 2026 Lilly readouts
     were shown as "Approved" with the Foundayo decision page).

Proven 2026-12-23: 0 -> pointed one GILD-2026-12-21 link at /drug/kladglo -> checks 2 and 3 fail -> restored -> 0;
0 -> deleted the block from /calendar -> check 3 fails -> restored -> 0; the pre-fix abemaciclib page fails check 4.
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import link_drug_pages as L  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
BLOCK = re.compile(r"<!--DRUGLNK:BEGIN-->(.*?)<!--DRUGLNK:END-->", re.S)
HIST = re.compile(r"<h2>Catalyst history</h2>(.*?)(?=<h2|<!--F13|<!--DRUGLD|<div class=\"legal\"|$)", re.S)


def _read(p):
    return io.open(p, encoding="utf-8", errors="replace").read()


def test_drug_pages_linked():
    owners = L.drug_map(SITE)
    assert owners, "no drug page lists an FDA catalyst page -- the Catalyst history markup changed"
    indexable = set()
    for p in glob.glob(os.path.join(SITE, "drug", "*", "index.html")):
        slug = os.path.basename(os.path.dirname(p))
        doc = _read(p)
        c = L.CANON.search(doc)
        if c and c.group(1).rstrip("/") == f"{L.BASE}/drug/{slug}" and not L.NOINDEX.search(doc[:20000]):
            indexable.add(slug)
    bad = []
    carried = 0
    for p in sorted(L.pages(SITE)):
        doc = _read(p)
        path = L.page_path(SITE, p)
        m = BLOCK.search(doc)
        if L.NOINDEX.search(doc[:20000]):
            if m:
                bad.append(f"{path} is noindex but carries drug links")
            continue
        # later build steps may add links of their own, so compare the drug pages linked, not the block's bytes
        want = set(re.findall(r'href="/drug/([^"/#?]+)"', L.block_for(path, L.BLOCK.sub("", doc), owners)))
        linked = set(L.DRUG_HREF.findall(doc))
        for s in sorted(want - linked):
            bad.append(f"{path} lists a catalyst of /drug/{s} but does not link that drug page")
        if not m:
            continue
        carried += 1
        slugs = re.findall(r'href="/drug/([^"/#?]+)"', m.group(1))
        for s in slugs:
            if s not in indexable:
                bad.append(f"{path} links /drug/{s}, which is missing, noindex or not its own canonical")
        if path.startswith(("/pdufa/", "/fda-decision/")) and "listed here" not in m.group(1):
            keys = {path}
            dm = L.DECBAN.search(doc)
            if dm:
                keys.add(dm.group(1))
            mine = {s for k in keys for s, _ in owners.get(k, [])}
            for s in slugs:
                if s not in mine:
                    bad.append(f"{path} names /drug/{s}, whose Catalyst history does not list it")
    assert carried > 100, f"only {carried} pages carry drug links -- link_drug_pages.py did not run"
    for p in glob.glob(os.path.join(SITE, "drug", "*", "index.html")):
        h = HIST.search(_read(p))
        if not h:
            continue
        for href in re.findall(r'<a class="row" href="(/fda-decision/[^"]+)"><span class="t">(?:Readout|Conference)',
                               h.group(1)):
            bad.append(f"/drug/{os.path.basename(os.path.dirname(p))}: a readout row links decision page {href}")
    assert not bad, f"{len(bad)} drug-link problem(s):\n  " + "\n  ".join(bad[:25])


if __name__ == "__main__":
    test_drug_pages_linked()
    print("OK")

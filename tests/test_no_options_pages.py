# -*- coding: utf-8 -*-
"""CI guard: no public page shows options-market pricing (implied moves, straddles, implied volatility).

WHY (2026-12-02): David, asked whether the options-pricing study should come off pdufa.bio: "Take it down". He had said
on Nov 26 to keep IV data off the site. Two things showed it: the /research/implied-vs-actual study
(build_implied_page.py) and a "Positioning before the decision" box on 181 /fda-decision pages
(inject_positioning_blocks.py), both rendered from implied_moves.json, which a local builder recomputes and commits.
Both scripts are deleted and the address 301s to /research. This fails if either comes back:

  1. the study page, or either script, exists again; the rebuild workflow calls either script;
  2. any served page (pdufa_site_src, minus .vercelignore'd backups, the api/ code and /corrections, whose entry
     for this removal names the study) carries a POSITIONING block,
     links the study, or prints the options sentence ("options priced a move", "Positioning before the decision");
  3. /research/implied-vs-actual is in an XML sitemap, or vercel.json lacks its permanent redirect to /research.

Plant (must FAIL): PLANT=block (a decision page with the old box).

    python tests/test_no_options_pages.py
"""
import fnmatch
import io
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
PATH = "/research/implied-vs-actual"
BAD = re.compile(r"<!--POSITIONING:|/research/implied-vs-actual|options priced a move|Positioning before the decision",
                 re.I)


def _ignored():
    pats = []
    p = os.path.join(SITE, ".vercelignore")
    if os.path.exists(p):
        pats = [ln.strip() for ln in io.open(p, encoding="utf-8") if ln.strip() and not ln.startswith("#")]
    return pats


def test_no_options_pages():
    bad = []
    for rel in ("build_implied_page.py", "inject_positioning_blocks.py",
                os.path.join("pdufa_site_src", "research", "implied-vs-actual", "index.html")):
        if os.path.exists(os.path.join(HERE, rel)):
            bad.append(f"{rel} exists again")
    wf = io.open(os.path.join(HERE, ".github", "workflows", "pdufa-rebuild.yml"), encoding="utf-8").read()
    for s in ("build_implied_page.py", "inject_positioning_blocks.py"):
        if re.search(r"run:.*" + re.escape(s), wf) or re.search(r"^\s+python " + re.escape(s), wf, re.M):
            bad.append(f"the rebuild workflow runs {s}")

    pats = _ignored()
    hits = []
    for root, dirs, files in os.walk(SITE):
        relroot = os.path.relpath(root, SITE)
        top = relroot.split(os.sep)[0]
        if top in ("api", "corrections") or any(fnmatch.fnmatch(part, pat) for part in relroot.split(os.sep) for pat in pats):
            dirs[:] = []
            continue
        for f in files:
            if not f.endswith((".html", ".txt", ".xml")) or any(fnmatch.fnmatch(f, pat) for pat in pats):
                continue
            p = os.path.join(root, f)
            t = io.open(p, encoding="utf-8", errors="replace").read()
            if os.environ.get("PLANT") == "block" and relroot.split(os.sep)[0] == "fda-decision" and not hits:
                t += '<!--POSITIONING:BEGIN--><b>Positioning before the decision</b><!--POSITIONING:END-->'
            if f.endswith(".xml"):
                if f"https://www.pdufa.bio{PATH}<" in t:
                    hits.append(os.path.join(relroot, f) + " (sitemap)")
            elif BAD.search(t):
                hits.append(os.path.join(relroot, f))
    if hits:
        bad.append(f"{len(hits)} served page(s) show options pricing or link the retired study, e.g. {hits[:5]}")

    v = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    if not any(r.get("source") == PATH and r.get("destination") == "/research" and r.get("permanent")
               for r in v.get("redirects", [])):
        bad.append(f"vercel.json has no permanent redirect {PATH} -> /research")
    assert not bad, "options pricing on public pages:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_no_options_pages()
    print("OK no options pricing on public pages")

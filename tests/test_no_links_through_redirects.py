# -*- coding: utf-8 -*-
"""CI guard: no served page links a URL that vercel.json redirects, and no redirect points at another redirect.

WHY (2026-12-06): 26 pages linked /ticker/SLS, /ticker/VKTX, /ticker/QNCX or a retired /drug alias, each a 308
to another page, and /company/sellas-life and /company/viking were two-hop chains. unredirect_internal_links.py
(rebuild step "Internal links skip redirects", after the last link writer and before the sitemap) rewrites them.
This fails if that step is lost or a later writer brings a redirected link back. /corrections and /changelog,
which name retired URLs as history, and pages that are themselves behind a redirect are exempt.

Plants (must FAIL): PLANT=link (a served page linking /ticker/SLS); PLANT=chain (a redirect to a redirect).

    python tests/test_no_links_through_redirects.py
"""
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import unredirect_internal_links as u  # noqa: E402


def _planted_site(kind):
    d = tempfile.mkdtemp()
    cfg = {"redirects": [{"source": "/ticker/SLS", "destination": "/sls", "permanent": True}]}
    if kind == "chain":
        cfg["redirects"].append({"source": "/company/sellas-life", "destination": "/ticker/SLS", "permanent": True})
    io.open(os.path.join(d, "vercel.json"), "w", encoding="utf-8").write(json.dumps(cfg, indent=1) + "\n")
    os.makedirs(os.path.join(d, "readouts"))
    body = '<a href="/ticker/SLS">SLS</a>' if kind == "link" else '<a href="/sls">SLS</a>'
    io.open(os.path.join(d, "readouts", "index.html"), "w", encoding="utf-8").write("<html>" + body + "</html>")
    return d


def test_unit():
    red = {"/a": "/b", "/b": "/c", "/x": "https://example.com/", "/l1": "/l2", "/l2": "/l1"}
    bad = []
    for path, want in (("/a", "/c"), ("/b", "/c"), ("/zzz", "/zzz"), ("/x", None), ("/l1", None)):
        if u.final(path, red) != want:
            bad.append(f"final({path}) = {u.final(path, red)!r}, expected {want!r}")
    doc = ('<link rel="canonical" href="https://www.pdufa.bio/a"><a class="r" href="/a#q">A</a>'
           '<a href="https://www.pdufa.bio/b/">B</a><a href="/x">X</a>')
    new, ch = u.fix_html(doc, red)
    want = ('<link rel="canonical" href="https://www.pdufa.bio/a"><a class="r" href="/c#q">A</a>'
            '<a href="https://www.pdufa.bio/c">B</a><a href="/x">X</a>')
    if new != want:
        bad.append(f"fix_html gave {new!r}")
    assert not bad, "\n".join(bad)


def test_built_site():
    plant = os.environ.get("PLANT")
    site = _planted_site(plant) if plant in ("link", "chain") else u.SITE
    try:
        pages, chains, _loops = u.run(site=site, check=True)
    finally:
        if site != u.SITE:
            shutil.rmtree(site, ignore_errors=True)
    bad = [f"{os.path.relpath(p, site)} links {o} (redirects to {n})" for p, ch in sorted(pages.items())
           for o, n in sorted(set(ch))][:20]
    bad += [f"vercel.json {s} -> {o} is itself redirected to {n}" for s, o, n in chains]
    assert not bad, "run python unredirect_internal_links.py:\n" + "\n".join(bad)


if __name__ == "__main__":
    fails = 0
    for t in (test_unit, test_built_site):
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            fails += 1
            print(f"FAIL {t.__name__}\n{e}")
    sys.exit(1 if fails else 0)

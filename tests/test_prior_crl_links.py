"""2026-12-25 (OMW): an open resubmission row that names its earlier complete response letter (_d.prior_crl)
links that decision page from its event page, and the page exists on the site."""
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "pdufa_site_src")


def rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def test_prior_crl_pages_exist_and_are_linked():
    n = 0
    for r in rows():
        d = r.get("_d") or {}
        c = d.get("prior_crl")
        if not c or r.get("type") != "PDUFA" or r.get("st") not in ("Upcoming", "Under review"):
            continue
        n += 1
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", c["date"]), r["id"]
        assert c["page"].startswith(f"/fda-decision/{r['t']}-"), r["id"]
        assert os.path.exists(os.path.join(SITE, c["page"].strip("/"), "index.html")), r["id"]
        slug = d.get("event_slug") or r["url"].rstrip("/").split("/")[-1]
        page = os.path.join(SITE, "pdufa", slug, "index.html")
        if os.path.exists(page):
            assert f'href="{c["page"]}"' in io.open(page, encoding="utf-8").read(), (r["id"], c["page"])
    assert n >= 8


def test_line_wording():
    import sys
    sys.path.insert(0, ROOT)
    import inject_prior_crl as m
    s = m.line({"date": "2026-01-30", "page": "/fda-decision/AQST-2026-02-02"})
    assert "January 30, 2026" in s and 'href="/fda-decision/AQST-2026-02-02"' in s
    assert m.line({"date": "2026-01-30", "page": "/fda-decision/NOPE-1999-01-01"}) == ""

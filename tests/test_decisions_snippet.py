"""/decisions snippet (2026-12-16): the description names the newest decision this page lists, and nothing else.

Bing's top query for /decisions, "fda approval decision biotech", had 0 clicks; the snippet now leads with the latest
decision. A snippet that names a different day, drug or outcome than the page's own newest row is fake news, so this
reads both off the published page and compares them.
"""
import html, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_hub_lede as b  # noqa: E402

PAGE = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")


def _doc():
    return open(PAGE, encoding="utf-8", errors="replace").read()


def test_description_names_the_newest_listed_decision():
    doc = _doc()
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', doc).group(1))
    m = re.match(r"Latest tracked decision: (?P<tk>\S+) (?P<drug>.+?) (?P<verb>approved|received a CRL) "
                 r"(?P<mon>[A-Z][a-z]{2}) (?P<d>\d{1,2}), (?P<y>\d{4})", desc)
    if not m:  # the counts-only fallback is allowed; it must not claim every FDA approval
        assert "Every FDA approval" not in desc
        return
    rows = b.parse(re.sub(re.escape(b.B) + ".*?" + re.escape(b.E), "", doc, flags=re.S))
    dated = [r for r in rows if r["iso"] and (r["approved"] != r["crl"])]
    newest = max(r["iso"] for r in dated)
    import datetime
    named = datetime.datetime.strptime(f"{m['mon']} {m['d']} {m['y']}", "%b %d %Y").date().isoformat()
    assert named == newest, f"snippet names {named}, not the newest listed decision {newest}"
    same = [r for r in dated if r["iso"] == named]
    assert same, f"snippet names {named}, a day with no decision listed"
    hit = [r for r in same if r["text"].startswith(m["tk"] + " ") and m["drug"].split(" ")[0] in r["text"]]
    assert hit, f"no row on {named} for {m['tk']} {m['drug']}"
    assert (m["verb"] == "approved") == hit[0]["approved"], "snippet outcome differs from the row"


def test_title_and_description_within_limits():
    doc = _doc()
    title = html.unescape(re.search(r"<title>([^<]*)</title>", doc).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', doc).group(1))
    assert len(title) <= 70 and len(desc) <= 158, (len(title), len(desc))
    assert "Every FDA approval" not in desc

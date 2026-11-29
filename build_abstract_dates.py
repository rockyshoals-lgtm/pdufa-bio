# -*- coding: utf-8 -*-
"""build_abstract_dates.py -- /conferences/abstract-dates: every upcoming abstract date across the meetings we track.

WHY (2026-11-29, OMW step 7): 26 /conference pages now carry the organiser's own abstract calendar (key_dates in
conferences.json, guarded by tests/test_conference_key_dates.py), but each one answers only for its own meeting.
People also search across meetings ("abstract deadlines 2027", "which oncology abstracts release next"), and no
page anywhere puts those dates in one dated list with the organiser's page beside each. This page is that list:

  * every key date whose day (or the organiser's part-of-a-month window) has not passed, in date order,
    split into abstract releases, submission deadlines and acceptance notices;
  * each row in the organiser's own words, linked to our meeting page and to the organiser page it was read on;
  * a lede and FAQ computed from the same rows (no typed dates), and FAQPage + BreadcrumbList JSON-LD.

Nothing is projected: a date the organiser gives only relative to the meeting ("1-2 weeks before the meeting") is
left on that meeting's own page and not placed on this timeline. Month-only dates keep the organiser's wording and
sort at the part of the month they name. Guard: tests/test_abstract_dates_page.py.

    python build_abstract_dates.py [--dry-run]
"""
import argparse
import calendar
import datetime as dt
import io
import json
import os
import re
import sys
from urllib.parse import urlparse

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

PAGE_REL = "conferences/abstract-dates"
PAGE_URL = "https://www.pdufa.bio/" + PAGE_REL
TEMPLATE = os.path.join(SITE, "conferences", "index.html")
MONF = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December"]
GROUPS = (("releases", "Abstract releases and embargo lifts", ("release", "lba_release", "titles", "embargo", "preview")),
          ("deadlines", "Submission windows and deadlines", ("submission_open", "submission_deadline", "lba_deadline")),
          ("notices", "Acceptance notices", ("notify",)))
CHIP = {"release": "Release", "lba_release": "LBA release", "titles": "Titles", "embargo": "Embargo", "preview": "Preview",
        "submission_open": "Opens", "submission_deadline": "Deadline", "lba_deadline": "LBA deadline", "notify": "Notice"}
PART = {"early": (1, 10), "mid": (11, 20), "late": (21, 0), "end of": (21, 0), "": (1, 0)}


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def slug(code):
    return code.replace(" ", "-")


def window(k):
    """(first, last) day an entry can fall on, from the organiser's own wording; None when it names no date."""
    if k.get("iso"):
        d = dt.date.fromisoformat(k["iso"])
        return d, d
    when = k.get("when") or ""
    m = re.match(rf"^Week of ({'|'.join(MONF)}) (\d{{1,2}}), (20\d\d)$", when)
    if m:
        d = dt.date(int(m.group(3)), MONF.index(m.group(1)) + 1, int(m.group(2)))
        return d, d + dt.timedelta(days=6)
    m = re.match(rf"^(Early|Mid|Late|End of)?[ -]?({'|'.join(MONF)}) (20\d\d)$", when)
    if m:
        y, mo = int(m.group(3)), MONF.index(m.group(2)) + 1
        a, b = PART[(m.group(1) or "").lower()]
        return dt.date(y, mo, a), dt.date(y, mo, b or calendar.monthrange(y, mo)[1])
    return None


def rows(confs, today):
    out = []
    for c in confs:
        if not c.get("key_dates") or not c.get("key_dates_source") or c["end"] < today.isoformat():
            continue
        for k in c["key_dates"]:
            if k.get("kind") == "meeting":
                continue
            w = window(k)
            if not w or w[1] < today:
                continue
            src = (k.get("source"), k.get("source_page")) if k.get("source") else \
                (c["key_dates_source"], c.get("key_dates_page") or "Dates to Know")
            out.append({"first": w[0], "last": w[1], "exact": bool(k.get("iso")), "when": k["when"], "what": k["what"],
                        "kind": k["kind"], "code": c["code"], "year": c["start"][:4], "name": c.get("name") or c["code"],
                        "src": src[0], "src_page": src[1], "read": c.get("key_dates_read") or ""})
    out.sort(key=lambda r: (r["first"], not r["exact"], r["code"], r["when"]))
    return out


def human(d):
    return f"{MONF[d.month - 1]} {d.day}, {d.year}"


def host(u):
    h = urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def tag(r):
    return f'{r["code"]} {r["year"]}'


def say(r):
    """'December 10, 2026, 00:05 CET: ESMO IO 2026, regular abstracts released' in the organiser's words."""
    return f'{r["when"]}: {tag(r)}, {r["what"][0].lower() + r["what"][1:]}'


def row_html(r):
    chip = CHIP.get(r["kind"], r["kind"])
    return (f'<div class="ad" data-kind="{esc(r["kind"])}" data-first="{r["first"].isoformat()}" '
            f'style="padding:9px 0;border-top:1px solid #1e3a63"><div style="display:flex;flex-wrap:wrap;gap:8px;'
            f'align-items:baseline"><span style="color:#e3ba5e;font-weight:700">{esc(r["when"])}</span>'
            f'<span style="font-size:11px;border:1px solid #294d80;border-radius:6px;padding:1px 6px;color:#9db3d4">'
            f'{esc(chip)}</span></div><div style="color:#cfe0f5;margin-top:2px"><a href="/conference/{esc(slug(r["code"]))}" '
            f'style="color:#eef4fc;font-weight:700">{esc(tag(r))}</a> &middot; {esc(r["what"])}</div>'
            f'<div style="font-size:12px;color:#7c93b6;margin-top:2px">Source: the organiser\'s <a href="{esc(r["src"])}" '
            f'rel="nofollow noopener" style="color:#6fb6ff">{esc(r["src_page"])}</a> page ({esc(host(r["src"]))})</div></div>')


def faq(rs, today):
    qa = []
    rel = [r for r in rs if r["kind"] in ("release", "lba_release")]
    if rel:
        a = say(rel[0]) + ", according to the organiser."
        if len(rel) > 1:
            a += " After that: " + "; ".join(say(r) for r in rel[1:3]) + "."
        qa.append(("When is the next medical conference abstract release?", a))
    dl = [r for r in rs if r["kind"] in ("submission_deadline", "lba_deadline")]
    if dl:
        qa.append(("Which conference abstract submission deadlines are coming up?",
                   "The next " + ("three" if len(dl) >= 3 else str(len(dl))) + ", each from the organiser's own page: "
                   + "; ".join(say(r) for r in dl[:3]) + "."))
    n = len({r["code"] for r in rs})
    qa.append(("Where do these abstract dates come from?",
               f"Each date was read on the organiser's own page for that meeting ({n} meetings here), and each row links "
               "that page and the day it was read is on the meeting's own pdufa.bio page. Dates the organiser gives only "
               "as part of a month are shown as given, times are as the organiser states them, and a date leaves this list "
               "the day after it passes. Organisers change dates, so check the organiser's page before you rely on one. "
               "pdufa.bio is not affiliated with any conference organiser."))
    return qa


def build(confs, today, tpl):
    rs = rows(confs, today)
    codes = sorted({r["code"] for r in rs})
    yrs = sorted({r["first"].year for r in rs}) or [today.year]
    span = f"{yrs[0]}-{str(yrs[-1])[2:]}" if yrs[-1] != yrs[0] else str(yrs[0])
    title = f"Conference Abstract Deadlines & Release Dates {span}"
    desc = (f"{len(rs)} upcoming abstract dates across {len(codes)} medical meetings: submission deadlines, acceptance "
            f"notices and abstract releases, each from the organiser's own page.")
    rel = next((r for r in rs if r["kind"] in ("release", "lba_release")), None)
    dl = next((r for r in rs if r["kind"] in ("submission_deadline", "lba_deadline")), None)
    lede = f"As of {human(today)}, {len(rs)} abstract dates are still ahead across {len(codes)} meetings."
    if rel:
        lede += f" The next abstract release is {tag(rel)}: {rel['when']}."
    if dl:
        lede += f" The next submission deadline is {tag(dl)}: {dl['when']}."
    secs = []
    for key, head, kinds in GROUPS:
        g = [r for r in rs if r["kind"] in kinds]
        body = "".join(row_html(r) for r in g) or '<div class="note" style="padding:9px 0">None ahead right now.</div>'
        secs.append(f'<h2 id="{key}">{esc(head)}</h2><div class="card" data-group="{key}"><div style="font-size:13.5px">'
                    f'{body}</div></div>')
    qa = faq(rs, today)
    faq_html = '<h2 id="faq">FAQ</h2>' + "".join(
        f'<div class="card"><b>{esc(q)}</b><div style="color:#9db3d4;font-size:14px;margin-top:6px">{esc(a)}</div></div>'
        for q, a in qa)
    lds = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
               {"@type": "ListItem", "position": 2, "name": "Conferences", "item": "https://www.pdufa.bio/conferences"},
               {"@type": "ListItem", "position": 3, "name": "Abstract dates", "item": PAGE_URL}]},
           {"@context": "https://schema.org", "@type": "FAQPage", "url": PAGE_URL,
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                           for q, a in qa]}]
    ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False, separators=(",", ":"))
                 .replace("</", "<\\/") + "</script>" for x in lds)

    # skeleton: the /conferences hub's head (CSS, fonts, icons), header and nav, and its site links + legal footer
    head, rest = tpl.split("</head>", 1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    head = re.sub(r"<!--(BC|DMOD):BEGIN-->.*?<!--\1:END-->", r"<!--\1:BEGIN--><!--\1:END-->", head, flags=re.S)
    head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{esc(title)} | pdufa.bio</title>", head, count=1, flags=re.S)
    for pat, val in ((r'(<meta name="description" content=")[^"]*(")', desc),
                     (r'(<meta property="og:description" content=")[^"]*(")', desc),
                     (r'(<meta property="og:title" content=")[^"]*(")', f"{title} | pdufa.bio"),
                     (r'(<link rel="canonical" href=")[^"]*(")', PAGE_URL),
                     (r'(<meta property="og:url" content=")[^"]*(")', PAGE_URL)):
        head = re.sub(pat, lambda m, v=val: m.group(1) + esc(v) + m.group(2), head, count=1)
    top = rest.split('<div class="bc">', 1)[0]
    tail = rest[rest.index("<!--SITELINKS:BEGIN-->"):] if "<!--SITELINKS:BEGIN-->" in rest else \
        rest[rest.index('<div class="legal">'):]
    main = (f'<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/conferences">Conferences</a> &rsaquo; Abstract dates</div>'
            f'<h1>Abstract deadlines and <span class="g">release dates</span>, {esc(span)}</h1>'
            f'<p class="sub fact" style="font-size:17px;color:#eef4fc" data-asof="{today.isoformat()}">{esc(lede)}</p>'
            '<p class="sub">Every upcoming abstract date for the medical meetings on our <a href="/conferences" '
            'style="color:#6fb6ff">conference calendar</a> whose organiser publishes one: when abstracts are due, when '
            'acceptance notices go out, and when the abstracts and late-breaking abstracts are released. Each row is in '
            'the organiser\'s own words and links the page it was read on. Facts, not advice.</p>'
            '<p class="note" style="font-size:13px;color:#9db3d4">Jump to: <a href="#releases" style="color:#6fb6ff">releases'
            '</a> &middot; <a href="#deadlines" style="color:#6fb6ff">deadlines</a> &middot; <a href="#notices" '
            'style="color:#6fb6ff">notices</a> &middot; <a href="#faq" style="color:#6fb6ff">FAQ</a></p>'
            + "".join(secs) + faq_html +
            '<p class="note" style="font-size:13px;color:#9db3d4;margin-top:18px">A meeting is listed when its organiser '
            'publishes an abstract calendar that we could read; some organisers publish none, or keep it behind a sign-in '
            'or a robot check. Dates the organiser states only relative to the meeting stay on that meeting\'s page. '
            'Abstract releases often carry company trial data, which is why this site tracks them; this page lists dates '
            'only and is not investment advice.</p> ')
    tail = re.sub(r"<b>Not affiliated with [^<]*</b>", "<b>Not affiliated with any conference organizer.</b>", tail, count=1)
    return head + ld + "</head>" + top + main + tail, rs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = eastern_today()
    confs = json.load(io.open(os.path.join(HERE, "conferences.json"), encoding="utf-8"))["conferences"]
    tpl = io.open(TEMPLATE, encoding="utf-8", errors="replace").read()
    page, rs = build(confs, today, tpl)
    p = os.path.join(SITE, PAGE_REL, "index.html")
    old = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    # blocks other builders inject (nav, freshness stamp, breadcrumbs, dateModified) are theirs: keep their content
    for mk in re.findall(r"<!--([A-Z_]+):BEGIN-->", old):
        mo = re.search(r"<!--" + mk + r":BEGIN-->.*?<!--" + mk + r":END-->", old, re.S)
        if mo and f"<!--{mk}:BEGIN-->" in page:
            page = re.sub(r"<!--" + mk + r":BEGIN-->.*?<!--" + mk + r":END-->", lambda _m: mo.group(0), page,
                          count=1, flags=re.S)
    if page != old and not a.dry_run:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="utf-8", newline="").write(page)
    print(f"/{PAGE_REL}: {len(rs)} upcoming dates across {len({r['code'] for r in rs})} meetings"
          f"{' (changed)' if page != old else ' (unchanged)'}{' (dry run)' if a.dry_run else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

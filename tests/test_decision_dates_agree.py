# -*- coding: utf-8 -*-
"""test_decision_dates_agree.py -- a decision page's title, h1 and chart give the same days as its key facts.

2026-12-24 (OMW red team of PR 867). Akeega (JNJ-2025-12-15) gave Dec 15 in its h1 and chart, Rybrevant Faspro
(JNJ-2025-12-18) Dec 18, and Lunsumio VELO (RHHBY-2025-12-22) Dec 22, while each page's title and key facts gave the
FDA's day. A page's address is the first US trading day on or after the news, which can be neither the FDA's day nor
the announcement. tests/test_chart_caption_fda_date.py checks the chart only where a dataset row holds the FDA's day;
this checks every decision page against its own key facts:

  1. the title's decision date is the FDA decision date (or, with none on record, the announcement day or the page day);
  2. every date in the h1 is the FDA's day, the announcement day or the page's day, and the page's day, where it is
     neither of the others, is called the first US trading day;
  3. the chart's decision-day marker says "FDA decision" only on the FDA's day, "announced" only on the announcement
     day, and otherwise "move day"; the chart caption's "FDA action" and "Announced"/"announced" dates are the key
     facts' days;
  4. the body's sentence "The FDA approved the application on ..." (or, on a CRL page, "The FDA issued a Complete
     Response Letter on ...") gives the FDA decision date.

Plants (each must FAIL): PLANT=h1 (Akeega's h1 back to its page day), PLANT=mark (Rybrevant Faspro's marker says
"announced 12/18/25"), PLANT=title (Lunsumio VELO's title says Dec 22), PLANT=body (Susvimo's FAQ says the FDA approved it on May 22).
"""
import datetime as dt
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def kv(doc, name):
    m = re.search(r'<div class="kv"><span>' + re.escape(name) + r'</span><b[^>]*>(.*?)</b></div>', doc)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else None


def iso_of(text):
    """Every date written in text, as ISO: 2025-12-12, Dec 12, 2025, December 12, 2025, 12/12/25."""
    out = set(re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", text))
    for mo, d, y in re.findall(r"\b([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", text):
        if mo in MON:
            out.add(f"{y}-{MON[mo]:02d}-{int(d):02d}")
    for m, d, y in re.findall(r"\b(\d{1,2})/(\d{1,2})/(\d{2})\b", text):
        out.add(f"20{y}-{int(m):02d}-{int(d):02d}")
    return out


def mdy(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.month}/{d.day}/{str(d.year)[2:]}"


def check(slug, doc):
    bad = []
    day = slug.rsplit("-", 3)[1:]
    day = "-".join(day)
    fv = kv(doc, "FDA decision date") or ""
    fda = fv if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fv) else None
    av = kv(doc, "Announced") or ""
    ann = av[:10] if re.match(r"\d{4}-\d{2}-\d{2}", av) else None
    known = {x for x in (fda, ann, day) if x}
    # 1. title
    t = re.search(r"<title>([^<]*)</title>", doc)
    tdates = iso_of(t.group(1)) if t else set()
    want_t = fda or ann or day
    if tdates and want_t not in tdates:
        bad.append(f"{slug}: title gives {sorted(tdates)}, key facts give {want_t}")
    # 2. h1
    h = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
    if h:
        ht = html.unescape(re.sub(r"<[^>]+>", "", h.group(1)))
        hd = iso_of(ht)
        stray = hd - known
        if stray:
            bad.append(f"{slug}: h1 gives {sorted(stray)}, not the FDA's, the announcement's or the page's day")
        if day in hd and day not in {fda, ann} and (fda or ann) and "trading day" not in ht:
            bad.append(f"{slug}: h1 gives the page's day {day} without calling it the trading day "
                       f"(FDA {fda}, announced {ann})")
        # an h1 may give only the announcement, if it says so ("announced Dec 15, 2026", "disclosed Feb 3, 2026")
        said = bool(ann and re.search(r"\b(?:announced|disclosed)\b[^()]{0,4}" , ht) and ann in hd)
        if fda and fda != day and hd and fda not in hd and not said:
            bad.append(f"{slug}: h1 gives {sorted(hd)} but not the FDA's day {fda}")
    # 3. chart marker and caption
    for m in re.finditer(r'text-anchor="end"[^>]*>(FDA decision|announced|move day|PDUFA) (\d{1,2}/\d{1,2}/\d{2})<', doc):
        lab, d = m.group(1), m.group(2)
        if d != mdy(day):
            bad.append(f"{slug}: chart marker '{lab} {d}' is not on the page's day {mdy(day)}")
        elif lab == "FDA decision" and fda and fda != day:
            bad.append(f"{slug}: chart marker calls {d} the FDA decision; the FDA acted {fda}")
        elif lab == "announced" and ann and ann != day:
            bad.append(f"{slug}: chart marker calls {d} the announcement; it was announced {ann}")
        elif lab == "announced" and not ann and fda and fda != day:
            pass
    # 4. the body's own statement of the FDA's action ("The FDA approved the application on ...")
    body = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", doc, flags=re.S)))
    out = kv(doc, "Outcome") or ""
    pat = (r"The FDA approved (?:the application|it) on ([A-Z][a-z]+ \d{1,2}, \d{4})" if "Approv" in out else
           r"The FDA issued (?:a|the) Complete Response Letter on ([A-Z][a-z]+ \d{1,2}, \d{4})" if "CRL" in out else None)
    if pat and fda:
        for m in re.finditer(pat, body):
            if fda not in iso_of(m.group(1)):
                bad.append(f"{slug}: body says the FDA acted {m.group(1)}; key facts give {fda}")
    for m in re.finditer(r'<div class="note">([^<]*)', doc):
        c = m.group(1)
        for d in re.findall(r"FDA action (\d{1,2}/\d{1,2}/\d{2})", c):
            if fda and d != mdy(fda):
                bad.append(f"{slug}: chart caption says FDA action {d}; key facts give {fda}")
        for d in re.findall(r"\b[Aa]nnounced (\d{1,2}/\d{1,2}/\d{2})", c):
            if ann and d != mdy(ann):
                bad.append(f"{slug}: chart caption says announced {d}; key facts give {ann}")
            if not ann and fda and d != mdy(day):
                bad.append(f"{slug}: chart caption says announced {d}, which no key fact gives")
    return bad


def load():
    pages = {}
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        pages[os.path.basename(os.path.dirname(p))] = io.open(p, encoding="utf-8", errors="replace").read()
    return pages


def plant(pages, which):
    if which == "h1":
        s = "JNJ-2025-12-15"
        pages[s] = re.sub(r"(<h1>.*? · )2025-12-12 \([^)]*\)(</h1>)", r"\g<1>2025-12-15\2", pages[s])
    elif which == "mark":
        s = "JNJ-2025-12-18"
        pages[s] = re.sub(r'(text-anchor="end"[^>]*>)move day 12/18/25<', r"\1announced 12/18/25<", pages[s])
    elif which == "title":
        s = "RHHBY-2025-12-22"
        pages[s] = re.sub(r"(<title>[^<]*?)Dec 19, 2025", r"\1Dec 22, 2025", pages[s])
    elif which == "body":
        s = "RHHBY-2025-05-22"
        pages[s] = pages[s].replace("The FDA approved the application on May 21, 2025", "The FDA approved the application on May 22, 2025")


if __name__ == "__main__":
    pages = load()
    if os.environ.get("PLANT"):
        plant(pages, os.environ["PLANT"])
    bad = [b for s, d in pages.items() for b in check(s, d)]
    if bad:
        print(f"FAIL -- {len(bad)} date disagreement(s) on {len({b.split(':')[0] for b in bad})} decision page(s):")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    print(f"OK -- {len(pages)} decision pages: title, h1 and chart give the key facts' days")

# -*- coding: utf-8 -*-
"""build_pdufa_ticker_index.py -- /pdufa/{TICKER} must never point a live catalyst at a dead one.

Red team, 2026-08-11, two days before Lantheus's decision: /pdufa/LNTH 308-redirected to the June
CRL for LNTH-2501 -- a different molecule -- while the API's canonical url for the UPCOMING Aug 13
MK-6240 event was that same /pdufa/LNTH. Anyone following the link for Thursday's decision landed
on June's rejection. Six tickers were affected (ARQT worst: same brand, different strength -- a
reader could conclude the 0.05% cream is approved when only the 0.3% is), and the mechanism will
recur forever: the bare-ticker redirects were CORRECT when written, because each ticker had one
finished story; they became wrong the day the same ticker got a new catalyst.

So this is a standing rule, run daily, not a repair:

  1. A bare /pdufa/{T} redirect to a decision page is allowed ONLY while ticker T has no upcoming
     PDUFA. The moment a new catalyst appears, the redirect is removed here.
  2. /pdufa/{T} then serves an INDEX of that ticker's PDUFA events -- upcoming first with drug,
     date and countdown, decided ones linking their own /fda-decision pages. One URL, one job:
     the audit's '/pdufa/{T} should behave like an index, not a redirect to whichever event
     happens to be first.'
  3. An existing bare-ticker page is left alone when its headline names ANY of the ticker's
     upcoming drugs by any of its name tokens (it is the live event page the calendar links --
     EXEL's page says 'XL092 with atezolizumab' while the dataset says 'Zanzalintinib (XL092)',
     same drug, different alias), and regenerated as an index when it names none of them
     (VTRS's page still headlined the drug approved in July; MRK's and PFE's still headlined
     the decided KEYTRUDA+Padcev event with different drugs now pending).

Drug-slugged redirects (/pdufa/LNTH-lnth-2501 -> the June decision) are untouched: they name a
specific finished event and remain correct forever.

ONE EVENT, ONE PAGE (design red team 2026-11-18, change 4). Four days before Capricor's Nov 22 decision the one
event had three pages: /pdufa/CAPR (the original event page, kept by rule 3 because its headline names
deramiocel), /pdufa/CAPR-deramiocel (the page the dataset, the calendar and the home cards link) and /ticker/CAPR
(the company hub, which alone carried the sourced dossier). They differed in depth, fonts and facts, and the home
page and the screener linked different ones. Ten tickers had the same split. So, on top of rules 1 to 3:

  4. The event's own page is the one the dataset row links (/pdufa/{T}-{drug}, built by build_pdufa_event_pages.py).
     A bare /pdufa/{T} is never a second page for an event that has one: rule 3 keeps it only for an upcoming drug
     with no page of its own.
  5. When /pdufa/{T} would list nothing but that one event (one upcoming goal, no past decision, nothing withdrawn,
     and no dataset row that links /pdufa/{T} itself), it is a 301 to the event's own page and its file is
     removed; rule 1 removes that redirect again the day a second event appears, and the index takes its place.
     Otherwise it is the index, and each upcoming row links the event's own page (it linked /calendar).
  6. An event page that loses its bare twin gets the twin's price chart markers, so refresh_event_page_currency.py
     (which runs after this step) draws the 120-day chart there, and the twin's ClinicalTrials.gov link.
  7. A decided event's bare twin that canonicalise_duplicate_event_pages.py DUPES names (INCY, INO, SMMT, IRD) is a
     301 to its drug-slug page too, while the ticker has no upcoming goal date (never once it is the ticker's index).
  8. Every index is linked from the ticker's hub and from each of its event pages (link_indexes()).
  retarget_event_links.py then points every link at a redirected URL at the page it lands on, and
  build_retail_pages.py puts a ticker's dossier on its event page (the hub keeps a pointer).
  tests/test_one_event_one_page.py holds all of it.

    python build_pdufa_ticker_index.py [--dry-run]
"""
import argparse, datetime as dt, html, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
VJ = os.path.join(SITE, "vercel.json")
BASE = "https://www.pdufa.bio"
# The market's day (RULE 1): the 21:00 UTC run can start after midnight UTC while it is still the evening before in
# New York, and a UTC date would retire a ticker's bare page (or count down) a day early. retarget_event_links.py and
# tests/test_one_event_one_page.py use the same Eastern date.
try:
    from zoneinfo import ZoneInfo
    TODAY = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
except Exception:  # noqa: BLE001
    TODAY = dt.date.today().isoformat()
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def no_goal(r):
    """2026-11-27: a row whose sponsor states no FDA goal date (_d.goal_date "not announced", David's ruling 11-10)
    carries a sort key in "d", not a date; it must never print as "Q2 2027"."""
    return str(((r or {}).get("_d") or {}).get("goal_date") or "").lower() == "not announced"


def when(r):
    if no_goal(r):
        e = str((((r or {}).get("_d") or {}).get("expected_decision") or {}).get("when") or "")
        return "Goal date not announced" + (f"; sponsor expects a decision in {e}" if e else "")
    return label(r)


def label(r):
    """A row's goal at its own precision. 2026-12-26 (red team, PR 982): a year-precision row is the year, never a
    quarter; AstraZeneca's efzimfotase goal ("first half of 2027", _d.goal_date "H1 2027 ...") printed "Q2 2027",
    narrower than the sponsor's words. A stated half is shown with the year."""
    dp = r.get("dp") or "day"
    if dp == "year":
        half = str(((r or {}).get("_d") or {}).get("goal_date") or "")[:2].upper()
        y = str(r["d"])[:4]
        if half == "H1":
            return f"first half of {y}"
        if half == "H2":
            return f"second half of {y}"
        return y
    return pretty(r["d"], dp)


def pretty(d, dp="day"):
    y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
    if dp == "day":
        return f"{MONTHS[m-1]} {day}, {y}"
    if dp == "month":
        return f"{MONTHS[m-1]} {y}"
    if dp == "year":
        return str(y)
    return f"Q{(m-1)//3+1} {y}"


SHELL = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<link rel="preload" href="/fonts/SpaceGrotesk-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--bg:#0b1017;--line:#1f2a3c;--mut2:#8fa3bd;--gold:#e8b44c}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:#dfe9f7;
font:15px/1.65 "IBM Plex Mono",ui-monospace,monospace}}
.wrap{{max-width:880px;margin:0 auto;padding:18px 16px 60px}}
.top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}}
.brand{{font-family:"Space Grotesk",sans-serif;font-weight:700;font-size:20px;color:#fff;
text-decoration:none}}.brand b{{color:var(--gold)}}
.nav a{{color:var(--mut2);text-decoration:none;margin-left:14px;font-size:13px}}
h1{{font-family:"Space Grotesk",sans-serif;font-size:26px;margin:0 0 6px}}
h2{{font-family:"Space Grotesk",sans-serif;font-size:17px;margin:26px 0 8px}}
.row{{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;padding:11px 0;
border-top:1px solid var(--line);color:inherit;text-decoration:none}}
.row:hover{{background:#141d2d}}
.t{{font-weight:600}}.d{{color:var(--mut2);font-size:13.5px}}
.ok{{color:#46d17f}}.bad{{color:#ff8f6b}}.up{{color:var(--gold);font-weight:700}}
a.lit{{color:#9ec5ff}}
.legal{{margin-top:40px;padding-top:14px;border-top:1px solid var(--line);color:var(--mut2);
font-size:12px;line-height:1.7}}
</style></head><body><div class="wrap">
<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>
<div class="nav"><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a>
<a href="/readouts">Readouts</a></div></div>
<h1>{h1}</h1>
{body}
<div class="legal">Facts and dates only; not investment advice. Verify against primary FDA, SEC
and company filings. pdufa.bio is not affiliated with the FDA.</div>
</div></body></html>
"""


def own_page(r, t):
    """The event's own page: the /pdufa/ page its dataset row links, when that is not the bare /pdufa/{T} and exists."""
    u = str(r.get("url") or "").split("#")[0].split("?")[0].rstrip("/")
    if re.match(r"^/pdufa/[A-Za-z0-9.\-]+$", u) and u != f"/pdufa/{t}" \
            and os.path.exists(os.path.join(SITE, *u.strip("/").split("/"), "index.html")):
        return u
    return None


CHART = re.compile(r"<!--EVRUNUP:B(?::[A-Z0-9.\-]+)?-->|<h2>[A-Z0-9.\-]+ run-up into the PDUFA \(last ~120 days\)</h2>")


def carry_chart(twin, dest, t):
    """Rule 6: the twin drew the event's 120-day price chart; its page now gets the (empty) markers, before its Key
    facts, and refresh_event_page_currency.py draws them. Idempotent."""
    if not CHART.search(twin):
        return False
    p = os.path.join(SITE, *dest.strip("/").split("/"), "index.html")
    doc = open(p, encoding="utf-8", errors="replace").read()
    if "<!--EVRUNUP:B" in doc:
        return False
    at = doc.find("<h2>Key facts</h2>")
    if at < 0:
        return False
    open(p, "w", encoding="utf-8").write(doc[:at] + f"<!--EVRUNUP:B:{t}--><!--EVRUNUP:E-->" + doc[at:])
    return True


REGISTRY = re.compile(r'<a href="(https://clinicaltrials\.gov/study/(NCT\d{8}))"[^>]*>NCT\d{8}</a>')
KV = re.compile(r'<div class="kv"><span>[^<]*</span><b>.*?</b></div>', re.S)


def carry_registry(twin, dest):
    """Rule 6 too: the twin's Key facts named the event's ClinicalTrials.gov record, which the drug-slug page does not
    (the red team found eight NCT links that the change would otherwise have dropped). The link is carried into the
    event page's Key facts; the twin's status words beside it ("active", designations) are not, because they were
    true on the day that page was built. Idempotent."""
    m = re.search(r'<span>ClinicalTrials\.gov</span><b>(.*?)</b>', twin, re.S)
    reg = REGISTRY.search(m.group(1)) if m else None
    if not reg:
        return False
    p = os.path.join(SITE, *dest.strip("/").split("/"), "index.html")
    doc = open(p, encoding="utf-8", errors="replace").read()
    if reg.group(2) in doc:
        return False
    at = doc.find('<h2>Key facts</h2><div class="card">')
    if at < 0:
        return False
    pos = at + len('<h2>Key facts</h2><div class="card">')
    while True:
        k = KV.match(doc, pos)
        if not k:
            break
        pos = k.end()
    row = (f'<div class="kv"><span>ClinicalTrials.gov</span><b><a href="{reg.group(1)}" rel="nofollow noopener" '
           f'target="_blank">{reg.group(2)}</a></b></div>')
    open(p, "w", encoding="utf-8").write(doc[:pos] + row + doc[pos:])
    return True



def short_name(s, n):
    """A drug name that fits n characters without stopping mid-word or leaving a bracket open.

    /pdufa/BBIO's title read "Oral infigratinib - achondroplasia in ch" and its description ended "(PR," because
    the row name was cut at a fixed length (2026-12-07). Drop a trailing parenthetical first, then anything after
    " - ", then whole words, so what remains is a name the sponsor actually wrote."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    s2 = re.sub(r"\s*\([^()]*\)\s*$", "", s).strip(" -,;:")
    if len(s2) <= n:
        return s2
    s3 = s2.split(" - ")[0].strip(" -,;:")
    if len(s3) <= n:
        return s3
    # a name in brackets ("Reblozyl (luspatercept)") ends cleaner than a phrase cut between words
    if ")" in s3[:n]:
        return s3[:s3[:n].rfind(")") + 1]
    cut = s3[:n + 1].rsplit(" ", 1)[0].rstrip(" -,;:(")
    if cut.count("(") > cut.count(")"):
        cut = cut[:cut.rfind("(")].rstrip(" -,;:")
    return cut or s3[:n]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    src = open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])

    # decided facts from the archive for the index's history section
    arch = {}
    darch = os.path.join(SITE, "decisions", "index.html")
    if os.path.exists(darch):
        dh = open(darch, encoding="utf-8", errors="replace").read()
        for m in re.finditer(
                r'href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</a>', dh, re.S):
            # a provenance badge (badge_decision_provenance.py, change 5) is a mark on the row, not its drug name
            txt = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<!--PV:B-->.*?<!--PV:E-->", "", m.group(3), flags=re.S)))
            oc = ("Approved" if re.search(r"\bapproved\b", txt, re.I)
                  else "CRL" if re.search(r"\bcrl\b|complete response", txt, re.I) else "")
            body = re.split(r"(?:Approved|CRL|Complete Response Letter)\s*:?\s*", txt, maxsplit=1)
            drug = re.sub(r"\s+", " ", body[1]).strip(" :") if len(body) > 1 else ""
            # /decisions puts the row's evidence tier where it has no drug name ("source-verified", "price-only",
            # "primary-sourced"); that is no drug, and an index row named "source-verified" says something false
            if drug.lower() in ("source-verified", "price-only", "primary-sourced"):
                drug = ""
            arch.setdefault(m.group(1), []).append((m.group(2), oc, drug))

    up_by, all_by = {}, {}
    for r in rows:
        if r.get("type") != "PDUFA" or not r.get("t"):
            continue
        t = str(r["t"]).upper()
        all_by.setdefault(t, []).append(r)
        if str(r.get("st", "")).lower() not in ("decided", "withdrawn") and str(r.get("d", "")) >= TODAY:
            up_by.setdefault(t, []).append(r)

    wd_by = {}
    for r in rows:
        if r.get("type") == "PDUFA" and r.get("t") and str(r.get("st", "")).lower() == "withdrawn":
            wd_by.setdefault(str(r["t"]).upper(), []).append(r)

    # 4 + 5. the page each upcoming event owns, and the tickers whose bare URL becomes a redirect to it
    sole = {t: own_page(ups[0], t) for t, ups in up_by.items()
            if len(ups) == 1 and own_page(ups[0], t) and not arch.get(t) and not wd_by.get(t)
            and not any(str(r.get("url") or "") == f"/pdufa/{t}" for r in all_by.get(t, []))}
    # 7. a bare page the duplicate map names as the twin of the same ticker's drug-slug page (a decided event whose
    #    two pages were both kept: /pdufa/INCY still counted down to a goal date the drug-slug page records as
    #    decided) is retired the same way while the ticker has no upcoming goal; rule 1 drops the redirect again
    #    the day it has one, and the bare URL becomes the ticker's index
    #    A bare page that is already the ticker's index is never retired this way: once the ticker has had another
    #    goal date it holds that decision too, and a redirect to the old twin would hide it.
    try:
        from canonicalise_duplicate_event_pages import DUPES, is_ticker_index
    except ImportError:
        DUPES, is_ticker_index = {}, (lambda slug, doc: True)

    def _bare_doc(t):
        q = os.path.join(SITE, "pdufa", t, "index.html")
        return open(q, encoding="utf-8", errors="replace").read() if os.path.exists(q) else ""
    twins = {d: f"/pdufa/{pr}" for d, pr in DUPES.items()
             if re.match(r"^[A-Z]{1,6}$", d) and pr.startswith(d + "-") and d not in up_by
             and os.path.exists(os.path.join(SITE, "pdufa", pr, "index.html"))
             and not is_ticker_index(d, _bare_doc(d))}
    retire = dict(twins)
    retire.update(sole)

    # 1. redirect hygiene (a bare redirect stays only where rule 5 wants it, with its destination)
    cfg = json.load(open(VJ, encoding="utf-8"))
    kept, dropped, added = [], [], []
    for rd in cfg.get("redirects", []):
        m = re.match(r"^/pdufa/([A-Z]{1,6})$", str(rd.get("source", "")))
        if (m and m.group(1) in up_by and rd.get("destination") != sole.get(m.group(1))) or \
                (m and m.group(1) in twins and rd.get("destination") != twins[m.group(1)]):
            dropped.append(rd["source"])
            continue
        kept.append(rd)
    have = {str(rd.get("source")) for rd in kept}
    for t, dest in sorted(retire.items()):
        if f"/pdufa/{t}" not in have:
            kept.append({"source": f"/pdufa/{t}", "destination": dest, "permanent": True})
            added.append(f"/pdufa/{t} -> {dest}")
    if (dropped or added) and not a.dry_run:
        cfg["redirects"] = kept
        json.dump(cfg, open(VJ, "w", encoding="utf-8"), indent=1)
    print(f"stale bare-ticker redirects removed: {len(dropped)} {dropped}")
    print(f"bare-ticker redirects to the one event's own page added: {len(added)} {added}")
    retired = 0
    for t, dest in sorted(retire.items()):
        p = os.path.join(SITE, "pdufa", t, "index.html")
        if os.path.exists(p):
            if not a.dry_run:
                if t in sole:
                    _tw = open(p, encoding="utf-8", errors="replace").read()
                    carry_chart(_tw, dest, t)
                    carry_registry(_tw, dest)
                os.remove(p)
                try:
                    os.rmdir(os.path.dirname(p))   # an empty page directory trips tests/test_no_sync_artefacts.py
                except OSError:
                    pass                           # it still holds the page's og.png; that file stays served
            retired += 1
    print(f"bare pages retired behind a redirect: {retired}")

    # 2 + 3. index pages
    STOP = {"the", "with", "plus", "and", "for", "cream", "tablet", "tablets", "capsule",
            "capsules", "injection", "oral", "dose", "low", "high", "weekly", "daily", "patch",
            "gel", "solution", "spray", "extended", "release", "acid", "sodium", "hydrochloride"}
    written = kept_pages = 0
    # 2026-10-09 (audit P0, MRK I-DXd): a ticker whose only upcoming event was WITHDRAWN dropped out
    # of up_by, so its generated index page was never rewritten and kept "1 upcoming ... Oct 10".
    # A generated index (h1 "{T} FDA decision dates") is now rebuilt for every ticker with a PDUFA
    # row, upcoming or not; withdrawn applications get their own dated section.
    for t in all_by:
        if t in up_by:
            continue
        pp = os.path.join(SITE, "pdufa", t, "index.html")
        if os.path.exists(pp) and f"<h1>{t} FDA decision dates</h1>" in open(pp, encoding="utf-8", errors="replace").read():
            up_by[t] = []
    for t, ups in sorted(up_by.items()):
        if t in sole:
            continue
        ups.sort(key=lambda r: r["d"])
        dated = [r for r in ups if not no_goal(r)]
        nearest = (dated or ups)[0] if ups else None
        drug0 = str(nearest.get("name") or "") if nearest else ""
        # any name token of ANY upcoming drug counts: pages may use an alias the dataset
        # doesn't lead with (EXEL: page 'XL092', dataset 'Zanzalintinib (XL092)')
        toks = {w for r in ups
                for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*",
                                    str(r.get("name") or "").lower())
                if len(w) >= 3 and w not in STOP and not w.isdigit()}
        p = os.path.join(SITE, "pdufa", t, "index.html")

        if os.path.exists(p) and ups:
            existing = open(p, encoding="utf-8", errors="replace").read()
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", existing, re.S)
            h1t = html.unescape(re.sub(r"<[^>]+>", " ", h1.group(1))).lower() if h1 else ""
            h1toks = set(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", h1t))
            # Audit 2026-09-05 (0800 slot) P1-5: /pdufa/CORT said "Decided: Approved March
            # 25, 2026 ... no longer an upcoming decision" and, lower down, "1 business days
            # to decision ... FDA decision expected July 11, 2026" -- the ROSELLA page kept
            # by the token rule because the NEW catalyst (GRACE, Cushing's, Dec 17) is the
            # same molecule. A page that declares itself decided is not the live event page,
            # whatever its headline names; it is regenerated as the index.
            self_decided = ("no longer an upcoming decision" in existing
                            or "<!--DECBAN:BEGIN-->" in existing)
            # rule 4: only for an upcoming drug that has no page of its own; otherwise this page is its twin
            named = [r for r in ups if {w for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*",
                                                              str(r.get("name") or "").lower())
                                        if len(w) >= 3 and w not in STOP and not w.isdigit()} & h1toks]
            if toks & h1toks and not self_decided and not all(own_page(r, t) for r in named):
                kept_pages += 1
                continue          # live event page already about a currently-upcoming drug
            for r in named:
                if own_page(r, t) and not a.dry_run:
                    carry_chart(existing, own_page(r, t), t)
                    # one drug named: the twin's trial record is that drug's. Not when the twin is a decided
                    # page (2026-12-30): its record is the decided application's trial, and the upcoming row is
                    # another application (Biofrontera's sBCC trial NCT02144077 was carried onto the Aug 5, 2027
                    # actinic keratosis sNDA page).
                    if len(named) == 1 and not self_decided:
                        carry_registry(existing, own_page(r, t))

        evs = []
        for r in ups:
            days = (dt.date.fromisoformat(r["d"]) - dt.date.fromisoformat(TODAY)).days \
                if re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d"))) else None
            # 2026-11-19 (David: "Fix the countdowns"): the count is baked at build time in Eastern, so a page served the
            # day after a rebuild said "in 4 days" while the header above it said "in 3 days". data-due lets the
            # freshness script (build_freshness_stamp.py) recount at view time, the header's way; the baked text is the
            # fallback for crawlers and readers without script, and uses the script's words so nothing flickers.
            cd = (f'<span class="up" data-due="{esc(r["d"])}">'
                  f'{"today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"}</span>'
                  if days is not None and (r.get("dp") or "day") == "day" and days >= 0 else "")
            evs.append(f'<a class="row" href="{esc(own_page(r, t) or "/calendar")}"><span class="t">'
                       f'{esc(when(r))} {cd}</span>'
                       f'<span class="d">{esc(str(r.get("name") or ""))[:70]}</span></a>')
        hist = "".join(
            f'<a class="row" href="/fda-decision/{t}-{d}"><span class="t">{esc(pretty(d))} '
            + (f'<span class="ok">&#10003; Approved</span>' if oc == "Approved"
               else f'<span class="bad">CRL</span>' if oc == "CRL" else "")
            + f'</span><span class="d">{esc(drug)[:70]}</span></a>'
            for d, oc, drug in sorted(arch.get(t, []), reverse=True))

        wds = sorted(wd_by.get(t, []), key=lambda r: str((r.get("_d") or {}).get("withdrawn_date") or ""), reverse=True)
        wd_html = "".join(
            f'<a class="row" href="{esc(str(r.get("url") or "/calendar"))}"><span class="t">'
            f'{esc(pretty(str((r.get("_d") or {}).get("withdrawn_date"))[:10]))} <span class="bad">Withdrawn</span></span>'
            f'<span class="d">{esc(str(r.get("name") or ""))[:70]}, before its {esc(pretty(r["d"]))} goal date</span></a>'
            for r in wds if re.match(r"^\d{4}-\d{2}-\d{2}$", str((r.get("_d") or {}).get("withdrawn_date") or "")[:10]))
        if ups:
            nd = len(ups) - len(dated)
            if dated:
                lede = (f"{t} has {len(dated)} upcoming FDA decision date"
                        f"{'s' if len(dated) != 1 else ''}; the nearest is "
                        f"{esc(label(nearest))} for "
                        f"{esc(short_name(drug0, 60))}.")
                if nd:
                    lede += (f" {nd} more application{'s are' if nd != 1 else ' is'} under FDA review with no goal "
                             f"date announced.")
            else:
                lede = (f"{t} has {nd} application{'s' if nd != 1 else ''} under FDA review with no goal date "
                        f"announced.")
        else:
            lede = f"{t} has no FDA decision date ahead on the pdufa.bio calendar."
        if wds:
            lede += (f" {len(wds)} application{'s were' if len(wds) != 1 else ' was'} withdrawn by the sponsor "
                     f"before a decision; {'they are' if len(wds) != 1 else 'it is'} listed below.")
        lede += ((f" {len(arch.get(t, []))} past decision"
                  f"{'s are' if len(arch.get(t, [])) != 1 else ' is'} on record below, each on "
                  f"its own page." if arch.get(t) else "")
                 + " One event, one page: past decisions never share a URL with a live catalyst.")
        body = (f'<p style="color:var(--mut2);max-width:74ch">{lede}</p>'
                f'<p><a class="lit" href="/ticker/{t}">{t} catalyst hub</a> &middot; '
                f'<a class="lit" href="/calendar">full calendar</a></p>'
                + ("<h2>Upcoming</h2>" + "".join(evs) if evs else "")
                + ("<h2>Withdrawn before a decision</h2>" + wd_html if wd_html else "")
                + ("<h2>Decided</h2>" + hist if hist else ""))
        page = SHELL.format(
            title=(f"{t} PDUFA Dates: {esc(short_name(drug0, 40))} &amp; History | pdufa.bio" if ups
                   else f"{t} FDA Decision History and PDUFA Dates | pdufa.bio"),
            desc=esc((f"{t}'s FDA decision dates: {when(nearest)}"
                      f" for {short_name(drug0, 50)}, plus every past decision with its outcome." if dated else
                      f"{t}: {len(ups)} application{'s' if len(ups) != 1 else ''} under FDA review with no goal date "
                      f"announced, plus every past decision with its outcome." if ups else
                      f"{t} has no FDA decision date ahead. Every past {t} FDA decision with its outcome"
                      + (", and applications withdrawn before a decision." if wds else "."))[:158]),
            canon=f"{BASE}/pdufa/{t}", h1=f"{t} FDA decision dates", body=body)
        if not a.dry_run:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(page)
        written += 1
        print(f"  index -> /pdufa/{t}  (nearest: {nearest['d'] if nearest else 'none'} {drug0[:40]})")

    print(f"indexes written: {written}; healthy event pages left alone: {kept_pages}")
    if not a.dry_run:
        print(f"links to the ticker's index: {link_indexes()} page(s) updated")
    return 0


IDX_B, IDX_E = "<!--TIDX:B-->", "<!--TIDX:E-->"
IDX_BLOCK = re.compile(re.escape(IDX_B) + ".*?" + re.escape(IDX_E), re.S)


def link_indexes():
    """Rule 8. Every ticker index is linked from the ticker's hub and from each of the ticker's own event pages. The
    surfaces that used to reach the index (the home board, the screener, the condition pages, /fda-decisions-today)
    link the event's own page since change 4, and the red team's run left the indexes linked from the HTML sitemap
    alone (ten were already so on main). A marker-bounded line, removed again when the ticker has no index."""
    pd = os.path.join(SITE, "pdufa")
    idx = set()
    for d in os.listdir(pd):
        q = os.path.join(pd, d, "index.html")
        if re.match(r"^[A-Z][A-Z0-9.]{0,6}$", d) and os.path.exists(q) and \
                f"<h1>{d} FDA decision dates</h1>" in open(q, encoding="utf-8", errors="replace").read():
            idx.add(d)
    targets = []
    for d in sorted(os.listdir(pd)):
        m = re.match(r"^([A-Z][A-Z0-9.]{0,6})-", d)
        if m:
            targets.append((m.group(1), os.path.join(pd, d, "index.html"), ("<h2>FAQ</h2>", '<div class="legal"')))
    td = os.path.join(SITE, "ticker")
    for d in sorted(os.listdir(td)):
        targets.append((d, os.path.join(td, d, "index.html"), ('<div class="legal"', "<footer")))
    n = 0
    for t, q, anchors in targets:
        if not os.path.exists(q):
            continue
        doc = open(q, encoding="utf-8", errors="replace").read()
        new = IDX_BLOCK.sub("", doc)
        if t in idx:
            line = (f'{IDX_B}<p class="sub" style="margin:14px 0"><a href="/pdufa/{t}">Every {esc(t)} FDA decision '
                    f'date, past and upcoming &rarr;</a></p>{IDX_E}')
            for anchor in anchors:
                if anchor in new:
                    new = new.replace(anchor, line + anchor, 1)
                    break
        if new != doc:
            open(q, "w", encoding="utf-8").write(new)
            n += 1
    return n


if __name__ == "__main__":
    sys.exit(main())

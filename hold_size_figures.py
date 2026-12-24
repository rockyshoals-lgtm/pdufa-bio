# -*- coding: utf-8 -*-
"""hold_size_figures.py -- hold every published figure that rests on an unmeasured market-cap tier.

2026-12-24. The run-up study (pdufa_runup_bifrost_v2.csv, 1,165 FDA decisions) gives each decision a market-cap tier
(Nano / Micro / Small / Mid / Large). When the hold began, only 64 rows carried a market cap measured at the decision's
eve date (a number in the `mcap` column, from backfill_runup_mcap_tier.py), 953 held a size word ("micro", "large", ...)
copied from an older file, and 148 carried a tier with no market cap on record. With Amneal's 16 rows measured from SEC
share counts the split is 80 / 939 / 146. Some of those labels are badly wrong: Amneal is labeled
Micro while worth $2-4B, argenx Mid while worth $18-35B. Every by-size median the site printed (the cohort chips, the
by-size tables, the market-cap study) was computed over those labels.

Until the tiers are re-measured at each decision date from SEC filings, this step takes those figures down. It runs in
the rebuild after every builder that writes them (refresh_cohort_figures.py, build_cap_study_page.py,
build_runup_by_year.py, build_home_board.py, build_hub_faq.py, build_decision_page.py via the outcome step, ...) and
before the CI guards, so no held figure survives a rebuild. tests/test_size_figures_held.py checks the render.

Driven by _size_hold.json: {"held": true, "since": ..., "reason": ...}. With held false, or the file absent, this
script does nothing, so un-holding is one line. What comes back by itself on the next rebuild once un-held: the home
chips and decision-page cohort lines and tiers (build_home_board.py, build_decision_page.py for new pages),
/runup-by-year (rebuilt whole), the dataset's cohort fields (refresh_cohort_figures.py) and the market-cap study page
(build_cap_study_page.py rebuilds it from the copy kept in _size_hold_stash/). The removed /pdufa cohort cards, the
/learn by-size table and the explainer sentences are re-added by hand from the re-measured study, since their
figures will change anyway.

What is NOT held, because it does not rest on the study's tiers:
  * the "Market-cap tier" on /pdufa event pages, drug pages and home cards: the dataset row's cap, recorded when the
    row was added (a size at tracking, labelled as such), not an event-date tier from the study;
  * the conference run-up study (its own point-in-time caps; held separately since 2026-12-24 by
    hold_conference_size_figures.py, _conference_size_hold.json) and the readout study;
  * every figure that does not use size (run-up and decision-day medians overall and by year, single-decision moves).

    python hold_size_figures.py [--dry-run]
"""
import argparse
import csv
import glob
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
FLAG = os.path.join(HERE, "_size_hold.json")
CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
STASH = os.path.join(HERE, "_size_hold_stash")
CAP_REL = os.path.join("research", "pdufa-stock-run-up-by-market-cap", "index.html")
STUDY_URL = "/research/pdufa-stock-run-up-by-market-cap"
SKIP = re.compile(r"(^|[\\/])_|bak")

PENDING = "Being re-measured"
HELD_TEXT = ("Figures by company size are held while the company sizes in our run-up study are re-measured at each "
             "decision date from SEC filings. They return once that is done and checked.")
HELD_HTML = ("Figures by company size are held while the company sizes in our run-up study are re-measured at each "
             f"decision date from SEC filings (<a href=\"{STUDY_URL}\">why</a>). They return once that is done and checked.")


def flag():
    try:
        return json.load(io.open(FLAG, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def is_held():
    return bool(flag().get("held"))


def tier_short(m):
    m = float(m)
    return ("Nano" if m < 50e6 else "Micro" if m < 300e6 else "Small" if m < 2e9 else "Mid" if m < 10e9 else "Large")


def measured():
    """(TICKER, YYYY-MM-DD) -> tier word, for study rows whose market cap was measured at the eve date (a number in
    `mcap`). Every other row's tier is a copied label or has no figure on record."""
    out = {}
    try:
        rows = csv.DictReader(io.open(CSVF, encoding="utf-8-sig", errors="replace"))
        for r in rows:
            try:
                m = float(r.get("mcap") or "")
            except ValueError:
                continue
            if m > 0:
                out[(r["ticker"].strip().upper(), r["pdufa_date"][:10])] = tier_short(m)
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------ html helpers
def balanced_end(h, start):
    """End index of the element whose opening tag starts at h[start], counting nested tags of the same name."""
    m = re.match(r"<([a-zA-Z][\w-]*)", h[start:])
    if not m:
        return -1
    tok = re.compile(r"<(/?)" + re.escape(m.group(1)) + r"\b[^>]*?(/?)>", re.I)
    depth = 0
    for t in tok.finditer(h, start):
        if t.group(2):
            continue
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return t.end()
    return -1


def drop_elements(h, opener):
    """Remove every element whose opening tag matches the regex `opener` (balanced). Returns (html, count)."""
    rx = re.compile(opener)
    n = 0
    pos = 0
    while True:
        m = rx.search(h, pos)
        if not m:
            break
        end = balanced_end(h, m.start())
        if end < 0:
            pos = m.end()
            continue
        h = h[:m.start()] + h[end:]
        pos = m.start()
        n += 1
    return h, n


LD_RE = re.compile(r'(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', re.S)


def _dump_like(obj, raw):
    sep = (", ", ": ") if re.search(r'":\s', raw) else (",", ":")
    return json.dumps(obj, separators=sep, ensure_ascii=not any(ord(c) > 127 for c in raw))


def drop_ld_questions(h, pred):
    """Remove FAQPage Questions for which pred(name, answer_text) is true, keeping every JSON-LD block valid. An
    FAQPage left with no question is removed (from its @graph, or the whole script when it stood alone)."""
    n = [0]

    def faq_filter(node):
        if not isinstance(node, dict) or node.get("@type") != "FAQPage" or not isinstance(node.get("mainEntity"), list):
            return node
        keep = []
        for q in node["mainEntity"]:
            ans = ((q.get("acceptedAnswer") or {}).get("text") or "") if isinstance(q, dict) else ""
            if isinstance(q, dict) and pred(str(q.get("name") or ""), str(ans)):
                n[0] += 1
                continue
            keep.append(q)
        node["mainEntity"] = keep
        return node if keep else None

    def repl(m):
        raw = m.group(2)
        if "Question" not in raw:
            return m.group(0)
        try:
            obj = json.loads(raw)
        except ValueError:
            return m.group(0)
        before = n[0]
        if isinstance(obj, dict) and isinstance(obj.get("@graph"), list):
            obj["@graph"] = [x for x in (faq_filter(g) for g in obj["@graph"]) if x is not None]
        elif isinstance(obj, list):
            obj = [x for x in (faq_filter(g) for g in obj) if x is not None]
            if not obj:
                return ""
        else:
            obj2 = faq_filter(obj)
            if obj2 is None:
                return ""
            obj = obj2
        if n[0] == before:
            return m.group(0)
        return m.group(1) + _dump_like(obj, raw) + m.group(3)

    h2 = LD_RE.sub(repl, h)
    return h2, n[0]


# ------------------------------------------------------------------------------------------------ patterns
COH_KV = re.compile(r'\s*<div class="kv"><span>Cohort decision-day move \(history\)</span><b>[^<]*</b></div>')
COH_NOTE = re.compile(r"\s*Cohort move is the historical median absolute decision-day move for this market-cap tier"
                      r"(?: across our run-up study)?\.(?:\s*History, not a prediction\.)?")
EMPTY_P = re.compile(r'<p class="sub"[^>]*>\s*</p>')
TIER_KV = re.compile(r'(<div class="kv"><span>Market-cap tier</span><b>)([^<]*)(</b></div>)')
CAP_SENT = re.compile(r"\s*Historically, (?:nano|micro|small|mid|large)-cap names had a median decision-day move "
                      r"[^<\"]*?\)\.(?: This is historical context by market-cap tier, not a prediction for this drug\.)?")
FAQ_Q = re.compile(r"What typically happens to an? \w+-cap stock into a PDUFA date\?")
HOME_CHIP = r'<span class="coh"[\s>]'
HOME_GLOSS = re.compile(r"\s*Cohort: the median decision-day stock move, up or down, for the company(?:’|&rsquo;|'|&#x27;)s "
                        r"market-cap tier in our run-up study\. It is history, not a forecast\.")


def held_q(name, ans):
    return bool(FAQ_Q.search(name) or "-cap names had a median decision-day move" in ans
                or "median decision-day move scales with size" in ans)


def common(h):
    """Removals that apply on any page: cohort chips, the cohort line, the cohort sentence and card, histograms."""
    n = 0
    h, k = re.subn(COH_KV, "", h); n += k
    h, k = re.subn(COH_NOTE, "", h); n += k
    if k:
        h = EMPTY_P.sub("", h)
    # the FAQ card "What typically happens to a <tier>-cap stock into a PDUFA date?" (with its histogram)
    h, k = drop_elements(h, r'<div class="card"><b>What typically happens to an? \w+-cap stock into a PDUFA date\?</b>'); n += k
    h, k = drop_elements(h, r'<div class="coh-dist-v1"'); n += k
    h, k = drop_ld_questions(h, held_q); n += k
    h, k = re.subn(CAP_SENT, "", h); n += k
    h, k = drop_elements(h, HOME_CHIP); n += k
    h, k = re.subn(HOME_GLOSS, "", h); n += k
    # ticker run-up box (build_stock_runup.py): it points readers to the study's cohort figures, which are held
    h, k = re.subn(r", and the cohort figures on the (?:<a [^>]*>)?run-up study(?:</a>)? are the larger statistical base\.", ".", h); n += k
    return h, n


# ------------------------------------------------------------------------------------------------ surfaces
def decision_page(h, slug, meas):
    h, n = common(h)
    m = re.match(r"(.+)-(\d{4}-\d{2}-\d{2})$", slug)
    want = meas.get((m.group(1).upper(), m.group(2))) if m else None
    tier = want or PENDING

    def sub(mm):
        return mm.group(1) + tier + mm.group(3)
    h2, k = TIER_KV.subn(sub, h)
    return h2, n + (k if h2 != h else 0)


def learn_page(h):
    n = 0
    old_desc = re.compile(r"How biotech stocks move on an FDA PDUFA decision: the reaction scales with company size: "
                          r"micro-caps swing far more than large-caps\. Historical base\.")
    new_desc = ("How biotech stocks move on an FDA PDUFA decision: a binary catalyst, a sharp reaction, and often a "
                "run-up into the date. History, not a prediction.")
    h, k = old_desc.subn(new_desc, h); n += k
    h, k = re.subn(r"The stock reaction is usually sharp, and historically its <b>size scales inversely with company "
                   r"size</b>\.", "The stock reaction is usually sharp.", h); n += k
    h, k = re.subn(r", a documented run-up pattern whose size varies with company market cap\.",
                   ", a documented run-up pattern.", h); n += k
    h, k = re.subn(r"<h2>Decision-day move by company size \(history\)</h2>\s*<div class='card'>(?:\s*<div class='kv'>"
                   r".*?</div>)+\s*</div>\s*<p class='sub'>Those are <b>median absolute moves</b>.*?either direction\.\s*",
                   f"<h2>Decision-day move by company size</h2><p class='sub'>{HELD_HTML} ", h, flags=re.S); n += k
    faq_old = re.compile(r"Historically the median decision-day move scales with size: about [^<\"]*?run-up study, "
                         r"\d{4}-\d\d\)\.(?: Individual events can be far larger\.)?(?: These are historical base rates, "
                         r"not predictions\.)?")
    h, k = faq_old.subn(HELD_TEXT, h); n += k
    return h, n


def learn_index(h):
    return re.subn(r"How biotech stocks move on an FDA PDUFA decision: the reaction scales with company size(?:…|&hellip;|\.\.\.)",
                   "How biotech stocks move on an FDA PDUFA decision: a binary catalyst, a sharp reaction…", h)


def approval_rate_page(h):
    rx = re.compile(r"\s*More useful than a single number is the <b>decision-day reaction by company size</b>: in our "
                    r"[^<]*?These are historical base rates, not predictions for any one drug\.")
    new = (" The decision-day reaction by company size is held while the company sizes in our run-up study are "
           f"re-measured at each decision date from SEC filings (<a href=\"{STUDY_URL}\">why</a>).")
    h, n = rx.subn(new, h)
    # any FAQ or schema copy of the by-size sentence
    rx2 = re.compile(r"[^.\"<>]*median absolute move on the decision was (?:about|roughly) [^<\"]*?(?:large|large-caps?)\."
                     r"(?: These are historical base rates, not predictions for any one drug\.)?")
    h, k = rx2.subn(" " + HELD_TEXT, h)
    return h, n + k


def runup_by_year(h):
    n = 0
    h, k = re.subn(r"<h2>Run-up by market-cap tier</h2>.*?(?=<h2>Method &amp; limits</h2>)",
                   f"<h2>By company size</h2>\n<p>{HELD_HTML}</p>\n\n", h, flags=re.S); n += k
    h, k = re.subn(r", plus decision-day move by market-cap tier\.", ".", h); n += k
    h, k = re.subn(r"\s*Market-cap tier is assigned\s+from the company's size at the time we recorded the event\.", "", h); n += k
    return h, n


def research_index(h):
    n = 0
    h, k = re.subn(r"Decision-day move &amp; run-up by size tier \(cohort study\)\.",
                   "Figures held while company sizes are re-measured at each decision date.", h); n += k
    h, k = re.subn(r"PDUFA stock run-up by market cap(?: \([^)]*\))?(?=, readout reactions)",
                   "PDUFA stock run-up by market cap (figures held while company sizes are re-measured)", h); n += k
    h, k = re.subn(r'("name":"PDUFA Stock Run-Up by Market Cap","url":"[^"]*","description":")[^"]*(")',
                   r"\g<1>Figures by company size are held while company sizes are re-measured at each decision date "
                   r"from SEC filings.\g<2>", h); n += k
    old = "Original data studies on FDA catalysts: PDUFA run-up by market cap and decision-day moves by company size. Facts, not advice."
    new = ("Original data studies on FDA catalysts: PDUFA run-up by year, readout reactions, conference run-ups and "
           "FDA decision timing. Facts, not advice.")
    if old in h:
        h = h.replace(old, new); n += 1
    return h, n


def methodology(h):
    n = 0
    h, k = re.subn(r"(<span>Cohort base rates</span><b>)History by market-cap tier(</b>)",
                   r"\g<1>History by market-cap tier, held while company sizes are re-measured\g<2>", h); n += k
    h, k = re.subn(r"When we say a cohort of similar-cap PDUFAs moved a median ±X% on decision day, that's "
                   r"<b>history, labeled as history</b>, not a probability for the specific drug in front of you\.",
                   "When we quote what similar decisions did, that's <b>history, labeled as history</b>, not a "
                   "probability for the specific drug in front of you. Cohort figures by company size are held while "
                   "the company sizes in our run-up study are re-measured at each decision date from SEC filings.",
                   h); n += k
    return h, n


def about(h):
    add = (" The run-up study's company sizes are being re-measured at each decision date from SEC filings; until that "
           "is done and checked, figures by company size are held.")
    if add.strip() in h:
        return h, 0
    rx = re.compile(r"(Market-cap tiers are computed <b>as of the event date</b>, not today; using today's would be a "
                    r"look-ahead error, and we <a [^>]*>made exactly that mistake once</a>\.)")
    return rx.subn(lambda m: m.group(1) + add, h, count=1)


def calendar_page(h):
    return re.subn(r", run-up history, and market-cap cohort base rates\.", ", and run-up history.", h)


CAP_TITLE = "PDUFA Stock Run-Up by Market Cap: Figures Held While Company Sizes Are Re-Measured"
CAP_DESC = ("Figures by company size in the pdufa.bio run-up study are held while each company's size is re-measured "
            "at its FDA decision date from SEC filings.")
CAP_BODY = (
    "<div class='sub'>This study compares how far biotech stocks moved on, and into, an FDA decision by the size of the "
    "company (nano, micro, small, mid and large caps). Most of the company sizes it used were labels copied from an "
    "older file, not market caps measured on the day of each decision, and some were badly wrong. The company sizes "
    "in the study are being re-measured at each decision date from SEC filings. The figures by company size are taken "
    "down until that is done and checked, and they return then.</div>"
    "<div class='note' style='margin-top:14px'>What was wrong is logged on our <a href='/corrections'>corrections "
    "page</a>. Figures that do not depend on company size are unchanged: the study's run-up and decision-day medians "
    "by year are on <a href='/runup-by-year'>run-up by year</a>.</div>"
    "<a class='cta' href='/calendar'><b>See the live PDUFA calendar &rarr;</b></a>")


def cap_page(h, dry):
    """The market-cap study: keep the URL, nav, breadcrumbs, freshness line and footer; take down every figure."""
    if re.search(r'<svg viewBox="0 0 640 250"', h) and not dry:
        # the un-held page is build_cap_study_page.py's template; keep it so un-holding can rebuild the charts
        dst = os.path.join(STASH, CAP_REL)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        io.open(dst, "w", encoding="utf-8").write(h)
    o = h
    h = re.sub(r"<title>[^<]*</title>", f"<title>{CAP_TITLE}</title>", h, count=1)
    h = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + CAP_DESC + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + CAP_DESC + m.group(2), h, count=1)
    h = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1) + CAP_DESC + m.group(2), h, count=1)
    h = re.sub(r"<!--CAPDS:BEGIN-->.*?<!--CAPDS:END-->", "", h, flags=re.S)
    h = re.sub(r"<h1>.*?</h1>", "<h1>PDUFA stock <span class='g'>run-up by market cap</span>: figures held</h1>", h,
               count=1, flags=re.S)
    i = h.find("<!--FRESH:END-->")
    i = i + len("<!--FRESH:END-->") if i >= 0 else h.find("</h1>") + len("</h1>")
    j = h.find("<!--SITELINKS:BEGIN-->", i)
    if j < 0:
        j = h.find("<footer", i)
    if i > 0 and j > i:
        body = h[i:j]
        if body != CAP_BODY:
            h = h[:i] + CAP_BODY + h[j:]
    return h, int(h != o)


def dataset(src):
    rx = re.compile(r'("cohort_move_median_pct"|"cohort_move_p25_pct"|"cohort_move_p75_pct"|"cohort_n")(\s*:\s*)'
                    r'(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)')
    return rx.subn(r"\g<1>\g<2>null", src)


# ------------------------------------------------------------------------------------------------ driver
def pages():
    for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        if SKIP.search(rel):
            continue
        yield p, rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    f = flag()
    if not f.get("held"):
        print("hold_size_figures: _size_hold.json does not hold the size figures; nothing to do")
        return 0
    meas = measured()
    print(f"hold_size_figures: held since {f.get('since', '?')}; {len(meas)} study rows have a market cap measured at "
          f"the decision date")
    special = {
        "learn/what-happens-to-a-stock-on-a-pdufa-date/index.html": learn_page,
        "learn/index.html": learn_index,
        "fda-approval-rate/index.html": approval_rate_page,
        "runup-by-year/index.html": runup_by_year,
        "research/index.html": research_index,
        "methodology/index.html": methodology,
        "about/index.html": about,
    }
    counts = {}
    for p, rel in pages():
        h = io.open(p, encoding="utf-8", errors="replace").read()
        o = h
        kind = rel.split("/")[0] if rel.count("/") >= 2 else rel
        if rel.startswith("fda-decision/") and rel.endswith("/index.html"):
            h, _ = decision_page(h, rel.split("/")[1], meas)
        else:
            h, _ = common(h)
        if rel in special:
            h, _ = special[rel](h)
        if rel == CAP_REL.replace("\\", "/"):
            h, _ = cap_page(h, a.dry_run)
            kind = STUDY_URL.lstrip("/")
        if rel.startswith("calendar") or rel == "index.html":
            h, _ = calendar_page(h)
        if h != o:
            counts[kind] = counts.get(kind, 0) + 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(h)
    ds = os.path.join(SITE, "api", "v1", "dataset.mjs")
    if os.path.exists(ds):
        src = io.open(ds, encoding="utf-8").read()
        src2, k = dataset(src)
        if src2 != src:
            counts["api/v1/dataset.mjs (cohort fields)"] = k
            if not a.dry_run:
                io.open(ds, "w", encoding="utf-8", newline="\n").write(src2)
    verb = "would change" if a.dry_run else "changed"
    if not counts:
        print("  nothing held is on the site (already held)")
    for k in sorted(counts):
        print(f"  {verb} {k}: {counts[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

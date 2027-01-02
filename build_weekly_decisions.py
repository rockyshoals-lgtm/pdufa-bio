# -*- coding: utf-8 -*-
"""build_weekly_decisions.py -- /fda-approval-decisions-this-week: the week's FDA decisions, decided and pending, dated.

Audit 2026-10-08 item 4 / 2026-10-10 item 7: "fda approval decision biotech" drew 250 Bing impressions at 0 clicks;
the answer box was compiled from aggregators and stale. No page of ours was titled for the query. This page is
rebuilt daily for the current Monday-to-Sunday week (Eastern): every tracked application the FDA decided this
week (by the FDA's action day where we hold it), every application withdrawn this week, every goal date still
ahead this week, and next week's dates. Facts from the dataset only; each row links its page.

Reuses build_today_page's shell (CSS, nav, helpers). Facts only; not investment advice.

    python build_weekly_decisions.py
"""
import datetime as dt
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_today_page as T  # noqa: E402
from site_dates import eastern_today  # noqa: E402
import goal_wording as _gw  # noqa: E402  (2027-01-02 OMW)

SITE = T.SITE
BASE = "https://www.pdufa.bio"
PATH = "fda-approval-decisions-this-week"
esc, pretty, _cdn, _dname = T.esc, T.pretty, T._cdn, T._dname
MON3 = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def short(d):
    return f"{MON3[d.month]} {d.day}"



def fda_record_rows(start_iso, end_iso, rows, esc, pretty):
    """Section HTML listing decision-class Drugs@FDA approvals in the range that no tracked dataset row covers
    (audit 2026-10-14: an answer to "what did the FDA approve this week" built from us was incomplete). Where
    pdufa.bio has a decision page for the action (a /fda-decision/{TK}-{date} page within 3 days whose title
    names the brand) the row links it; otherwise it links the FDA's letter or Drugs@FDA record."""
    import datetime as _dt
    import glob as _glob
    import re as _re
    import fda_week_actions as F
    acts, fetched = F.actions(start_iso, end_iso)
    extra = sorted(F.not_on_calendar(acts, rows), key=lambda x: (x["date"], x["brand"]))
    if not extra:
        return "", 0, []
    site = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdufa_site_src", "fda-decision")
    pages = []
    for p in _glob.glob(os.path.join(site, "*", "index.html")):
        slug = os.path.basename(os.path.dirname(p))
        m = _re.match(r"[A-Z]{1,6}-(\d{4}-\d{2}-\d{2})$", slug)
        if not m:
            continue
        try:
            t = _re.search(r"<title>(.*?)</title>", io.open(p, encoding="utf-8", errors="replace").read(), _re.S)
        except OSError:
            continue
        pages.append((slug, m.group(1), (t.group(1) if t else "").lower()))
    out = []
    for x in extra:
        what = x["brand"] or x["ingredient"] or x["app"]
        kind = ("new application" if x["type"] == "ORIG" else "new indication (efficacy supplement)")
        first = (x["brand"] or x["ingredient"]).lower().split()[0] if (x["brand"] or x["ingredient"]) else ""
        ours = next((s for s, d, t in pages if first and first in t
                     and abs((_dt.date.fromisoformat(d) - _dt.date.fromisoformat(x["date"])).days) <= 3), None)
        href = f"/fda-decision/{ours}" if ours else (x["letter"] or x["overview"])
        rel = "" if ours else ' rel="nofollow noopener"'
        src_word = "our decision page" if ours else ("FDA approval letter" if x["letter"] else "Drugs@FDA record")
        out.append(f'<a class="row" href="{esc(href)}"{rel}><div class="t">{esc(pretty(x["date"]))} &middot; '
                   f'{esc(what)} <span style="color:#46d17f;font-weight:700">&#10003; Approved</span></div>'
                   f'<div class="d">{esc(x["sponsor"].title())} &middot; {esc(x["app"][:3] + " " + x["app"][3:])}'
                   f'{(" S-" + x["number"]) if x["type"] == "SUPPL" else ""} &middot; {esc(kind)}'
                   f'{" &middot; " + esc(x["ingredient"].lower()) if x["ingredient"] and x["brand"] else ""}'
                   f' &middot; {src_word}</div></a>')
    note = ('<p class="sub" style="margin:-2px 0 8px">Original NDA/BLA approvals and new-indication supplements recorded in '
            'Drugs@FDA (openFDA) that are not goal dates on our calendar, by the FDA&#x27;s own action date. openFDA posts '
            'records a few days after the action, and CBER products (vaccines, cell and gene therapies) are not in '
            'Drugs@FDA.</p>')
    return note + '<div class="grid">' + "".join(out) + "</div>", len(extra), extra


TITLE_MAX = 100   # fix_meta_lengths.TITLE_HARD: a longer title is cut at its last comma or semicolon


def title_counts(decided, pending, ahead, room=None):
    """The title's answer: '2 decided (CYTK, TEVA), 1 due (VNDA)'; 'none decided or due; next VNDA Dec 12' on a quiet
    week; the next goal date is named whenever nothing is still due this week.

    room: the characters the answer may use. fix_meta_lengths.py cuts any title over TITLE_HARD (100) at its last
    ", " or "; ", and on Dec 2 that cut "; next VNDA Dec 12" off the quiet-week title (107 characters) in CI. When the
    full answer does not fit, the ticker lists go first ('2 decided, 1 due'), and a quiet week reads
    'no decisions; next VNDA Dec 12', then 'none due; next ...', then 'next ...'; the next goal date is the part kept."""
    def tks(rs):
        names = list(dict.fromkeys(str(r.get("t")) for r in rs))
        return ", ".join(names[:3]) + (f" +{len(names) - 3}" if len(names) > 3 else "")
    parts = []
    if decided:
        parts.append(f"{len(decided)} decided ({tks(decided)})")
    if pending:
        parts.append(f"{len(pending)} due ({tks(pending)})")
    out = ", ".join(parts) or "none decided or due"
    nxt = (f"; next {ahead[0].get('t')} {short(dt.date.fromisoformat(str(ahead[0].get('d'))[:10]))}"
           if not pending and ahead else "")
    if room is None or len(out + nxt) <= room:
        return out + nxt
    bare = ", ".join(([f"{len(decided)} decided"] if decided else []) + ([f"{len(pending)} due"] if pending else []))
    alts = [(bare or "none decided or due") + nxt, (bare or "no decisions") + nxt]
    if not bare and nxt:   # red team: a 22-character span and a 5-character ticker leave 29, too few for both above
        alts += ["none due" + nxt, nxt[2:]]
    for alt in alts:
        if len(alt) <= room:
            return alt
    return bare or "none decided or due"


def readout_sections(rows, mon, sun, nmon, nsun, today, esc, pretty):
    from site_windows import window_label as _wl
    """2026-12-26 (OMW, search-thread gap): the week's clinical readouts, company statements only.

    Three lists, each from the dataset alone: readouts the company reported this week (resolution state
    sponsor_release, dated in the week); company-guided readouts dated to a day this week or next; and company-guided
    windows that close between today and the end of next week, shown in the company's own words because a window is
    all the company gave. Registry estimates (status Estimated) never appear here: a ClinicalTrials.gov completion
    date is not a readout date."""
    rd = [r for r in rows if r.get("type") == "Readout"]
    inr = lambda d, a, b: a.isoformat() <= str(d or "")[:10] <= b.isoformat()  # noqa: E731

    def res(r):
        x = r.get("_d") or {}
        if x.get("resolution"):
            return x["resolution"]
        # 2027-01-01: a row marked Reported carries its day in d and its release in reported_source_url, with no
        # resolution block, so the week of Dec 28 said "No tracked company has reported a readout this week" while
        # Oculis had reported PREDICT-1 on Dec 31. Read those rows too.
        if r.get("type") == "Readout" and r.get("st") == "Reported" and r.get("dp") == "day" and x.get("reported_source_url"):
            return {"state": "sponsor_release", "date": str(r.get("d")), "url": x["reported_source_url"],
                    "headline": str(r.get("name") or "")}
        return {}

    def href(r):
        tk = str(r.get("t") or "")
        return f"/ticker/{tk}#readouts" if os.path.exists(os.path.join(SITE, "ticker", tk, "index.html")) else "/readouts"

    def name(r):
        d = r.get("_d") or {}
        return str(r.get("name") or d.get("program") or "")

    # 2026-12-28 (red team lead): a trial-in-progress poster (readout_tip.is_tip) gives the study design only, no
    # results, so it is not a readout reported this week.
    from readout_tip import is_tip
    reported = sorted((r for r in rd if res(r).get("state") == "sponsor_release" and not is_tip(res(r))
                       and inr(res(r).get("date"), mon, sun)),
                      key=lambda r: (str(res(r).get("date")), str(r.get("t"))), reverse=True)
    guided = [r for r in rd if r.get("st") == "Guided" and not res(r)]
    dated = sorted((r for r in guided if r.get("dp") == "day" and inr(r.get("d"), mon, nsun)
                    and str(r.get("d")) >= today.isoformat()), key=lambda r: (str(r.get("d")), str(r.get("t"))))

    def wend(r):
        d = r.get("_d") or {}
        gw = str(d.get("guided_window") or "")
        if d.get("guided_precision") == "window" and len(gw) == 22 and gw[10:12] == "..":
            return gw[12:]
        return str(r.get("d") or "")[:10]
    # 2026-12-26 (red team, PR 988): the end day printed here is the row's sort key. It is the company's own last day
    # only when the window has a hard end: a whole month, quarter, half or year, or "by year-end" / "by the end of".
    # Any other wording ("around year-end 2026", "early January 2027", "mid-2027", "summer 2027") has no last day it
    # stated, so it is not listed as closing.
    # 2026-12-26 (red team round 2): a whitelist, not a list of soft words ("summer 2027", "shortly thereafter" got
    # through the first version). Only these state their own last day; an empty label is a whole month, quarter or
    # year by the row's precision.
    mon_ = "january|february|march|april|may|june|july|august|september|october|november|december"
    yr = r"(?:20\d\d)"
    pre = r"(?:(?:in|during|by|by the end of|by end of|before the end of)\s+)?(?:the\s+)?"
    hard_rx = re.compile("(?:" + "|".join([
        pre + r"(?:q[1-4](?:\s+of)?|[1-4]q|(?:first|second|third|fourth|1st|2nd|3rd|4th)\s+quarter(?:\s+of)?)\s*" + yr,
        pre + r"(?:[12]h|h[12]|(?:first|second)\s+half(?:\s+of)?)\s*" + yr,
        pre + yr,
        pre + r"(?:" + mon_ + r")\s+" + yr,
        r"by\s+(?:the\s+)?(?:year-end|year end|ye|end\s+of\s+(?:the\s+)?year)\s*(?:of\s+)?" + yr,
        r"(?:later\s+)?this\s+year\s*\(" + yr + r"\)"]) + ")")

    def hard_end(r):
        lab = str((r.get("_d") or {}).get("guided_label") or "").strip().rstrip(".").lower()
        return not lab or bool(hard_rx.fullmatch(lab))
    closing = sorted((r for r in guided if r.get("dp") != "day" and hard_end(r)
                      and today.isoformat() <= wend(r) <= nsun.isoformat()),
                     key=lambda r: (wend(r), str(r.get("t"))))

    def row(r, when, label, col):
        return (f'<a class="row" href="{esc(href(r))}"><div class="t">{esc(r.get("t"))} &middot; {esc(when)} '
                f'<span style="color:{col}">{esc(label)}</span></div><div class="d">{esc(name(r))}</div></a>')
    out = [f'<h2>Clinical readouts reported this week ({len(reported)})</h2><div class="grid">'
           + ("".join(row(r, pretty(res(r).get("date")), "presented" if res(r).get("kind") == "presentation" else "reported",
                          "#7ee2a0") for r in reported)
              or '<p class="sub">No tracked company has reported a readout this week yet.</p>') + "</div>",
           f'<h2>Readouts the companies dated for this week and next ({len(dated)})</h2><div class="grid">'
           + ("".join(row(r, pretty(r.get("d")), "company-dated", "#e3ba5e") for r in dated)
              or '<p class="sub">No company has dated a tracked readout to a day this week or next.</p>') + "</div>",
           f'<h2>Company readout windows closing by {short(nsun)} ({len(closing)})</h2>'
           '<p class="sub">The company gave a window, not a day; each row shows its own words. Only windows with an '
           'end the company stated (a month, quarter, half or year, or by year-end) are listed.</p>'
           '<div class="grid">'
           + ("".join(row(r, "window ends " + pretty(wend(r)), str((r.get("_d") or {}).get("guided_label") or _wl(r)),
                          "#9ec5ff") for r in closing)
              or '<p class="sub">No company readout window closes by then.</p>') + "</div>"]
    WEEK["reported"] = [(str(r.get("t")), name(r), str(res(r).get("date"))) for r in reported]
    WEEK["dated"] = [(str(r.get("t")), name(r), str(r.get("d"))) for r in dated]
    return out, len(reported), len(dated), len(closing)


WEEK = {"reported": [], "dated": []}     # the last readout_sections() lists, for the page's catalyst answer


def meetings(mon, nsun, today):
    """Medical meetings on file that open this week or next and are not over: (name with year, start, end, page)."""
    import build_conferences as BC
    out = []
    for c in json.load(io.open(os.path.join(HERE, "conferences.json"), encoding="utf-8"))["conferences"]:
        if mon.isoformat() <= c["start"] <= nsun.isoformat() and c["end"] >= today.isoformat():
            out.append((BC.name_year(c), c["start"], c["end"]))
    return sorted(out, key=lambda x: x[1])


def catalyst_answer(pending, nxt, decided, mon, nsun, today):
    """2027-01-01 (search round): "what biotech catalysts are there this week" goes to other trackers in ChatGPT on
    Dec 25 and Jan 1. The page already holds the parts; this says them in one answer, each from the lists above it."""
    def lst(items, n=8):
        s = "; ".join(items[:n])
        return s + (f"; and {len(items) - n} more listed above" if len(items) > n else "")
    # 2027-01-02 (OMW): a day the company only expects a decision by is named in its words, not as a goal date
    goals = [(f"{r.get('t')} {_dname(r)}, FDA decision expected by {pretty(r.get('d'))} per {_gw.expected_by(r)['who']}"
              if _gw.expected_by(r) else f"{r.get('t')} {_dname(r)}, {pretty(r.get('d'))}") for r in pending + nxt]
    parts = [f"From {pretty(mon.isoformat())} to {pretty(nsun.isoformat())}, as of {pretty(today.isoformat())}: "
             + (f"{len(goals)} FDA decision date{'s' if len(goals) != 1 else ''} still ahead ({lst(goals)})" if goals
                else "no FDA decision date still ahead") + "."]
    rep = [f"{t} {n}, {pretty(d)}" for t, n, d in WEEK["reported"]]
    parts.append(f"Readout{'s' if len(rep) != 1 else ''} reported this week: {lst(rep)}." if rep else
                 "No tracked readout has been reported this week so far.")
    dat = [f"{t} {n}, {pretty(d)}" for t, n, d in WEEK["dated"]]
    parts.append(f"Readout{'s' if len(dat) != 1 else ''} a company has dated to a day: {lst(dat)}." if dat else
                 "No company has dated a tracked readout to a day in these two weeks.")
    mt = [f"{n}, {pretty(a)} to {pretty(b)}" for n, a, b in meetings(mon, nsun, today)]
    if mt:
        parts.append(f"Medical meetings opening: {lst(mt)}.")
    return " ".join(parts)


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    today = eastern_today()
    mon = today - dt.timedelta(days=today.weekday())
    sun = mon + dt.timedelta(days=6)
    nmon, nsun = mon + dt.timedelta(days=7), sun + dt.timedelta(days=7)
    wk = lambda d, a, b: a.isoformat() <= str(d)[:10] <= b.isoformat()  # noqa: E731
    pd = [r for r in rows if r.get("type") == "PDUFA"]

    def act_day(r):
        return str((r.get("_d") or {}).get("fda_action_date") or r.get("dcd") or "")[:10]
    decided = sorted((r for r in pd if str(r.get("st") or "").lower() == "decided" and wk(act_day(r), mon, sun)),
                     key=act_day, reverse=True)
    withdrawn = [r for r in pd if str(r.get("st") or "").lower() == "withdrawn"
                 and wk((r.get("_d") or {}).get("withdrawn_date") or "", mon, sun)]
    pending = sorted((r for r in pd if str(r.get("st") or "").lower() not in ("decided", "withdrawn")
                      and r.get("dp") == "day" and wk(r.get("d"), mon, sun) and str(r.get("d")) >= today.isoformat()),
                     key=lambda r: str(r.get("d")))
    passed = [r for r in pd if str(r.get("st") or "").lower() not in ("decided", "withdrawn")
              and r.get("dp") == "day" and wk(r.get("d"), mon, sun) and str(r.get("d")) < today.isoformat()]
    nxt = sorted((r for r in pd if str(r.get("st") or "").lower() not in ("decided", "withdrawn")
                  and r.get("dp") == "day" and wk(r.get("d"), nmon, nsun)), key=lambda r: str(r.get("d")))

    def dec_row(r):
        tk, d = esc(r.get("t")), str(r.get("dcd") or act_day(r))
        oc = str(r.get("oc") or "Decided")
        col, icon = ("#7ee2a0", "&#10003;") if oc == "Approved" else ("#ff8a8a", "&#10007;")
        # 2026-12-23: only the sponsor's announcement is dated (KLADGLO); say so. 2027-01-01: one owner with
        # /fda-decisions-today (T.when_text), whose bracket names the release's own day (_d.announcement_date) where
        # the page key is a later trading day (SMMT: release Sunday November 15, page key November 16).
        when = T.when_text(r)
        return (f'<a class="row" href="/fda-decision/{tk}-{d}"><div class="t">{tk} &middot; {esc(when)} '
                f'<span style="color:{col};font-weight:700">{icon} {esc(oc)}</span></div>'
                f'<div class="d">{esc(_dname(r))}</div></a>')

    def up_row(r, label):
        tk, d = esc(r.get("t")), str(r.get("d"))
        if label == "goal date" and _gw.expected_by(r):
            label = "decision expected by"   # 2027-01-02 (OMW): the company's words, not a goal date
        return (f'<a class="row" href="{esc(str(r.get("url") or "/pdufa/" + tk))}"><div class="t">{tk} &middot; {pretty(d)} '
                f'<span style="color:#e3ba5e">{label}</span></div><div class="d">{esc(_dname(r))}</div></a>')

    def wd_row(r):
        tk = esc(r.get("t")); x = r.get("_d") or {}
        return (f'<a class="row" href="{esc(str(r.get("url") or "/calendar"))}"><div class="t">{tk} &middot; {pretty(x.get("withdrawn_date"))} '
                f'<span style="color:#ffce85;font-weight:700">Withdrawn</span></div>'
                f'<div class="d">{esc(_dname(r))}, before its {pretty(r.get("d"))} goal date</div></a>')

    span = f"{short(mon)} to {short(sun)}, {sun.year}"
    n_dec, n_pend = len(decided), len(pending)
    # Audit 2026-11-11 order 5: the title answers in the SERP ("fda approval decision biotech": 1.1K impressions, 0 clicks)
    # 2026-12-02: still 1.1K impressions and 0 clicks on Bing. On a quiet week the title read "0 decided, 0 due", which
    # tells a searcher there is nothing to click for. It now names the tickers decided or due, and on a week with
    # nothing still due, the next day-dated goal date after it (title_counts; tests/test_weekly_title.py).
    ahead = sorted((r for r in pd if str(r.get("st") or "").lower() not in ("decided", "withdrawn")
                    and r.get("dp") == "day" and str(r.get("d") or "") > sun.isoformat()), key=lambda r: str(r.get("d")))
    head, tail = f"FDA approval decisions this week ({span}): ", " | pdufa.bio"
    title = head + title_counts(decided, pending, ahead, room=TITLE_MAX - len(head) - len(tail)) + tail
    # Audit 2026-10-16 3b: "fda approval decision biotech" (477 impressions, 0 clicks) -- the page never said biotech.
    desc = (f"FDA approval decisions for biotech and pharma, week of {span}: {n_dec} decided"
            + ((" (" + ", ".join(str(r.get("t")) + " " + str(r.get("oc")) for r in decided[:3]) + ")") if decided else "")
            + f", {n_pend} goal date{'s' if n_pend != 1 else ''} still ahead. Dated by FDA record.")
    if len(desc) > 158:
        desc = (f"FDA approval decisions for biotech and pharma, week of {span}: {n_dec} decided, "
                f"{n_pend} goal date{'s' if n_pend != 1 else ''} still ahead. Dated by FDA record.")
    if not pending and ahead:   # 2026-12-02: a quiet week's snippet says what comes next
        a0, a0d = ahead[0], dt.date.fromisoformat(str(ahead[0].get("d"))[:10])
        base = desc[:-len(" Dated by FDA record.")] if desc.endswith(" Dated by FDA record.") else desc
        # fix_meta_lengths.py trims a description over 158 (DESC_MAX), which would cut the Next sentence; take the
        # longest form that fits, dropping the drug name and then the "Dated by FDA record." tail before the date.
        for cand in (f"{desc} Next: {a0.get('t')} {_dname(a0)}, {pretty(a0.get('d'))}.",
                     f"{desc} Next: {a0.get('t')}, {short(a0d)}.",
                     f"{base} Next: {a0.get('t')}, {short(a0d)}."):
            if len(cand) <= 158:
                desc = cand
                break
    lede = (f"FDA approval decisions for biotech and pharma this week. In the week of {span}, the FDA decided "
            f"{n_dec} tracked application{'s' if n_dec != 1 else ''}"
            + ("" if not decided else ": " + "; ".join(
                f"{r.get('t')} {_dname(r)} ({r.get('oc')}, {'announced ' if T._ann(r) else ''}{pretty(act_day(r))})" for r in decided))
            + f". {n_pend} goal date{'s' if n_pend != 1 else ''} remain{'s' if n_pend == 1 else ''} this week"
            + (": " + "; ".join(f"{r.get('t')} {_dname(r)} ({pretty(r.get('d'))})" for r in pending) if pending else "")
            + f". As of {pretty(today.isoformat())} (Eastern). Dates come from FDA records and company filings; "
              f"no approval odds, no predictions.")
    body = [f'<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/decisions">FDA Decisions</a> &rsaquo; This week</div>',
            f'<h1>FDA approval decisions this week: <span class="g">{esc(span)}</span></h1>',
            f'<p class="sub">{esc(lede)}</p>',
            f'<h2>Decided this week ({n_dec})</h2><div class="grid">' + ("".join(dec_row(r) for r in decided) or
            '<p class="sub">No tracked application has an FDA decision recorded this week yet.</p>') + '</div>']
    rec_html, n_rec, rec = fda_record_rows(mon.isoformat(), sun.isoformat(), rows, esc, pretty)
    if n_rec:
        body.append(f'<h2>Other FDA approvals recorded this week ({n_rec})</h2>' + rec_html)
    if withdrawn:
        body.append(f'<h2>Withdrawn this week ({len(withdrawn)})</h2><div class="grid">' + "".join(wd_row(r) for r in withdrawn) + "</div>")
    body.append(f'<h2>Still ahead this week ({n_pend})</h2><div class="grid">'
                + ("".join(up_row(r, "goal date" if str(r.get("d")) != today.isoformat() else "today") for r in pending) or
                   '<p class="sub">No further goal dates fall in this week.</p>') + "</div>")
    if passed:
        body.append(f'<h2>Goal date passed, no decision published ({len(passed)})</h2><div class="grid">'
                    + "".join(up_row(r, "awaiting") for r in passed) + "</div>")
    body.append(f'<h2>Next week ({short(nmon)} to {short(nsun)})</h2><div class="grid">'
                + ("".join(up_row(r, "goal date") for r in nxt) or '<p class="sub">No day-dated goal date falls next week.</p>') + "</div>")
    ro_html, n_rep, n_dated, n_close = readout_sections(rows, mon, sun, nmon, nsun, today, esc, pretty)
    body.extend(ro_html)
    body.append('<p class="sub">Every FDA decision date on pdufa.bio comes from the FDA&#x27;s own record where one is held, '
                'otherwise from the sponsor&#x27;s announcement, and the page says which. See <a href="/fda-decisions-today">today</a>, '
                '<a href="/fda-this-month">this month</a>, the <a href="/calendar">full PDUFA calendar</a> and '
                '<a href="/fda-approval-letters">every FDA approval letter</a>. Informational only; not investment advice.</p>')
    faq = [("Which drugs did the FDA approve this week?",
            (f"In the week of {span} the FDA decided {n_dec} tracked application{'s' if n_dec != 1 else ''}"
             + (": " + "; ".join(f"{r.get('t')} {_dname(r)} ({r.get('oc')}, {'announced ' if T._ann(r) else ''}{pretty(act_day(r))})" for r in decided) if decided else "")
             + f", as of {pretty(today.isoformat())}."
             + (f" Drugs@FDA also records {n_rec} decision-class approval{'s' if n_rec != 1 else ''} this week on applications "
                f"not on our calendar: " + "; ".join(f"{x['brand'] or x['ingredient']} ({x['sponsor'].title()}, {pretty(x['date'])})" for x in rec) + "."
                if n_rec else ""))),
           ("Which FDA decisions are still due this week?",
            (f"{n_pend} goal date{'s' if n_pend != 1 else ''}: " + "; ".join(f"{r.get('t')} {_dname(r)} on {pretty(r.get('d'))}" for r in pending)
             if pending else "No further goal dates fall in this week.") + " A goal date is the FDA's target, not a promise of a decision that day."),
           ("What biotech catalysts are there this week and next?", catalyst_answer(pending, nxt, decided, mon, nsun, today)),
           ("Where do these dates come from?",
            "From the FDA's approval letters, Drugs@FDA and FDA notices for decisions, and from SEC filings and company releases for goal dates and readouts. Each row links its page and source.")]
    faq_ld = ('<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage", "url": f"{BASE}/{PATH}",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        separators=(",", ":")) + "</script>")
    body.append("<h2>Questions</h2>" + "".join(f"<h3>{esc(q)}</h3><p class=\"sub\">{esc(a)}</p>" for q, a in faq))
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title>'
           f'<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{BASE}/{PATH}">'
           f'<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large"><meta name="theme-color" content="#02060d">'
           f'<meta property="og:type" content="website"><meta property="og:site_name" content="pdufa.bio">'
           f'<meta property="og:url" content="{BASE}/{PATH}"><meta property="og:title" content="{esc(title)}">'
           f'<meta property="og:description" content="{esc(desc)}">{faq_ld}'
           f'<style>{T.CSS}</style></head><body><div class="wrap">{T.NAV}' + "".join(body) + "</div></body></html>")
    out = os.path.join(SITE, PATH, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, "w", encoding="utf-8").write(doc)
    print(f"/{PATH}: week {mon}..{sun}; decided {n_dec}, withdrawn {len(withdrawn)}, pending {n_pend}, passed {len(passed)}, "
          f"next week {len(nxt)}; readouts reported {n_rep}, dated {n_dated}, windows closing {n_close}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

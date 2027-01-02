# -*- coding: utf-8 -*-
"""mark_event_pages_decided.py -- a per-event PDUFA page must not present a decided
event as pending.

THE GAP (re-audit 2026-09-01b, root cause #2): build_pdufa_event_pages deliberately never
overwrites existing pages -- they carry hand-grown story cards a rebuild would flatten --
so nothing ever told /pdufa/REGN-garetosmab that garetosmab had been APPROVED. The page
sat 25 days stale saying "target 2026-08-31" on a query converting at 33% CTR at position
2, and its dateModified argued against its own freshness. Same for LNTH-florquinitau and
every other decided event's page.

This injector completes the write-once design instead of fighting it: when a page's event
is Decided in the dataset, a marker-based outcome banner (DECBAN) goes in right after the
freshness stamp, linking the decision page that carries the source. Idempotent; re-runs
update the banner in place; nothing else on the page is touched, so the hand-grown
content survives. Runs daily in CI after refresh_moved_pdufa_pages -- moves handled
there, outcomes here, and build_date_modified then stamps the real change honestly.

Matching is conservative, single-candidate-or-skip, same discipline as
refresh_moved_pdufa_pages: slug ticker must match, slug drug tokens (if any) must
intersect the event name, and multiple candidates mean a skip with a loud line.
"""
import datetime as dt
import glob
import html as _html
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_windows import earliness_allowed, window_label  # noqa: E402
import goal_wording as GW  # noqa: E402  (2027-01-02 OMW)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--DECBAN:BEGIN-->", "<!--DECBAN:END-->"
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August",
       "September", "October", "November", "December"]



def _dw(n, title=False):
    """'day' for |n| == 1, else 'days' (2026-09-23: MRK's +1 shipped as "1 Days Late" in a
    <title> and "1 days after its" in the meta description; GSK/SPRO/VTRS had "1 Days Early")."""
    w = "day" if abs(int(n)) == 1 else "days"
    return w.title() if title else w

def pretty(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return f"{MON[d.month]} {d.day}, {d.year}"
    except Exception:
        return str(iso or "")


def toks(s):
    return set(re.findall(r"[a-z0-9]{4,}", str(s or "").lower()))


def dtoks_of(s):
    """toks() plus sponsor code names joined into one token ("BBP-418" -> "bbp418").
    2026-11-29: /pdufa/BBIO-bbp-418 kept saying "under FDA review" two days past its
    Nov 27 goal date although BridgeBio announced the approval (Welgemda) on Nov 23 and
    the dataset row was Decided. Both halves of a code name are under toks()' 4-character
    floor, so neither the slug nor the title ("BBP-418") could match the row's name
    ("BBP-418 (ribitol) - (FORTIFY)"), and the stale page failed the CI guard and froze
    every rebuild. A joined code name (2-6 letters + 2-6 digits) is specific to one
    molecule, so it only adds matches the old rule missed; the goal-date and indication
    checks below still run on every candidate."""
    t = str(s or "").lower()
    return toks(t) | {a + b for a, b in re.findall(r"\b([a-z]{2,6})[\s-]?(\d{2,6})\b", t)}


# Audit 2026-09-05 (0800 slot) P0-1: /pdufa/AZN-camizestrant said "under FDA review, target
# 2026-12-31" two days after the FDA approved camizestrant, while /fda-decision/AZN-2026-09-04
# and /drug/camizestrant both said approved. ROOT CAUSE: this injector read ONLY dataset rows
# with st=Decided. Camizestrant never had a dataset PDUFA row (its goal date was extended and
# never re-disclosed, so the slug page and the calendar's "Q4 2026 (est.)" row were the only
# places it existed) -- so the one surface that knew (the decisions ARCHIVE, where the
# drug-page watcher published the approval) was never consulted. The fallback below reads the
# archive for any slug page the dataset cannot resolve. Archive decisions carry no goal date,
# so pages resolved this way drop their estimated target date instead of comparing against it.
ARCHIVE_EARLY_WINDOW = 180      # same bound as mark_calendar_decided.EARLY_WINDOW, same reason
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load_archive():
    """ticker -> [(decision_date, 'ap'|'crl', drug_text)] from /decisions (the published,
    sourced decision pages). Same parse as mark_calendar_decided.load_decisions."""
    try:
        html = io.open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8",
                       errors="replace").read()
    except OSError:
        return {}
    by_tk, seen = {}, set()
    for m in re.finditer(r'href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"', html):
        tk, date = m.group(1), m.group(2)
        if (tk, date) in seen:
            continue
        seen.add((tk, date))
        seg = html[m.end():m.end() + 400].split("</a>", 1)[0]
        low = seg.lower()
        outcome = "crl" if ("crl" in low or "complete response" in low) else "ap"
        drug = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", seg))
        drug = re.split(r"(?:Approved|CRL)\s*:?\s*", drug, maxsplit=1)[-1].strip()
        by_tk.setdefault(tk, []).append((date, outcome, drug[:90]))
    return by_tk


def _goals():
    try:
        src = open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
        rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    except Exception:
        return {}
    out = {}
    for r in rows:
        if r.get("type") == "PDUFA" and re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d") or "")):
            out.setdefault(str(r.get("t") or "").upper(), set()).add(str(r["d"]))
    return out


_GOALS = _goals()


def _owned_elsewhere(tk, ddate, target):
    """ONE DECISION, ONE EVENT (2026-09-26): /pdufa/PHAR-joenja (the new lower-dose sNDA, target
    2027-01-30) was bannered "Approved 2026-09-11" from the archive -- the approval of the
    2026-10-24 application. A decision belongs to the same-ticker goal date nearest it."""
    try:
        dd = dt.date.fromisoformat(str(ddate)); td = target if isinstance(target, dt.date) else dt.date.fromisoformat(str(target))
    except Exception:
        return False
    mine = abs((dd - td).days)
    return any(abs((dd - dt.date.fromisoformat(g)).days) < mine for g in _GOALS.get(str(tk).upper(), ())
               if g != td.isoformat())


def archive_candidates(archive, tk, drug_part, doc0):
    """Decisions in the archive that name this slug's drug, dated on or before today and no
    earlier than ARCHIVE_EARLY_WINDOW days before the page's stated target (if it states one).
    Name overlap is REQUIRED here (there is no goal date to anchor on), and CRLs never carry
    forward onto a page that still shows a later target -- a CRL is why a later date exists."""
    if not drug_part:
        return []
    dtoks = toks(drug_part)
    # 2026-12-13 (AZN Orpathys, Q2 2027): a quarter window ("..., Q2 2027 | pdufa.bio") did not end this
    # pattern, so (.+?) ran through the whole <head> and its words ("with") matched an unrelated archive
    # approval (CALQUENCE "with venetoclax", Feb 20, 2026), stamped on a pending page. The title is one line
    # with no tag in it, and a quarter label ends it like a month does.
    tm = re.search(r"<title[^>]*>[A-Z]{1,6} PDUFA date:\s*([^<]+?),\s*(?:[A-Z][a-z]{2}|Q[1-4]\b)", doc0)
    ttoks = toks(tm.group(1)) if tm else set()
    gm = re.search(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>(\d{4}-\d{2}-\d{2})</b>',
                   doc0)
    goal = dt.date.fromisoformat(gm.group(1)) if gm else None
    goal_lo = goal
    # A MONTH-ONLY TARGET IS STILL A TARGET (2026-11-26). /pdufa/RHHBY-gazyva states "Dec 2026" for the pending
    # lupus (SLE) application. With no day to parse, the window below was skipped, and once /decisions named the
    # Oct 20, 2025 Gazyva lupus nephritis approval (it read "price-only" before), that 14-month-old approval was
    # stamped on the page and the rebuild's guards failed. A "Mon YYYY" target bounds the window by its month.
    mm = None if gm else re.search(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>([A-Z][a-z]{2}) (\d{4})</b>',
                                   doc0)
    if mm and mm.group(1) in _MONTHS:
        y, mo = int(mm.group(2)), _MONTHS.index(mm.group(1)) + 1
        goal_lo = dt.date(y, mo, 1)
        goal = (dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1))
    # A QUARTER TARGET IS STILL A TARGET (2026-12-13, AZN Orpathys "Q2 2027"): bound the window by the quarter.
    qm = None if (gm or mm) else re.search(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>Q([1-4]) (\d{4})',
                                           doc0)
    if qm:
        y, q = int(qm.group(2)), int(qm.group(1))
        goal_lo = dt.date(y, 3 * q - 2, 1)
        goal = (dt.date(y + (q == 4), (3 * q) % 12 + 1, 1) - dt.timedelta(days=1))
    today = dt.date.today()
    out = []
    for date, outcome, drug in archive.get(tk, []):
        dd = dt.date.fromisoformat(date)
        if dd > today or outcome == "crl":
            continue
        if goal is not None and not ((dd - goal_lo).days >= -ARCHIVE_EARLY_WINDOW and (dd - goal).days <= 14):
            continue
        if goal is not None and _owned_elsewhere(tk, date, goal):
            continue
        if not ((dtoks | ttoks) & toks(drug)):
            continue
        out.append({"t": tk, "name": drug, "oc": "Approved", "dcd": date, "d": None,
                    "_archive": True})
    return out


def decided_heading(doc):
    """'<h1>{TK} PDUFA Date: <span class="g">' -> '<h1>{TK} FDA decision: <span class="g">' (idempotent)."""
    return re.sub(r'(<h1>[^<]{1,40}?) (?:PDUFA Date|FDA Decision Expected):( <span class="g">)', r'\1 FDA decision:\2', doc, count=1)


def decided_language(doc, tk, drug, word, dcd, goal, archive_only, goal_sourced=True, goal_window="", eb_who=""):
    """Rewrite the machine-written PENDING phrasing on an event page whose event has decided.

    The banner alone left every decided page still saying "is under FDA review", "FDA PDUFA
    target date", and answering "When is the PDUFA date?" with a target the FDA had already
    acted on (24 pages on 2026-09-06, the AZN-camizestrant P0 among them). Every phrase
    rewritten here is a template phrase build_pdufa_event_pages writes; hand-grown story
    text is not touched. A page resolved from the ARCHIVE has no disclosed goal date, so its
    estimated target is removed rather than restated."""
    P = pretty(dcd)
    ok = word == "Approved"
    nal = word == "Not approvable letter"   # 2026-11-11: device PMA (NVCR); never a CRL, and the letter's day is not public
    verb_story = (f"was approved by the FDA on {P} to treat" if ok else
                  f"received an FDA Not Approvable Letter on its device PMA (announced {P}) for" if nal else
                  f"received a Complete Response Letter from the FDA on {P} for")
    verb_faq = (f"drug, approved by the FDA on {P} for" if ok else
                f"device that received an FDA Not Approvable Letter (announced {P}) for" if nal else
                f"candidate that received a Complete Response Letter from the FDA on {P} for")
    faq_on = f"(announced {P}; the letter's own date is not public)" if nal else f"on {P}"
    # Audit 09-14 P0-C. `goal_sourced` is False when the goal date we carried was never traced
    # to a filing (BAYRY's November 30) or is only a window. Stating it as "the FDA goal date"
    # would republish, as a key fact and in the FAQ, the very number the page elsewhere says we
    # cannot support -- so say what we actually know instead.
    show_goal = bool(goal) and not archive_only and goal_sourced
    # 2027-01-02 (coordinator's call): a day the company only said it expected a decision by is named as that,
    # though the early-or-late figures use it as the goal date (goal_wording.expected_by_day)
    goal_lab = f"Date {eb_who} expected a decision by" if eb_who else "FDA goal date"
    goal_kv = (f'<div class="kv"><span>{goal_lab}</span><b>{goal}</b></div>'
               if show_goal else "")
    if show_goal and eb_who:
        goal_sent = (f" {eb_who} expected the FDA to decide by {goal}; pdufa.bio's early-or-late figures use that day "
                     f"as the goal date.")
        # idempotent repair of a page decided before this wording existed
        doc = doc.replace(f" The FDA goal date for this application was {goal}.", goal_sent)
        doc = doc.replace(f'<div class="kv"><span>FDA goal date</span><b>{goal}</b></div>', goal_kv)
    elif show_goal:
        goal_sent = f" The FDA goal date for this application was {goal}."
    elif goal and not archive_only and goal_window:
        # 2026-12-08 red team (RHHBY-gazyva): a sponsor-guided WINDOW ("a decision by December
        # 2026", Genentech) is sourced; "never sourced" was false. Say what was guided.
        goal_sent = (f" The sponsor had guided an FDA decision by {goal_window}; "
                     "it did not disclose an exact goal date.")
    elif goal and not archive_only:
        goal_sent = (" We do not state a goal date for this application: the date we had "
                     "carried was never sourced to a filing or company release.")
    else:
        goal_sent = " pdufa.bio does not hold a sponsor-disclosed goal date for this application."

    if goal_window:   # idempotent repair of a page decided before goal_window existed
        doc = doc.replace(" We do not state a goal date for this application: the date we had "
                          "carried was never sourced to a filing or company release.", goal_sent)
    # 1. story line
    doc = doc.replace(" is under FDA review to treat", f" {verb_story}")
    doc = doc.replace(" is under FDA review for", f" {verb_story.replace(' to treat', ' for')}")
    # 2. sub line under the h1
    doc = re.sub(r'<div class="sub">FDA decision (?:\(PDUFA\) target|expected by) <b>[^<]{6,24}</b>',
                 f'<div class="sub">FDA decision <b>{_html.escape(word)} {P}</b>', doc)
    # 3. key facts. 2026-09-15: the fact may hold a WINDOW LABEL or "Date not sourced" rather
    # than an ISO day -- fix_event_page_windows.py rewrote GILD-trodelvy and
    # RHHBY-lunsumio-polivy that way before the decided-skip existed, and the banner then
    # sat over a page still in the pending tense. Any fact value is replaced by the decision.
    doc = re.sub(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>[^<]{4,24}</b></div>',
                 f'<div class="kv"><span>FDA decision</span><b>{_html.escape(word)} {P}</b></div>'
                 + goal_kv, doc)
    # 4. FAQ question + answer (HTML and JSON-LD carry the same strings)
    doc = doc.replace(f"When is the {tk} PDUFA date?", f"What did the FDA decide on {tk}'s {drug}?")
    # 2027-01-02 (OMW): the pending FAQ shape apply_0102o_expected_by_day.py writes for an expected-by day
    doc = re.sub(r"When is the FDA expected to decide on " + re.escape(tk) + r"'s ([^?<\"]+)\?",
                 lambda m: f"What did the FDA decide on {tk}'s {m.group(1)}?", doc)
    doc = re.sub(r"[A-Z][A-Za-z&.' -]{1,40} says the FDA is expected to decide on " + re.escape(tk) + r" \((.*?)\) (.*?) by "
                 r"\d{4}-\d{2}-\d{2}; it has not called that day a PDUFA goal date\. Dates are company/FDA-sourced and can "
                 r"slip\. Verify against primary filings\.",
                 lambda m: (f"The FDA decided {tk}'s ({m.group(1)}) application for {m.group(2)} "
                            f"{faq_on}: {word}.{goal_sent} Verify against the linked primary source."),
                 doc)
    # company names nest parentheses (Takeda's ADS description) and drug names carry
    # "vs." -- both sides are lazy, anchored on the fixed template words around them
    doc = re.sub(r"The FDA PDUFA target date for " + re.escape(tk) + r" \((.*?)\) is \d{4}-\d{2}-\d{2} "
                 r"for (.*?)\. Dates are company/FDA-sourced and can slip\. Verify against primary filings\.",
                 lambda m: (f"The FDA decided {tk}'s ({m.group(1)}) application for {m.group(2)} "
                            f"{faq_on}: {word}.{goal_sent} Verify against the linked primary source."),
                 doc)
    # the windowed / unsourced FAQ shapes fix_event_page_windows.py writes
    # 2026-11-11: the quarter-window shape ("is Q4 2026 for", NVCR) was not matched and stayed pending
    # 2026-12-08: the short-month shape ("is Dec 2026 for", RHHBY-gazyva) blocked the rebuild guard
    doc = re.sub(r"The FDA PDUFA target date for " + re.escape(tk) + r" \((.*?)\) (?:is expected in [^.]{4,24} for|is not sourced for|"
                 r"is (?:Q[1-4]|H[12]|January|February|March|April|May|June|July|August|September|October|November|December"
                 r"|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.? \d{4} for|"
                 r"has not been sourced\. We hold no filing or release stating a date for|"
                 # 2026-12-19 (NVO CagriSema/Glemway): the quarter-guided row's page said "has not been announced
                 # for", which no shape matched, and the rebuild froze on the decided page's pending tense
                 r"has not been announced for) (.*?)\. (?:[^<\"]*?)Verify against primary filings\.",
                 lambda m: (f"The FDA decided {tk}'s ({m.group(1)}) application for {m.group(2)} "
                            f"{faq_on}: {word}.{goal_sent} Verify against the linked primary source."),
                 doc)
    # 2026-12-20 (NVO CagriSema/Glemway): fix_not_announced_pages.py had restated the JSON-LD answer as "No FDA goal date
    # has been announced for CagriSema (NVO); ..." before the approval. The visible answer was rewritten above, but this
    # shape matched nothing, so the structured-data copy kept the pending answer under "What did the FDA decide". Give it
    # the visible decided answer (the same string, so the two carriers agree), or build one when no visible copy exists.
    def _no_goal_answer(m):
        vis = re.search(r"The FDA decided " + re.escape(tk) + r"(?:'|&#x27;)s [^<\"]*? Verify against the linked primary source\.", doc)
        if vis:
            return _html.unescape(vis.group(0)).replace('"', "'")
        return (f"The FDA decided {tk}'s application for {m.group(1)} {faq_on}: {word}.{goal_sent} "
                "Verify against the linked primary source.").replace('"', "'")
    doc = re.sub(r"No FDA goal date has been announced for ([^\"<]*?) \(" + re.escape(tk) + r"\); the sponsor's latest filing "
                 r"states none\. Dates are company/FDA-sourced(?:; verify against the filing| and can slip\. Verify against primary "
                 r"filings)\.", _no_goal_answer, doc)
    doc = doc.replace("candidate under FDA review for", verb_faq)
    doc = doc.replace("candidate under FDA review", verb_faq[: -len(" for")])
    # 5. Event schema: the decision, not the target
    doc = doc.replace('"description":"' + _html.escape(drug) + ' FDA decision: FDA PDUFA target decision date. Facts only, not advice."',
                      '"description":"' + _html.escape(drug) + f' FDA decision: {word} on {P}. Facts only, not advice."')
    doc = re.sub(r'"startDate":"\d{4}-\d{2}-\d{2}","endDate":"\d{4}-\d{2}-\d{2}"',
                 f'"startDate":"{dcd}","endDate":"{dcd}"', doc)
    # 2026-12-08 red team (RHHBY-gazyva): pages written with json.dumps spacing and a month
    # window ("startDate": "2026-12") kept the pending Event; match that shape too.
    doc = re.sub(r'("description": ")' + re.escape(_html.escape(drug)) + r' FDA decision: FDA PDUFA target decision date\. Facts only, not advice\."',
                 lambda m: m.group(1) + _html.escape(drug) + f' FDA decision: {word} on {P}. Facts only, not advice."', doc)
    doc = re.sub(r'"startDate": "\d{4}-\d{2}(?:-\d{2})?", "endDate": "\d{4}-\d{2}(?:-\d{2})?"',
                 f'"startDate": "{dcd}", "endDate": "{dcd}"', doc)
    # the window shape of the meta/og description ("RHHBY's FDA PDUFA target is Dec 2026 for
    # Gazyva (...)"): independent of the title, which an earlier run may already have rewritten
    doc = re.sub(r"(" + re.escape(tk) + r"(?:&#x27;|')s) FDA PDUFA target is (?:Q[1-4] \d{4}|H[12] \d{4}|[A-Z][a-z]{2,8}\.? \d{4}) for (.+?)(?=\. )",
                 lambda m: f"{m.group(1)} {m.group(2)} was "
                           f"{'approved by the FDA' if ok else 'issued a Complete Response Letter by the FDA'} on {P}", doc)
    # 6. title / og:title / WebPage name / descriptions (one string, several carriers)
    # Audit 2026-09-07 C4: the " | pdufa.bio" suffix is optional. fix_meta_lengths.py strips it
    # on the same run, so a page decided on a later day than its title was fitted (GILD
    # bictegravir/lenacapavir, RARE DTX401) never matched here and kept "PDUFA date:" over an
    # Approved body. test_no_past_target_pending_pages.py now fails that shape.
    tm = re.search(r"<title>([A-Z]{1,6} (?:PDUFA date|FDA decision expected): (.+?), (?:by )?([A-Z][a-z]{2} \d{1,2},? \d{4}))(?: \| pdufa\.bio)?</title>", doc)
    if not tm:
        # 2026-09-15: a title fix_event_page_windows.py already stripped the date from
        # ("GILD PDUFA date: Trodelvy | pdufa.bio") or fitted with a window label
        tm = re.search(r"<title>([A-Z]{1,6} (?:PDUFA date|FDA decision expected): (.+?)(?:, (?:by )?(?:Q[1-4] \d{4}|[A-Z][a-z]{2,8} \d{4}))?)(?: \| pdufa\.bio)?</title>", doc)
    if tm:
        old_title, tdrug = tm.group(1), tm.group(2)
        new_title = f"{tk} FDA decision: {tdrug}, {word} {P}"
        doc = doc.replace(old_title, new_title)
        doc = re.sub(r"(&#x27;s|'s) FDA PDUFA date is [A-Z][a-z]{2} \d{1,2},? \d{4} for " + re.escape(tdrug),
                     rf"\1 {tdrug} was {'approved by the FDA' if ok else 'issued a Complete Response Letter by the FDA'} on {P}", doc)
        doc = re.sub(r"(&#x27;s|'s) FDA PDUFA (?:decision is expected in [^ ]{2,3} ?\d{4}|date is not sourced) for " + re.escape(tdrug),
                     rf"\1 {tdrug} was {'approved by the FDA' if ok else 'issued a Complete Response Letter by the FDA'} on {P}", doc)
    return doc


def announcement_wording(doc, dcd):
    """Audit 09-20 P0-A: the date held is the sponsor's announcement day, not the FDA's action
    day. Every template phrase that asserts the FDA acted ON that day is restated; the outcome
    is unchanged. Idempotent: each replacement matches only the asserting form."""
    P = pretty(dcd)
    rep = [(f"was approved by the FDA on {P}", f"had its FDA approval announced by the sponsor on {P} (the filing does not state the day the FDA acted)"),
           (f"drug, approved by the FDA on {P} for", f"drug whose FDA approval the sponsor announced on {P} (FDA action day not stated), for"),
           (f"approved by the FDA on {P} for", f"whose FDA approval the sponsor announced on {P} (FDA action day not stated), for"),
           (f"FDA decision <b>Approved {P}</b>", f"FDA decision <b>Approved (announced {P})</b>"),
           (f"FDA decision</span><b>Approved {P}</b>", f"FDA decision</span><b>Approved (announced {P})</b>"),
           (f"on {P}: Approved.", f"on {P}: Approved (the sponsor's announcement date; the filing does not state the day the FDA acted)."),
           (f", Approved {P}", f", Approval announced {P}"),
           (f"FDA decision: Approved on {P}. Facts only", f"FDA decision: Approval announced by the sponsor on {P}. Facts only"),
           # 2026-11-21 red team: CAPR's CRL is known only from Capricor's release, which gives no letter date
           (f"received a Complete Response Letter from the FDA on {P}",
            f"received a Complete Response Letter from the FDA, announced on {P}"),
           (f" on {P}: Complete Response Letter.",
            f" (announced {P}; the letter's own date is not public): Complete Response Letter."),
           (f"FDA decision <b>Complete Response Letter {P}</b>", f"FDA decision <b>Complete Response Letter (announced {P})</b>"),
           (f"FDA decision</span><b>Complete Response Letter {P}</b>",
            f"FDA decision</span><b>Complete Response Letter (announced {P})</b>"),
           # 2026-12-11 (VNDA Quimilza): the title, schema description and lede still dated the letter itself
           (f", Complete Response Letter {P}", f", CRL announced {P}"),
           (f"was issued a Complete Response Letter by the FDA on {P}",
            f"was issued a Complete Response Letter by the FDA, announced on {P}"),
           (f"FDA decision: Complete Response Letter on {P}. Facts only",
            f"FDA decision: Complete Response Letter announced on {P}. Facts only")]
    for a, b in rep:
        doc = doc.replace(a, b)
    # the meta description must stay under the 158-char budget or fix_meta_lengths trims it
    # mid-clause ("... (Recurrent or)."); say it compactly there
    def _desc(m):
        cur = _html.unescape(m.group(2))
        mm = re.match(r"^([A-Z]{1,6})'s (.+?) had its FDA approval announced by the sponsor on "
                      r"([A-Z][a-z]+ \d{1,2}, \d{4}) \(the filing does not state the day the FDA acted\)", cur)
        if not mm:
            return m.group(0)
        new = (f"{mm.group(1)}'s {mm.group(2)}: FDA approval announced by the sponsor on {mm.group(3)}; "
               f"the FDA action day is not stated, so no goal-date margin is published.")
        return m.group(1) + _html.escape(new, quote=True) + m.group(3)
    doc = re.sub(r'(<meta name="description" content=")([^"]*)(")', _desc, doc, count=1)
    doc = re.sub(r'(<meta property="og:description" content=")([^"]*)(")', _desc, doc, count=1)
    return doc


def sourced_wording(doc, dcd, acted):
    """2026-12-07 (quote audit): the reverse of announcement_wording(). A row first held as announcement-only
    (decision_date_unsourced) got those phrases; when the FDA's own record later dates the action
    (sync_fda_action_dates: Drugs@FDA, the letter), nothing took them back out, so TEVA IGALMI and CYTK MYQORZO
    kept "on November 16, 2026: Approved (the sponsor's announcement date; the filing does not state the day the
    FDA acted)" under a banner giving the FDA's November 13, and CAPR said its letter's date "is not public" beside
    the November 20 letter. Idempotent: each replacement matches only the announcement form."""
    P, A = pretty(dcd), pretty(acted)
    rep = [(f"had its FDA approval announced by the sponsor on {P} (the filing does not state the day the FDA acted)",
            f"was approved by the FDA on {A}"),
           (f"drug whose FDA approval the sponsor announced on {P} (FDA action day not stated), for",
            f"drug, approved by the FDA on {A} for"),
           (f"whose FDA approval the sponsor announced on {P} (FDA action day not stated), for",
            f"approved by the FDA on {A} for"),
           (f"FDA decision <b>Approved (announced {P})</b>", f"FDA decision <b>Approved {A}</b>"),
           (f"FDA decision</span><b>Approved (announced {P})</b>", f"FDA decision</span><b>Approved {A}</b>"),
           (f"on {P}: Approved (the sponsor's announcement date; the filing does not state the day the FDA acted).",
            f"on {A}: Approved."),
           (f", Approval announced {P}", f", Approved {A}"),
           (f"FDA decision: Approval announced by the sponsor on {P}. Facts only", f"FDA decision: Approved on {A}. Facts only"),
           (f"received a Complete Response Letter from the FDA, announced on {P}",
            f"received a Complete Response Letter from the FDA on {A}"),
           (f" (announced {P}; the letter's own date is not public): Complete Response Letter.",
            f" on {A}: Complete Response Letter."),
           (f"FDA decision <b>Complete Response Letter (announced {P})</b>", f"FDA decision <b>Complete Response Letter {A}</b>"),
           (f"FDA decision</span><b>Complete Response Letter (announced {P})</b>",
            f"FDA decision</span><b>Complete Response Letter {A}</b>"),
           # 2026-12-11: reverses of the three CRL phrases announcement_wording() gained the same day
           (f", CRL announced {P}", f", Complete Response Letter {A}"),
           (f"was issued a Complete Response Letter by the FDA, announced on {P}",
            f"was issued a Complete Response Letter by the FDA on {A}"),
           (f"FDA decision: Complete Response Letter announced on {P}. Facts only",
            f"FDA decision: Complete Response Letter on {A}. Facts only")]
    for a, b in rep:
        doc = doc.replace(a, b)
        # the same sentences sit in JSON-LD with the apostrophe escaped
        doc = doc.replace(a.replace("'", "&#x27;"), b.replace("'", "&#x27;"))
    return doc


def load_hand_links():
    """{event-page slug: decision slug} a human verified. Audit 2026-09-06 NEW-2: two shapes
    the automatic rules refuse and should keep refusing -- several same-sponsor decisions
    matching one drug token (MRK-keytruda), and a decision filed under a partner's ticker
    (ONC's Ziihera, decided under JAZZ). Cross-ticker matching was tried in August and
    rejected for matching on shared vocabulary; a reviewed entry is the safe path."""
    try:
        d = json.load(io.open(os.path.join(HERE, "_event_page_decisions.json"),
                              encoding="utf-8"))
        HAND_META.update({x["slug"]: x for x in d.get("links", [])})
        return {x["slug"]: x["decision"] for x in d.get("links", [])}
    except Exception:
        return {}


# 2026-11-21: a hand link to an archive-only decision may carry the FDA's own action day (a letter dated before the
# sponsor's announcement: Klygefa, FDA letter Nov 13, AstraZeneca Nov 16). Without it the page said "approved by the
# FDA on November 16", the announcement day.
HAND_META = {}


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    decided = [r for r in rows if r.get("type") == "PDUFA"
               and str(r.get("st", "")).lower() == "decided" and r.get("dcd")]
    archive = load_archive()
    hand = load_hand_links()
    pending_urls = {str(r.get("url") or "") for r in rows if r.get("type") == "PDUFA"
                    and str(r.get("st", "")).lower() not in ("decided", "withdrawn")}
    # 2026-12-08 red team (RHHBY-gazyva-pmn): enrich_event_pages.py writes the sibling note
    # ("Also under FDA review from ...: Gazyva, Dec 2026") on PENDING pages only and never
    # revisits a decided one, so the note outlived the sibling's own decision. A decided page's
    # note is rebuilt from the siblings still pending, and removed when none is.
    import event_pages as EP            # noqa: E402
    import enrich_event_pages as EN     # noqa: E402
    sib_groups = {}
    for x in EP.pending_rows(rows):
        sib_groups.setdefault((str(x.get("t") or "").upper(), EP.drug_token(x)), []).append(x)

    def sib_note(r, doc):
        if "<!--SIB:BEGIN-->" not in doc:
            return doc
        sibs = [x for x in sib_groups.get((str(r.get("t") or "").upper(), EP.drug_token(r)), [])
                if x.get("id") != r.get("id")]
        html_ = ""
        if sibs:
            parts = []
            for x in sorted(sibs, key=lambda x: x.get("d") or ""):
                xu = EP.resolve(x)
                tr = (x.get("_d") or {}).get("trial")
                lab = f"{EN.esc(EP.drug_of(x))}" + (f" ({EN.esc(tr)})" if tr else "") + f", {EN.esc(EN.pretty(x))}"
                parts.append(f'<a href="{EN.esc(xu)}">{lab}</a>' if xu else lab)
            html_ = ('<!--SIB:BEGIN--><p class="note" style="margin:8px 0">Also under FDA review from '
                     f'{EN.esc(r.get("company") or str(r.get("t") or "").upper())}, as a separate application: '
                     + "; ".join(parts) + ".</p><!--SIB:END-->")
        return re.sub(r"<!--SIB:BEGIN-->.*?<!--SIB:END-->", lambda m: html_, doc, flags=re.S)

    changed = skipped = 0
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        m = re.match(r"([A-Z]{1,6})(?:-(.+))?$", slug)
        if not m:
            continue
        tk, drug_part = m.group(1), (m.group(2) or "").replace("-", " ")
        tk_cands = [r for r in decided if str(r.get("t", "")).upper() == tk]
        if not tk_cands and tk not in archive and slug not in hand:
            continue
        doc0 = io.open(p, encoding="utf-8", errors="replace").read()
        # 2026-12-25 (CAMRF CAM2029 resubmission): a page that a PENDING dataset row links is that row's event,
        # and the dataset says it is undecided, so no decision banner goes on it, from the dataset or the
        # archive. /pdufa/CAMRF-cam2029-acromegaly-resub (the Dec 22, 2026 resubmission, goal date not
        # announced) took the Dec 18, 2026 CRL of the application it answers, whose row has the same name
        # tokens, because a not-announced page states no target date to filter on. A hand link still wins.
        if f"/pdufa/{slug}" in pending_urls and slug not in hand:
            if E in doc0:
                io.open(p, "w", encoding="utf-8").write(doc0.split(B, 1)[0] + doc0.split(E, 1)[1])
                changed += 1
                print(f"  REMOVED banner on /pdufa/{slug}: a pending dataset row links this page")
            continue
        # Already bannered: the page has named its decision. Re-validate THAT decision only
        # (dataset first, archive second) so a re-run is idempotent -- the rewrites below
        # change the title and remove the target-date fact the first-pass matching reads.
        # A HAND-VERIFIED link outranks every automatic rule below (and outranks the
        # re-validation pass, which would otherwise strip it every run).
        if slug in hand:
            hm = re.match(r"^([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", hand[slug])
            if hm:
                dtk, ddate = hm.group(1), hm.group(2)
                a_hit = next((x for x in archive.get(dtk, []) if x[0] == ddate), None)
                d_hit = next((r for r in decided if str(r.get("t", "")).upper() == dtk
                              and str(r.get("dcd")) == ddate), None)
                if a_hit or d_hit:
                    nm = (d_hit.get("name") if d_hit else a_hit[2])
                    oc_h = (str(d_hit.get("oc")) if d_hit
                            else ("Approved" if a_hit[1] == "ap" else "CRL"))
                    cands = [{"t": dtk, "name": nm, "oc": oc_h, "dcd": ddate,
                              "d": (d_hit.get("d") if d_hit else None),
                              # 2026-11-17: carry the row's provenance so an unsourced FDA day states no margin
                              # (/pdufa/BTAI read "2 days after its November 14 goal" for Teva's announcement day)
                              "dp": (d_hit.get("dp") if d_hit else None),
                              "_d": (d_hit.get("_d") if d_hit else
                                     {k: HAND_META.get(slug, {}).get(k) for k in ("fda_action_date", "brand")
                                      if HAND_META.get(slug, {}).get(k)}),
                              "_archive": not bool(d_hit), "_hand": True}]
                else:
                    print(f"  SKIP /pdufa/{slug}: hand link {hand[slug]} not found in the "
                          f"dataset or the archive")
                    skipped += 1
                    continue
        elif (bm := re.search(re.escape(B) + r'.*?href="/fda-decision/' + tk +
                              r'-(\d{4}-\d{2}-\d{2})"', doc0, re.S)):
            want = bm.group(1)
            cands = [r for r in tk_cands if str(r.get("dcd")) == want]
            if not cands:
                cands = [{"t": tk, "name": g, "oc": "Approved" if o == "ap" else "CRL",
                          "dcd": d, "d": None, "_archive": True}
                         for d, o, g in archive.get(tk, []) if d == want]
            # a bannered page whose banner names a DIFFERENT application's decision (the
            # CORT-relacorilant case: page target 12-17, banner goal 07-11) loses the banner
            tgt = re.search(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>(\d{4}-\d{2}-\d{2})</b>', doc0)
            if tgt and cands and not cands[0].get("_archive"):
                td = dt.date.fromisoformat(tgt.group(1))
                cands = [r for r in cands if re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d")))
                         and abs((dt.date.fromisoformat(str(r["d"])) - td).days) <= 14]
            # 2026-10-03: the same-brand-different-indication rule on re-validation too. /pdufa/ARQT-zoryve
            # (the infant atopic-dermatitis sNDA, pending) carried the 2026-06-29 plaque-psoriasis approval.
            pim2 = (re.search(r"under FDA review for ([^.\"<]{4,120})", doc0)
                    or re.search(r"approved by the FDA on [A-Z][a-z]+ \d{1,2}, \d{4} (?:for|to treat) ([^.\"<]{4,120})", doc0))
            if pim2 and cands:
                _pt = toks(pim2.group(1)) - {"with", "from", "years", "older", "patients", "adults", "children", "disease"}
                cands = [r for r in cands if not (_pt and toks(((r.get("_d") or {}).get("indication") or ""))
                                                  and not (_pt & toks(((r.get("_d") or {}).get("indication") or ""))))]
            if not cands:
                if E in doc0:
                    new = doc0.split(B, 1)[0] + doc0.split(E, 1)[1]
                    io.open(p, "w", encoding="utf-8").write(new)
                    changed += 1
                    print(f"  REMOVED banner on /pdufa/{slug}: decision {want} does not belong "
                          f"to this page's application (target {tgt.group(1) if tgt else '?'})")
                continue
        elif drug_part:
            dtoks = dtoks_of(drug_part)
            cands = [r for r in tk_cands if dtoks & dtoks_of(r.get("name"))]
            if not cands:
                # Alias gap: slug carries the generic (florquinitau), the dataset the
                # code name (MK-6240). The page TITLE is machine-written from the
                # dataset name at creation, so match event-name tokens against it.
                tm = re.search(r"<title[^>]*>[A-Z]{1,6} PDUFA date:\s*([^<]+?),"
                               r"\s*[A-Z][a-z]{2}", doc0)
                ttoks = dtoks_of(tm.group(1)) if tm else set()
                cands = [r for r in tk_cands if ttoks & dtoks_of(r.get("name"))]
            # SAME MOLECULE, DIFFERENT APPLICATION (2026-09-06): /pdufa/CORT-relacorilant is
            # the Dec 17, 2026 GRACE (Cushing's) event, and a token match on "relacorilant"
            # gave it the March 25 ROSELLA (ovarian) approval banner. The page states its
            # own target date; a dataset candidate whose goal date is not that date (within
            # WINDOW) is a different application. Moved dates are already re-stamped by
            # refresh_moved_pdufa_pages before this runs, so the page's date is current.
            tgt = re.search(r'<div class="kv"><span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>(\d{4}-\d{2}-\d{2})</b>', doc0)
            if tgt and cands:
                td = dt.date.fromisoformat(tgt.group(1))
                cands = [r for r in cands if re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d")))
                         and abs((dt.date.fromisoformat(str(r["d"])) - td).days) <= 14]
            # SAME BRAND, DIFFERENT INDICATION (2026-10-03): /pdufa/RHHBY-gazyva is the pending Gazyva
            # lupus application; a token match on "gazyva" gave it the 2026-09-25 idiopathic nephrotic
            # syndrome approval banner. Where the page states its indication and the decided row states
            # one, and they share no disease word, it is a different application.
            pim = re.search(r"under FDA review for ([^.\"<]{4,120})", doc0)
            if pim and cands:
                ptoks = toks(pim.group(1))
                kept = []
                for r in cands:
                    rtoks = toks((r.get("_d") or {}).get("indication") or "")
                    if ptoks and rtoks and not (ptoks & rtoks):
                        print(f"  SKIP /pdufa/{slug}: {r.get('name')} decided for "
                              f"{((r.get('_d') or {}).get('indication') or '')[:50]!r}, page is for {pim.group(1)[:50]!r}")
                        continue
                    kept.append(r)
                cands = kept
            if not cands and f"/pdufa/{slug}" in pending_urls:
                # 2026-12-13: a page that a PENDING dataset row links is that row's event, and the dataset says it is
                # undecided, so no archive decision is stamped on it (AZN Orpathys, Q2 2027, took Calquence's Feb 20
                # approval through this fallback). The row's own decision reaches the page through the dataset.
                continue
            if not cands:
                # Archive fallback (2026-09-06): the dataset never held this event.
                cands = archive_candidates(archive, tk, drug_part, doc0)
                # 2026-11-17: an archive decision that a dataset row already owns (its url is that decision page) is
                # that row's decision, and this page did not match that row. RHHBY's evERA approval (Wilserdly, Nov 16,
                # row url /fda-decision/RHHBY-2026-11-16) was stamped "Approved" on /pdufa/RHHBY-giredestrant, the
                # still-pending lidERA application, through this fallback.
                owned = {str(x.get("url") or "") for x in decided}
                cands = [c for c in cands if f"/fda-decision/{tk}-{c.get('dcd')}" not in owned]
                # the same indication rule for an archive decision that has a dataset row (Gazyva INS)
                if pim and cands:
                    ptoks = toks(pim.group(1))
                    def _ind_ok(c):
                        rr = next((x for x in decided if str(x.get("t", "")).upper() == tk
                                   and str(x.get("dcd")) == str(c.get("dcd"))), None)
                        rt = toks(((rr or {}).get("_d") or {}).get("indication") or "")
                        return not (ptoks and rt and not (ptoks & rt))
                    cands = [c for c in cands if _ind_ok(c)]
                if cands and len(cands) == 1:
                    print(f"  /pdufa/{slug}: no dataset row; resolved from the decisions "
                          f"archive ({cands[0]['dcd']})")
        else:
            # Bare-ticker event pages (re-audit 2026-09-02: /pdufa/JAZZ said "target
            # 2026-08-25" for a drug approved ON that date, 8 days on). These carry the
            # same machine-written title plus an explicit target date, so the match is
            # DOUBLE-anchored: the event's goal date must equal the page's stated
            # target AND the title drug tokens must intersect the event name.
            gm = re.search(r"target date for [A-Z]{1,6} [^<]{0,200}?is (\d{4}-\d{2}-\d{2})",
                           doc0)
            tm = re.search(r"<title[^>]*>[A-Z]{1,6} PDUFA(?: date)?:\s*(.+?)(?:,\s*[A-Z][a-z]{2}| \|)",
                           doc0)
            if not (gm and tm):
                continue
            ttoks = toks(tm.group(1))
            cands = [r for r in tk_cands if str(r.get("d"))[:10] == gm.group(1)
                     and ttoks & toks(r.get("name"))]
            if not cands:
                # ARCHIVE FALLBACK FOR BARE-TICKER PAGES (audit 2026-09-06 NEW-2).
                # The fallback added for drug-slug pages was never wired here, so
                # /pdufa/BIIB sat 55 days past its 2026-08-24 target saying LEQEMBI IQLIK
                # "is under FDA review" while /fda-decision/BIIB-2026-07-13 was published.
                # Same discipline as the slug branch: the archive decision must name this
                # page's drug (title tokens) and fall inside the early window before the
                # page's own stated target, and a CRL never carries forward.
                td = dt.date.fromisoformat(gm.group(1))
                cands = [{"t": tk, "name": g, "oc": "Approved", "dcd": d, "d": None,
                          "_archive": True}
                         for d, o, g in archive.get(tk, [])
                         if o != "crl" and ttoks & toks(g)
                         and -ARCHIVE_EARLY_WINDOW <= (dt.date.fromisoformat(d) - td).days <= 14
                         and not _owned_elsewhere(tk, d, td)]
                if len(cands) == 1:
                    print(f"  /pdufa/{slug}: bare-ticker page resolved from the decisions "
                          f"archive ({cands[0]['dcd']})")
        if not cands:
            continue
        if len(cands) > 1:
            print(f"  SKIP /pdufa/{slug}: {len(cands)} decided events match; a wrong "
                  f"banner is worse than none -- resolve by hand")
            skipped += 1
            continue
        r = cands[0]
        oc = str(r.get("oc") or "Decided")
        archive_only = bool(r.get("_archive"))
        dcd, goal = str(r.get("dcd")), (str(r.get("d")) if r.get("d") else "")
        # 2026-09-26: the FDA's own action date (Drugs@FDA / letter) when held; dcd is the day
        # the sponsor announced it (MRK WINREVAIR: FDA Sep 21, Merck's release Sep 22).
        acted = str((r.get("_d") or {}).get("fda_action_date") or dcd)
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", acted):
            acted = dcd
        try:
            delta = (dt.date.fromisoformat(acted) - dt.date.fromisoformat(goal)).days
        except Exception:
            delta = None
        # Audit 09-14 P0-C: an earliness figure needs a goal that is BOTH day-precision and
        # sourced. BAYRY's banner read "82 days before its November 30, 2026 goal date" on a
        # page whose own FAQ said that goal was never sourced. One owner decides, in
        # site_windows.earliness_allowed, so the renderers cannot disagree with the statistic.
        if not earliness_allowed(r):
            delta = None
        _eb = GW.expected_by_day(r)
        _ebp = f"the {pretty(goal)} date {_eb['who']} expected a decision by" if _eb else ""
        timing = ("" if delta is None else
                  (f" on {_ebp}" if _eb else " on its goal date") if delta == 0 else
                  (f", {-delta} {_dw(-delta)} before {_ebp}" if _eb else
                   f", {-delta} {_dw(-delta)} before its {pretty(goal)} goal date") if delta < 0 else
                  (f", {delta} {_dw(delta)} after {_ebp}" if _eb else
                   f", {delta} {_dw(delta)} after its {pretty(goal)} goal date"))
        ok = oc == "Approved"
        col = "#46d17f" if ok else "#ff8f6b"
        word = "Approved" if ok else ("Complete Response Letter" if oc == "CRL" else oc)
        # The decision may be filed under a PARTNER's ticker (ONC's Ziihera lives at
        # /fda-decision/JAZZ-2026-08-25), so link the deciding ticker, not the page's.
        dtk = str(r.get("t") or tk).upper()
        dec_url = f"/fda-decision/{dtk}-{dcd}"
        has_dec_page = os.path.exists(os.path.join(SITE, "fda-decision", f"{dtk}-{dcd}",
                                                   "index.html"))
        # 2026-12-11: a page built with no_prices (closes not loaded) carries no measured reaction yet
        _nopx = has_dec_page and "closes through the decision day are not loaded yet" in open(
            os.path.join(SITE, "fda-decision", f"{dtk}-{dcd}", "index.html"), encoding="utf-8").read()
        link = (f' <a href="{dec_url}" style="color:#9ec5ff">Decision page with the '
                f'source{"" if _nopx else " and measured reaction"}</a>.' if has_dec_page else "")
        # 2026-10-17: "the FDA decided this application on October 16" stated an FDA action day for RYZUMVI
        # and Enspryng, whose only record is the sponsor's announcement. Say what is held.
        _unsrc = bool((r.get("_d") or {}).get("decision_date_unsourced")) and acted == dcd
        what = (f' &middot; {"approval" if ok else "the decision"} was announced on <b>{pretty(dcd)}</b>; '
                f"the FDA's own record of the action day is not yet posted" if _unsrc else
                f' &middot; the FDA decided this application on <b>{pretty(acted)}</b>'
                + (f' (FDA record; announced {pretty(dcd)})' if acted != dcd else ''))
        banner = (f'{B}<div style="background:#0c1d38;border:1px solid {col};'
                  f'border-radius:10px;padding:11px 14px;margin:10px 0 14px;'
                  f'font-size:14.5px"><b style="color:{col}">{"&#10003;" if ok else "&#10007;"} '
                  f'{_html.escape(word)}</b>{what}'
                  + f'{"" if _unsrc else _html.escape(timing)}.{link}</div>{E}')

        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if B in doc:
            new = doc.split(B, 1)[0] + banner + doc.split(E, 1)[1]
        else:
            anchor = "<!--FRESH:END-->" if "<!--FRESH:END-->" in doc else "</h1>"
            if anchor not in doc:
                print(f"  SKIP /pdufa/{slug}: no insertion anchor")
                skipped += 1
                continue
            i = doc.index(anchor) + len(anchor)
            new = doc[:i] + banner + doc[i:]
        # The pending template phrasing must go with the banner, every run (idempotent:
        # each rewrite matches only the pending form). Drug name for the FAQ question comes
        # from the h1's highlighted span, which is what the page itself calls the drug.
        hm = re.search(r'<h1>[A-Z]{1,6} (?:PDUFA Date|FDA Decision Expected|FDA decision): <span class="g">(.+?)</span></h1>', new)
        page_drug = _html.unescape(hm.group(1)) if hm else str(r.get("name") or "")
        # 2026-09-20: goal_sourced is about the GOAL's provenance only. earliness_allowed now
        # also refuses a row whose ACTION date is an announcement day (TLX), and that row's goal
        # (September 11, sourced) must stay on the page; only the margin and the "approved on"
        # tense change. announcement_wording() rewrites those phrases, idempotently, every run.
        _d = (r.get("_d") or {})
        goal_ok = str(r.get("dp") or "day") == "day" and not _d.get("goal_unsourced")
        _gw = ""
        if str(r.get("dp") or "day") == "month" and not _d.get("goal_unsourced"):
            _gm = re.match(r"^(\d{4})-(\d{2})", str(r.get("dm") or goal))
            if _gm:
                _gw = dt.date(int(_gm.group(1)), int(_gm.group(2)), 1).strftime("%B %Y")
            # say "by" only where the page's own quoted source says "by {Month YYYY}"; a window
            # we cannot read on the page keeps the older sentence
            _src = re.search(r"<!--SRC:BEGIN-->(.*?)<!--SRC:END-->", new, re.S)
            if not (_gw and _src and f"by {_gw}" in _html.unescape(_src.group(1))):
                _gw = ""
        new = decided_language(new, tk, page_drug, word, dcd, goal, archive_only,
                               goal_sourced=goal_ok, goal_window=_gw,
                               eb_who=(GW.expected_by_day(r) or {}).get("who", ""))
        if not archive_only:
            new = sib_note(r, new)
        if acted != dcd:
            new = new.replace(f"approved by the FDA on {pretty(dcd)}", f"approved by the FDA on {pretty(acted)}")
            # Audit 2026-10-03 (Tier 0 acceptance, 2.3, 3.1): the title, sub line and key fact said
            # "Approved September 28" (AbbVie's release day) over a banner giving the FDA's
            # September 25. Where the FDA record dates the action, every "Approved {day}" carrier
            # on the event page states the FDA's day.
            for a_, b_ in ((f", {word} {pretty(dcd)}", f", {word} {pretty(acted)}"),
                           (f"<b>{word} {pretty(dcd)}</b>", f"<b>{word} {pretty(acted)}</b>"),
                           (f"FDA decision: {word} on {pretty(dcd)}.", f"FDA decision: {word} on {pretty(acted)}."),
                           # 2026-11-21: the FAQ answer ("The FDA decided AZN's ... on November 16, 2026: Approved.")
                           (f" on {pretty(dcd)}: {word}.", f" on {pretty(acted)}: {word}.")):
                new = new.replace(a_, b_)
        # 2.3: the brand assigned at approval appears in the event page's title and h1 the same run.
        brand = str(_d.get("brand") or "").strip()
        if brand and word == "Approved" and brand.lower() not in page_drug.lower():
            for pre in (f"{tk} FDA decision: {page_drug},", f'<span class="g">{page_drug}</span></h1>'):
                new = new.replace(pre, pre.replace(page_drug, f"{brand} ({page_drug})", 1))
        # 2026-12-07: the heading says what the page now is. A decided page kept the template's
        # "{TK} PDUFA Date:" h1 under a title and banner that already read as the decision, which a
        # reader (and a site quoting us) takes as a date still to come. Any ticker label ("IRD / VTRS")
        # keeps its place; the drug span is untouched, so the brand step and the readers of the
        # highlighted drug name see the same text.
        new = decided_heading(new)
        if _d.get("decision_date_unsourced"):
            new = announcement_wording(new, dcd)
        elif _d.get("fda_action_date") and re.match(r"^\d{4}-\d{2}-\d{2}$", str(_d.get("fda_action_date"))):
            new = sourced_wording(new, dcd, acted)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            changed += 1
            print(f"  /pdufa/{slug}: {word} {dcd}{timing}")
    # The heading rewrite above runs only on pages this run matched. A bare-ticker page bannered on an earlier run
    # (ROIV, TAK) no longer matches once fix_decided_event_meta has made its title decided, so every page that
    # carries a banner gets the same heading here.
    heads = 0
    for p in glob.glob(os.path.join(SITE, "pdufa", "*", "index.html")):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if B not in doc:
            continue
        new = decided_heading(doc)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            heads += 1
    print(f"decided banners: {changed} page(s) updated, {skipped} skipped; {heads} more heading(s) made decided")
    return 0


if __name__ == "__main__":
    sys.exit(main())

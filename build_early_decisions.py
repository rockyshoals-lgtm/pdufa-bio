# -*- coding: utf-8 -*-
"""build_early_decisions.py -- "Does the FDA decide on the PDUFA date?" answered from our archive.

Red team 2026-08-24 s5: our sourced decision pages hold BOTH the PDUFA goal date and the ACTUAL
action date, each with a primary source. That combination is what makes this question answerable
and it is not something a calendar-only competitor can publish.

THE DENOMINATOR CAUTION (08-12g), honoured here rather than mentioned
Our archive's COVERAGE grows sharply across its window -- roughly sevenfold -- because we started
sourcing decisions systematically only recently. A rate computed over the whole corpus would
measure our own collection habits, not the FDA. So this page restricts itself to:

    * decisions in ONE year (2026), and
    * only those whose outcome AND both dates are backed by a primary source we link.

The inclusion rule is printed ON the page, the n is printed next to every number, and where the
sample is small the page says so instead of implying precision it does not have. If the sample
is below MIN_N the page states the cases individually and computes no rate at all -- a
percentage from a handful of events would be theatre.

    python build_early_decisions.py [--year 2026] [--min-n 8] [--dry-run]
"""
import argparse, datetime as dt, glob, html, io, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import goal_wording as GW  # noqa: E402  (2027-01-02 OMW)
from site_windows import earliness_allowed  # noqa: E402  -- the one owner of "may we measure"
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)
OUT = os.path.join(SITE, "research", "fda-decision-timing")
MON = ["January", "February", "March", "April", "May", "June", "July", "August",
       "September", "October", "November", "December"]



def _dw(n, title=False):
    """'day' for |n| == 1, else 'days' (2026-09-23: MRK's +1 shipped as "1 Days Late" in a
    <title> and "1 days after its" in the meta description; GSK/SPRO/VTRS had "1 Days Early")."""
    w = "day" if abs(int(n)) == 1 else "days"
    return w.title() if title else w

def esc(s):
    return html.escape(str(s or ""), quote=True)


def pretty(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{MON[m - 1]} {d}, {y}"


def act_day(r):
    """The day that puts a decision in a year: the FDA's recorded action day, else the day held on the row.

    2027-01-01: the year was read off the page's own date (the announcement day where the two differ), so an FDA
    action of December 31 announced on January 4 would have been counted in the new year and been missing from the
    year the FDA acted in. The since-2024 page already counts by the FDA's day."""
    fda = str((r.get("_d") or {}).get("fda_action_date") or "")[:10]
    return fda if re.match(r"^\d{4}-\d{2}-\d{2}$", fda) else str(r.get("dcd") or "")[:10]


def collect_all(year):
    """Every `year` Decided row carrying both dates, sourced or not, with the reason if not.

    Needed for the exclusion disclosure: a page that filters has to be able to say what the
    filter removed and which way it points.
    """
    src = open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
               errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    out = []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st", "")).lower() != "decided":
            continue
        goal, actual = str(r.get("d") or ""), str(r.get("dcd") or "")
        if r.get("dp") != "day":
            continue                       # see collect(): precision, not format
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", goal) or \
           not re.match(r"^\d{4}-\d{2}-\d{2}$", actual) or not act_day(r).startswith(str(year)):
            continue
        tk = str(r.get("t") or "").upper()
        page = os.path.join(SITE, "fda-decision", f"{tk}-{actual}", "index.html")
        sourced, why = os.path.exists(page), "no decision page published"
        if sourced:
            doc = open(page, encoding="utf-8", errors="replace").read()
            low = doc.lower()
            if "price-only" in low or "outcome unverified" in low:
                sourced, why = False, "outcome not verified against a filing"
            elif not re.search(r'href="https?://(?!www\.pdufa\.bio)', doc):
                sourced, why = False, "no primary source linked"
        out.append({"ticker": tk, "goal": goal, "actual": actual, "sourced": sourced,
                    "why": "" if sourced else why,
                    "delta": (dt.date.fromisoformat(actual)
                              - dt.date.fromisoformat(goal)).days})
    return out


def provenance_exclusions(year):
    """[(ticker, why)] for day-precision decided rows in `year` with a sourced outcome that the
    one-owner gate (site_windows.earliness_allowed) keeps out because a DATE has no provenance."""
    src = open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
               errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("[") :])
    out = []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st", "")).lower() != "decided":
            continue
        if not act_day(r).startswith(str(year)):
            continue
        d = r.get("_d") or {}
        tk = str(r.get("t") or "").upper()
        # 2026-10-24 (census backfill): rows whose goal is only a month or quarter were silently absent from this
        # list, and the per-row search result (census_note, written by apply_1024_census_and_gazyva.py) was not shown.
        # Both are now named, so every decided 2026 application on the calendar is either counted or explained.
        if r.get("dp") != "day":
            if d.get("fda_action_date") or d.get("decision_date_unsourced"):
                why = str(d.get("census_note") or "").split(": ", 1)[-1].rstrip(".") or \
                    "the sponsor stated the goal only as a month or quarter"
                out.append((tk, why))
            continue
        if earliness_allowed(r):
            continue
        if d.get("census_note") and not d.get("decision_date_unsourced"):
            why = str(d["census_note"]).split(": ", 1)[-1].rstrip(".")
            out.append((tk, why))
        elif d.get("decision_date_unsourced"):
            out.append((tk, "the date held is the sponsor's announcement day; the filing does "
                            "not state the day the FDA acted"))
        elif d.get("goal_unsourced"):
            out.append((tk, "no sponsor filing states a goal date"))
    return sorted(set(out))


def collect(year):
    """Sourced decisions in `year` that state BOTH a goal date and an actual action date."""
    src = open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
               errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    out = []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st", "")).lower() != "decided":
            continue
        goal, actual = str(r.get("d") or ""), str(r.get("dcd") or "")
        # PRECISION, not format (2026-09-10). This tested only that the goal date LOOKED like a
        # day, so a goal we manufactured by rounding a sponsor's "third quarter of calendar year
        # 2026" up to 2026-09-30 passed cleanly. Four such rows (PFE/ROIV brepocitinib, TAK
        # oveporexton, PTGX rusfertide) were the four largest "early" margins on this page
        # (-34, -33, -34, -56 days) and moved the median from -1.0 to -2.5 days. A quarter-end
        # placeholder is the LAST day of the stated quarter, so any real action inside that
        # quarter scores as early, by the maximum possible margin, in the flattering direction.
        # Only a sponsor-announced DAY can measure earliness against a day.
        if r.get("dp") != "day":
            continue
        # PROVENANCE OF THE GOAL, not just of the decision (2026-09-18). Precision alone still
        # let through a row whose "goal date" was the ACTION date copied over: every one of the
        # nine rows in the "landed on the goal date" bucket had goal == actual. Seven of those
        # nine turned out to be real -- the sponsor stated that exact day and the FDA acted on it,
        # verified in each company's own filing -- but two did not. Merck never published a goal
        # date for Lipfendra (a CNPV-voucher review), and Otsuka publishes nothing searchable for
        # centanafadine. A margin of zero measured against a date we invented is not a measurement
        # of FDA punctuality, so a row that says its goal is unsourced leaves the statistic while
        # keeping its approval.
        # 2026-09-20: one owner. site_windows.earliness_allowed carries the precision gate above,
        # the goal-provenance gate (goal_unsourced) and the action-date-provenance gate
        # (decision_date_unsourced -- TLX Pixclara: an announcement day is not an FDA action day).
        if not earliness_allowed(r):
            continue
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", goal) or \
           not re.match(r"^\d{4}-\d{2}-\d{2}$", actual):
            continue
        if not act_day(r).startswith(str(year)):
            continue
        tk = str(r.get("t") or "").upper()
        page = os.path.join(SITE, "fda-decision", f"{tk}-{actual}", "index.html")
        if not os.path.exists(page):
            continue                       # no published decision page = not our sourced record
        doc = open(page, encoding="utf-8", errors="replace").read()
        low = doc.lower()
        if "price-only" in low or "outcome unverified" in low:
            continue                       # price-inferred: excluded by the inclusion rule
        if not re.search(r'href="https?://(?!www\.pdufa\.bio)', doc):
            continue                       # no primary source linked
        # 2026-09-20 (moat audit item 2, and the mirror of P0-A): where we hold the FDA's own
        # letter, the letter states the ACTION date and that is what a margin measures. ACHV's
        # CRL is dated Friday June 20 (its goal day); the company announced it Monday June 22.
        # UNCY's is dated June 29 (its goal day); announced June 30. Both had been counted as
        # "late" against announcement days. The page slug keeps the announcement day (it is the
        # page's id); the statistic uses the FDA's date and the row carries both.
        fda_date = str((r.get("_d") or {}).get("fda_action_date") or "")
        measured = fda_date if re.match(r"^\d{4}-\d{2}-\d{2}$", fda_date) else actual
        delta = (dt.date.fromisoformat(measured) - dt.date.fromisoformat(goal)).days
        dd = r.get("_d") or {}
        out.append({"ticker": tk, "drug": r.get("name") or "", "goal": goal,
                    # 2026-12-24 (OMW): _d.announcement_date is the release's own day where the page (slug) is keyed
                    # to the next trading day (SMMT-2026-11-16, Summit's Sunday Nov 15 release)
                    "actual": measured, "announced": (str(dd.get("announcement_date") or actual)
                                                      if str(dd.get("announcement_date") or actual) != measured
                                                      else None),
                    "delta": delta, "outcome": r.get("oc") or "",
                    "slug": f"{tk}-{actual}",
                    "fda_url": dd.get("fda_action_source_url") or "",
                    "fda_record": dd.get("fda_action_record") or "",
                    # 2027-01-02 (coordinator's call): the company gave only a day it expected a decision by
                    "expected_by": (GW.expected_by_day(r) or {}).get("who", ""),
                    # one FDA action = one observation (see below)
                    "key": dd.get("fda_action_record") and (dd.get("fda_action_record"), measured)
                           or (goal, measured, re.sub(r"[^a-z]", "", str(r.get("name") or "").lower())[:12])})
    # ONE FDA ACTION, ONE OBSERVATION (2026-09-26). Co-listed partner rows -- GSK and SPRO for
    # tebipenem, JAZZ and ZYME for Ziihera -- are one application and one FDA action each, and
    # were counted twice. Now that every row carries the FDA record it rests on (NDA 215960 ORIG-1
    # for both tebipenem rows), duplicates are merged on it; rows without a record merge on
    # goal + action date + drug. The merged row lists both tickers.
    merged = {}
    for x in out:
        k = x["key"]
        if k in merged:
            merged[k]["ticker"] = "/".join(sorted(set(merged[k]["ticker"].split("/") + [x["ticker"]])))
            continue
        merged[k] = x
    out = list(merged.values())
    out.sort(key=lambda x: x["delta"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--min-n", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rec = collect(a.year)
    n = len(rec)
    print(f"sourced {a.year} decisions with both dates: {n}")
    for r in rec:
        print(f"   {r['ticker']:<6} goal {r['goal']}  actual {r['actual']}  "
              f"{r['delta']:+d}d  {r['outcome']}")
    if not rec:
        print("nothing to publish")
        return 0

    early = [r for r in rec if r["delta"] < 0]
    onday = [r for r in rec if r["delta"] == 0]
    late = [r for r in rec if r["delta"] > 0]
    enough = n >= a.min_n

    rows = "".join(
        f'<a class="row" href="/fda-decision/{esc(r["slug"])}" style="display:flex;'
        f'justify-content:space-between;gap:12px;background:#0c1d38;border:1px solid #1e3a63;'
        f'border-radius:10px;padding:11px 13px;margin:8px 0;color:#eef4fc">'
        f'<span><b>{esc(r["ticker"])}</b> &middot; {esc(str(r["drug"])[:38])}</span>'
        f'<span style="color:#9db3d4">goal {esc(pretty(r["goal"]))} &rarr; '
        f'<b style="color:#eef4fc">{esc(pretty(r["actual"]))}</b>'
        + (f' <span style="font-size:12px">(FDA action date; announced {esc(pretty(r["announced"]))})</span>' if r.get("announced") else "")
        + f' <b style="color:{"#46d17f" if r["delta"] < 0 else "#9db3d4"}">'
        f'{r["delta"]:+d} {_dw(r["delta"])}</b></span></a>' for r in rec)

    # 2026-09-26 (audit item 4): every action date is the FDA's own, and the page shows where each
    # one comes from -- Drugs@FDA (submission status date + approval letter), the FDA's approval
    # letter or notice for CBER products, or the FDA's released Complete Response Letter. A press
    # release date never measures a margin here (tests/test_timing_action_dates_fda.py).
    n_fda = sum(1 for r in rec if "fda.gov" in (r.get("fda_url") or ""))
    records = (
        f'<h2>Where each action date comes from</h2><div class="note" style="font-size:13.5px;'
        f'color:#9db3d4;line-height:1.8">{n_fda} of {n} action dates on this page are taken from the '
        f'FDA\'s own record, not from a company announcement: Drugs@FDA (the submission\'s approval '
        f'date and the FDA\'s approval letter), the FDA\'s approval letter or notice for biologics '
        f'reviewed by CBER, or the Complete Response Letter the FDA released. Where a company announced '
        f'a decision a day or more after the FDA acted, the row shows both dates. '
        + "; ".join(f'<b>{esc(r["ticker"])}</b> <a href="{esc(r["fda_url"])}" rel="noopener">'
                    f'{esc(r["fda_record"] or "FDA record")}</a>' for r in rec if r.get("fda_url"))
        + '. The full list, with every letter: <a href="/fda-approval-letters">FDA approval letters</a>.</div>')
    # 2027-01-02 (coordinator's call): say which goal dates are a company's "expected to decide by" day
    _eb = [r for r in rec if r.get("expected_by")]
    records += (
        f'<h2>Where each goal date comes from</h2><div class="note" style="font-size:13.5px;color:#9db3d4;'
        f'line-height:1.8">Goal dates come from the company\'s own filing or release. Where a company gave only an exact '
        f'day by which it expected an FDA decision, without calling it a PDUFA date or goal date, that day is used as '
        f'the goal date'
        + (f': {len(_eb)} of the {n} decisions here. '
           + "; ".join(f'<b>{esc(r["ticker"])}</b> <a href="/fda-decision/{esc(r["slug"])}">{esc(str(r["drug"])[:40])}</a> '
                       f'({esc(r["expected_by"])}, {esc(pretty(r["goal"]))})' for r in _eb)
           + '.' if _eb else '; none of the decisions here rests on such a day.')
        + ' Their pages name the day as the date the company expected a decision by. A month alone is never used.</div>')
    if enough:
        # 2026-12-24 (SEO thread): AI answers to "what percentage of drugs are approved on their PDUFA date" quote a
        # share; the counts now carry theirs. Shares of these decisions' timing only: approvals and CRLs alike, not a rate
        # of approval, and nothing about any future decision.
        _pc = lambda k: f"{100 * k / n:.0f}%"
        headline = (f"Of the <b>{n}</b> {a.year} FDA decisions in this archive whose outcome and "
                    f"dates we have checked against a primary source, <b>{len(early)}</b> ({_pc(len(early))}) came "
                    f"<b>before</b> the PDUFA goal date, <b>{len(onday)}</b> ({_pc(len(onday))}) landed on it, and "
                    f"<b>{len(late)}</b> ({_pc(len(late))}) came after. The shares are of decision timing, approvals and "
                    f"Complete Response Letters together, not of approvals.")
    else:
        headline = (f"This archive currently holds <b>{n}</b> {a.year} decision"
                    f"{'s' if n != 1 else ''} whose outcome and dates are both backed by a "
                    f"primary source; too few to quote a rate from, so they are listed "
                    f"individually below rather than turned into a percentage.")

    med = ""
    if enough:
        ds = sorted(r["delta"] for r in rec)
        m = ds[len(ds) // 2] if len(ds) % 2 else (ds[len(ds) // 2 - 1] + ds[len(ds) // 2]) / 2
        # print 2.5, not 2: an even-sized sample has a fractional median and rounding it down
        # overstates precision in the flattering direction
        mtxt = f"{abs(m):.1f}".rstrip("0").rstrip(".")
        med = (f" The median decision landed <b>{mtxt} day"
               f"{'s' if abs(m) != 1 else ''} {'before' if m < 0 else 'after'}</b> the goal date.")

    # ---- EXCLUSION DISCLOSURE ------------------------------------------------------------
    # Red team 2026-08-26: the inclusion rule is not independent of the thing being measured.
    # Excluding decisions we could not source removed six 2026 records, none of them early, and
    # moved the "before" share from 13/24 to 13/18. Their proposed sentence was that all six
    # "landed on the goal date" -- but checking the data first shows that is not quite true, and
    # the truth matters: EVERY unsourced decided row in the archive carries an action date equal
    # to its goal date (6 of 6), while sourced rows differ 14 times in 18. That is the signature
    # of a PLACEHOLDER, not of measurement. So the six cannot be counted as on-time either;
    # their action date was simply never confirmed. Neither 13/18 nor 13/24 is a clean estimate,
    # and the page says so rather than quietly picking the flattering one.
    allrows = collect_all(a.year)
    ex = [r for r in allrows if not r["sourced"]]
    ex_eq = [r for r in ex if r["delta"] == 0]
    ex_early = [r for r in ex if r["delta"] < 0]
    # 2026-09-20 (audit P0-A): rows left out because one of the two DATES has no provenance,
    # named on the page with the reason, so the exclusion is visible where the number is.
    prov_ex = provenance_exclusions(a.year)
    disclosure = ""
    if prov_ex:
        # partner rows of one application (PFE/ROIV brepocitinib) share a reason: one entry, tickers joined
        _g = {}
        for t, why in prov_ex:
            _g.setdefault(why, []).append(t)
        prov_ex = [("/".join(sorted(set(ts))), why) for why, ts in _g.items()]
        prov_ex.sort()
        items = "; ".join(f"<b>{esc(t)}</b> ({esc(why)})" for t, why in prov_ex)
        disclosure += (
            f'<h2>Left out because a date has no document behind it</h2>'
            f'<div class="note" style="font-size:13.5px;color:#9db3d4;line-height:1.7">'
            f'{len(prov_ex)} {a.year} decision{"s" if len(prov_ex) != 1 else ""} with a sourced '
            f'outcome {"are" if len(prov_ex) != 1 else "is"} not counted above: {items}. A margin '
            f'is the difference of two dates, and both have to come from a document that states '
            f'them. These rows keep their approval and their decision page; they re-enter the '
            f'statistic if the missing date is documented.</div>')
    if ex:
        names = ", ".join(sorted(r["ticker"] for r in ex))
        disclosure += (
            f'<h2>What this sample can and cannot tell you</h2>'
            f'<div class="note" style="font-size:13.5px;color:#9db3d4;line-height:1.7">'
            f'<b style="color:#f0c86a">The inclusion rule is not independent of the answer.</b> '
            f'{len(ex)} further {a.year} decision{"s" if len(ex) != 1 else ""} '
            f'({esc(names)}) are recorded as decided but are left out above because we have not '
            f'checked them against a primary source. An early or unexpected decision tends to '
            f'produce a company press release, and a press release is what gives us a source to '
            f'check, so the decisions we can verify may skew early. Counting the excluded '
            f'{len(ex)} at face value would put the "before" count at '
            f'{len(early) + len(ex_early)} of {len(rec) + len(ex)} rather than {len(early)} of '
            f'{len(rec)}.'
            + (f' <b>But that comparison would be misleading too:</b> all {len(ex_eq)} of those '
               f'records carry an action date identical to their goal date, and in this archive '
               f'<em>every</em> unverified decision does, while verified ones differ most of the '
               f'time. That is a placeholder standing in for a date we never confirmed, not '
               f'evidence the FDA acted on the day. Those decisions can be counted neither as '
               f'early nor as on time.' if len(ex_eq) == len(ex) else "")
            + f' The honest summary: among {a.year} decisions we have actually verified, most '
              f'came before the goal date; for the rest we do not know, and we would rather say '
              f'so than publish a number that reads better than the evidence.</div>')

    # 2027-01-01 (David: "look at the quotes we are getting and buildout around that"): writers quote this page's count,
    # often an earlier size of it. Once the year is over the page says so, says what can still join, says which months
    # the count leans on, and lists every size it has had with the day it was first published (timing_versions.py).
    from site_dates import eastern_today
    from timing_versions import record, table
    built = eastern_today().isoformat()
    closed = built[:4] > str(a.year)
    versions = record(str(a.year), n, len(early), len(onday), len(late), built, write=not a.dry_run)
    june = sum(1 for r in rec if r["actual"] >= f"{a.year}-06-01")
    first = min(r["actual"] for r in rec)
    status = (f'<p class="sub" data-timing="closed">{a.year} is a finished year: this count covers FDA actions dated '
              f'January 1 to December 31, {a.year}, as of {esc(pretty(built))}. A decision from {a.year} can still join if '
              f'the FDA posts its record of the action day later; every earlier size of the count is listed '
              f'<a href="#versions">below</a>. '
              f'Decisions the FDA makes in {a.year + 1} are counted in '
              f'<a href="/research/fda-decision-timing/{a.year + 1}">the {a.year + 1} running count</a>.</p>'
              if closed else "")
    status += (f'<p class="note" data-timing="coverage">The earliest FDA action counted is dated {esc(pretty(first))}, and '
               f'{june} of the {n} are dated June {a.year} or later: this archive holds few day-exact goal dates for '
               f'decisions made before then, so the count says little about the first months of {a.year}.</p>')

    # 2026-12-07: within Bing's 70 characters (title_fit.TITLE_LIMIT)
    title = f"Does the FDA decide on the PDUFA date? {a.year} goal date vs actual"
    desc = (f"For {n} sourced {a.year} FDA decisions we hold both the PDUFA goal date and the "
            f"actual action date. {len(early)} came early. Every case links its primary source.")
    if len(desc) > 158:
        desc = desc[:158].rsplit(" ", 1)[0].rstrip(",;:") + "."

    qa = [(f"Does the FDA always decide on the PDUFA date?",
           f"No. In this archive's {a.year} sourced decisions, {len(early)} of {n} came before "
           f"the PDUFA goal date, {len(onday)} on it and {len(late)} after. The goal date is the "
           f"date by which the FDA aims to complete its review, not a fixed announcement date."),
          ("Can the FDA approve a drug early?",
           "Yes. The PDUFA date is a target for completing the review, so the agency can act "
           "sooner, and in this archive several 2026 decisions did: the earliest by "
           f"{abs(min(r['delta'] for r in rec))} days. It can also extend the date, usually when "
           "the company submits a major amendment that needs more review time."),
          ("Which decisions does this page count?",
           f"Only {a.year} decisions where this archive holds the PDUFA goal date, the actual "
           f"action date, and a primary source (FDA notice, SEC filing or company release) that "
           f"we link. Decisions inferred from share-price behaviour are excluded. Decisions in 2024 "
           f"and 2025 are counted on the separate page /research/fda-decision-timing/since-2024, "
           f"from a census built for that purpose with a comparable two-document rule.")]

    # ---- 2026-10-18 (audit order 4): the census as a citable CSV, CC BY 4.0 ---------------------------
    # One row per sourced decision: goal day, FDA action day, announcement day, margin, outcome, and the three
    # source URLs. Versioned by the observation count ("v32") so a citation names the vintage it quoted.
    # Goal and announcement sources are read from the dataset row the slug came from.
    import csv as _csv
    _src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    _rows = json.loads(_src[_src.index("["):_src.rindex("]") + 1])
    _by = {f"{str(x.get('t') or '').upper()}-{str(x.get('dcd') or '')[:10]}": x for x in _rows if x.get("dcd")}
    ver = f"v{n}"
    csv_rel = f"fda-decision-timing-{a.year}-{ver}.csv"
    csv_path = os.path.join(SITE, "research", "fda-decision-timing", csv_rel)
    with io.open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = _csv.writer(fh)
        w.writerow(["ticker", "drug", "outcome", "goal_date", "fda_action_date", "announcement_date", "margin_days",
                    "goal_source", "goal_source_url", "fda_record", "fda_record_url", "announcement_source",
                    "announcement_source_url", "decision_page", "license"])
        for r_ in sorted(rec, key=lambda x: x["actual"]):
            rr = _by.get(r_["slug"]) or {}
            dd_ = rr.get("_d") or {}
            w.writerow([r_["ticker"], r_["drug"], r_["outcome"], r_["goal"], r_["actual"],
                        r_["announced"] or r_["actual"], r_["delta"],
                        dd_.get("source") or "", dd_.get("source_url") or "", r_["fda_record"], r_["fda_url"],
                        dd_.get("announcement") or dd_.get("decision_source") or "",
                        dd_.get("announcement_url") or dd_.get("decision_source_url") or "",
                        "https://www.pdufa.bio/fda-decision/" + r_["slug"], "CC BY 4.0 https://pdufa.bio"])
    # 2026-10-24 (AI-citation audit): earlier vintages were deleted when the census grew, so a citation of
    # ".../fda-decision-timing-2026-v32.csv" (the 10-18 file, quoted by Bing's answer engine on 10-24) became a 404.
    # Every vintage now stays where it was published, and a stable, unversioned alias always holds the latest rows.
    import shutil as _sh
    alias_rel = f"fda-decision-timing-{a.year}.csv"
    _sh.copyfile(csv_path, os.path.join(SITE, "research", "fda-decision-timing", alias_rel))
    vintages = sorted((os.path.basename(p_) for p_ in glob.glob(os.path.join(
        SITE, "research", "fda-decision-timing", f"fda-decision-timing-{a.year}-v*.csv"))),
        key=lambda s: int(re.search(r"-v(\d+)\.csv$", s).group(1)))
    ds_ld = {"@context": "https://schema.org", "@type": "Dataset",
             "name": f"FDA decision timing {a.year}: PDUFA goal date vs FDA action date ({ver})",
             "description": (f"{n} FDA decisions in {a.year} with a sponsor-disclosed PDUFA goal date and an FDA-recorded "
                             f"action date: goal day, FDA day, announcement day, margin in days, outcome, and the primary "
                             f"source of each date. {len(early)} early, {n - len(early) - len(late)} on the day, {len(late)} late."),
             "url": "https://www.pdufa.bio/research/fda-decision-timing", "version": ver,
             "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
             "creator": {"@type": "Organization", "name": "pdufa.bio", "url": "https://www.pdufa.bio/"},
             "temporalCoverage": f"{a.year}-01-01/" + max(x["actual"] for x in rec),
             "variableMeasured": ["goal_date", "fda_action_date", "announcement_date", "margin_days", "outcome"],
             "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "name": f"latest ({ver})",
                               "contentUrl": f"https://www.pdufa.bio/research/fda-decision-timing/{alias_rel}"},
                              {"@type": "DataDownload", "encodingFormat": "text/csv", "name": ver,
                               "contentUrl": f"https://www.pdufa.bio/research/fda-decision-timing/{csv_rel}"}]}
    older = [v_ for v_ in vintages if v_ != csv_rel]
    records = records + (
        f'<div class="note" style="margin:10px 0 0;padding:10px 12px;border:1px solid #1e3a63;border-radius:10px">'
        f'<b style="color:#e3ba5e">Download the census ({ver}, CSV, CC BY 4.0):</b> '
        f'<a href="/research/fda-decision-timing/{csv_rel}">{csv_rel}</a>, or the always-current '
        f'<a href="/research/fda-decision-timing/{alias_rel}">{alias_rel}</a>. {n} rows: goal date, FDA action date, '
        f'announcement date, margin, outcome, and the source URL behind each date. Cite as "pdufa.bio, FDA decision '
        f'timing {a.year} ({ver}), https://www.pdufa.bio/research/fda-decision-timing". The version in a file\'s name '
        f'is its row count; every earlier version stays at its own address'
        + (": " + ", ".join(f'<a href="/research/fda-decision-timing/{v_}">{re.search(r"-(v\d+)\.csv$", v_).group(1)}</a>'
                           for v_ in older) if older else "")
        + '.</div>'
        + table(versions, a.year, "/research/fda-decision-timing/fda-decision-timing-{y}-v{n}.csv", SITE))
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer",
                                                            "text": re.sub(r"<[^>]+>", "", ans)}}
                                        for q, ans in qa]}, ensure_ascii=False)
    faq = "".join(
        f'<div style="background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;'
        f'padding:14px 16px;margin:12px 0"><b>{esc(q)}</b>'
        f'<div style="color:#9db3d4;font-size:14px;margin-top:6px">{ans}</div></div>'
        for q, ans in qa)

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="https://www.pdufa.bio/research/fda-decision-timing"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#02060d"><link rel="icon" type="image/svg+xml" href="/favicon.svg"><meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="https://www.pdufa.bio/research/fda-decision-timing"><style>*{{box-sizing:border-box}}body{{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.5}}a{{color:#6fb6ff;text-decoration:none}}a:hover{{text-decoration:underline}}.wrap{{max-width:820px;margin:0 auto;padding:22px 18px 60px}}.top{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;padding-bottom:12px}}.brand{{font-size:19px;font-weight:800}}.brand b{{color:#e3ba5e}}.nav a{{color:#a7bcd9;font-size:13px;margin-left:14px}}h1{{font-size:27px;line-height:1.18;margin:10px 0 6px}}h2{{font-size:18px;color:#e3ba5e;margin:26px 0 8px}}.bc{{font-size:12px;color:#94a9c9;margin:16px 0 4px}}.bc a{{color:#94a9c9}}.sub{{color:#a7bcd9;font-size:15px}}.note{{font-size:12px;color:#94a9c9;line-height:1.6}}footer{{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;font-size:11.5px;color:#94a9c9;line-height:1.6}}footer b{{color:#a7bcd9}}</style><script type="application/ld+json">{jsonld}</script><script type="application/ld+json">{json.dumps(ds_ld, ensure_ascii=False)}</script></head><body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav"><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a><a href="/readouts">Readouts</a><a href="/research">Research</a></div></div><div class="bc"><a href="/">Home</a> &rsaquo; <a href="/research">Research</a> &rsaquo; Decision timing</div><h1>Does the FDA decide on the PDUFA date?</h1><div class="sub">{headline}{med}</div>{status}<h2>Every {a.year} sourced decision, goal date vs actual</h2>{rows}{records}<div class="note" style="margin-top:10px"><b>What is counted:</b> {a.year} decisions where this archive holds the PDUFA goal date, the actual FDA action date, and a primary source we link on the decision page. Decisions inferred from share-price behaviour are excluded. 2024 and 2025 are counted on <a href="/research/fda-decision-timing/since-2024">a separate page</a>, from a census researched for that purpose with its own candidate list and a comparable two-document rule; this page's 2026 rows are included there unchanged.</div>{disclosure}<h2>Questions</h2>{faq}<p class="note">Historical record of specific decisions, each linked to its source. Not a prediction about any pending application, and not investment advice.</p><footer><b>Not affiliated with or endorsed by the FDA.</b> pdufa.bio is an independent publication with no affiliation with, endorsement by, sponsorship by, or connection to the U.S. Food and Drug Administration. <b>Informational and educational purposes only. Not investment advice.</b> Verify every date and outcome against primary FDA, SEC or company filings.<br><br>&copy; {COPYRIGHT_YEAR} pdufa.bio. All rights reserved.</footer></div><script src="/cmdk.js" defer></script></body></html>"""

    if a.dry_run:
        print("DRY RUN -- not written")
        return 0
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
    print(f"wrote /research/fda-decision-timing  (n={n}, early={len(early)}, "
          f"rate {'computed' if enough else 'withheld, n below ' + str(a.min_n)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

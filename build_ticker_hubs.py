# -*- coding: utf-8 -*-
"""Generate /ticker/{TICKER}/ hub pages — the missing spine of the internal-link graph (P1-3).

WHY THIS EXISTS
The audit calls this "the biggest SEO item left." pdufa.bio will not out-authority
BiopharmaWatch/BPIQ/MarketBeat on the head term ("PDUFA calendar 2026") this year; the winnable
path is the tail. Every event page already links to /calendar, /conferences, /condition/* — the
one link they CANNOT make is to a company hub, because it didn't exist. ~210 pages from data we
already own (every forward PDUFA + every past FDA decision per company), near-zero competition
("MNKD catalysts", "SRPT FDA history").

WHAT A HUB IS
One page per ticker aggregating that company's FDA catalysts:
  * Upcoming — links to the existing /pdufa/{slug} detail pages (which carry the run-up chart etc.)
  * Decision history — links to the existing /fda-decision/{TICKER}-{date} pages, with outcome.
It INVENTS no data and RE-STATES no numbers: it is a link hub over pages that already exist, so
it cannot drift from them. Every outbound link is verified to resolve to a real file at build.

THE RULES (from the backlog — non-negotiable)
  * No scores, probabilities, win rates, sizing, entry/exit. Facts only.
  * Self-canonical, index,follow. Same chrome/footer/disclaimer as the rest of the site.
  * Verify every internal link resolves to an existing page. A hub that links to a 404 is worse
    than no hub — it manufactures exactly the "Not found" errors we just cleaned out of GSC.

Usage:  python build_ticker_hubs.py            # build all, update sitemap
        python build_ticker_hubs.py --dry-run  # report coverage, write nothing
"""
import os, re, json, html, argparse, datetime as dt, collections
from held_rows import held as _held, held_label as _held_label  # 2026-12-24: shared HELD rows

HERE = os.path.dirname(os.path.abspath(__file__))
import sys as _sys
_sys.path.insert(0, HERE)
from readout_links import drug_page as _drug_page, drug_title as _drug_title  # noqa: E402
from readout_tip import is_tip, LABEL as TIP_LABEL  # noqa: E402
from readout_interim import interim as _interim  # noqa: E402
from whole_decision_names import page_names as _page_names, whole as _whole  # noqa: E402
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)
SITE = os.path.join(HERE, 'pdufa_site_src')
TODAY = dt.date.today().isoformat()
try:
    from site_dates import eastern_today as _et
    _ET_TODAY = _et().isoformat()
except Exception:
    _ET_TODAY = (dt.datetime.utcnow() - dt.timedelta(hours=5)).date().isoformat()
# 2026-11-27 (Savara): a PDUFA goal date that has passed with no decision is not an "upcoming FDA catalyst".
# /ticker/SVRA listed MOLBREEVI under Upcoming with "1 upcoming" five days after its Nov 22 goal date, though Savara
# said on Nov 20 that the FDA would not act by that date. The home box (build_home_past_due.py) owns the one rule for
# "past due"; the hub uses the same list so the two can never disagree.
try:
    from build_home_past_due import past_due as _past_due
except Exception:  # noqa: BLE001
    _past_due = None



_TGT = re.compile(r'<span>(?:FDA PDUFA target date|FDA decision expected by)</span><b>(\d{4}-\d{2}-\d{2})')


def _page_target(slug):
    """The goal date a /pdufa/{slug} page itself states, or '' (a decided page states none)."""
    try:
        with open(os.path.join(SITE, 'pdufa', slug, 'index.html'), encoding='utf-8', errors='replace') as f:
            m = _TGT.search(f.read())
        return m.group(1) if m else ''
    except OSError:
        return ''


def _page_decided(slug):
    """True when /pdufa/{slug} is a decided page (its title carries ' FDA decision: ')."""
    try:
        with open(os.path.join(SITE, 'pdufa', slug, 'index.html'), encoding='utf-8', errors='replace') as f:
            m = re.search(r'<title>([^<]*)', f.read())
        from decided_title import is_decided_title   # both decided title forms (answer_first_decided_titles.py)
        return bool(m) and is_decided_title(m.group(1))
    except OSError:
        return False


def pick_event_slug(tk, drug, date, slugs):
    """The /pdufa/ page for one slate row (OMW round 2, 2026-11-27).

    Matching by drug token alone took the FIRST page that shared a word, so on the Cogent hub both
    pending bezuclastinib rows (SUMMIT, Dec 30 2026; AdvSM, Jun 29 2027) linked the decided GIST page
    (approved Nov 24 as Ekitna). Among the pages that share a drug token, take the one that states
    this row's goal date; else the first that still states a goal date; else the old first match."""
    dtoks = {w.lower() for w in re.findall(r'[A-Za-z]{4,}', drug or '')}
    day = str(date or '')[:10]
    # 2026-12-11: a page whose slug shares no 4+ letter word with the drug (MRK-sac-tmt for "Sacituzumab
    # tirumotecan (sac-TMT) - endometrial cancer") was never a candidate, so the Jun 15, 2027 row took the new
    # MRK-keytruda-dmmr-endometrial page on the word "endometrial". The one page of this ticker that states the
    # row's own goal date is the row's page, whatever its slug.
    if day:
        same_day = [s for s in slugs.get(tk, []) if _page_target(s) == day]
        if len(same_day) == 1:
            return same_day[0]
    cands = [s for s in slugs.get(tk, []) if dtoks & set(s.lower().replace('-', ' ').split())]
    if not cands:
        return ''
    tg = {s: _page_target(s) for s in cands}
    # 2026-12-11 (rebuild 48723478638 blocked): the hubs build before build_pdufa_event_pages.py, so a new
    # application's own page (MRK-keytruda-dmmr-endometrial, goal 2027-07-18) did not exist yet and the old
    # last resort, cands[0], linked the decided MRK-keytruda page. Never fall back to a decided page: with no
    # candidate stating a goal date, take an undecided one, else '' (the row links /calendar until the next
    # build, when the new page exists and states the date).
    # 2026-12-23 (rebuild 51246825528 blocked): the new MRK intismeran row (goal 2027-06-28) shares "keytruda" with
    # MRK-keytruda-dmmr-endometrial (goal 2027-07-18), and the old second resort, "any candidate that states a goal
    # date", linked that other application's page. A page that states a DIFFERENT goal date is never this row's page;
    # the row links /calendar until its own page exists and states the date.
    return next((s for s in cands if day and tg[s] == day), None) \
        or next((s for s in cands if not tg[s] and not _page_decided(s)), None) or ''

def _past_due_by_ticker():
    out = {}
    if _past_due is None:
        return out
    try:
        for x in _past_due():
            out.setdefault(x['t'], {})[x['goal']] = x
    except Exception as ex:  # noqa: BLE001
        print(f'  past-due list unavailable: {ex}')
    return out


_PASTDUE = None


def _pastdue():
    global _PASTDUE
    if _PASTDUE is None:
        _PASTDUE = _past_due_by_ticker()
    return _PASTDUE


_REG_STOP = {'TERMINATED': 'Trial terminated per ClinicalTrials.gov', 'WITHDRAWN': 'Trial withdrawn per ClinicalTrials.gov',
             'SUSPENDED': 'Trial suspended per ClinicalTrials.gov'}
_PAST_LABEL = {'no_topline': 'Window passed, no topline announced', 'company_stopped': 'Stopped by company',
               'sponsor_release': 'Results released', 'results_posted_registry': 'Results posted to registry'}


def _window_end(d, precision):
    """Last day of the window a readout row names. Month rows are keyed mid-month; quarter, half
    and year rows are already keyed on the window's last day."""
    d = str(d or '')
    if precision == 'month' and len(d) >= 7:
        y, m = int(d[:4]), int(d[5:7])
        nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
        return (nxt - dt.timedelta(days=1)).isoformat()
    return d

# ---- site chrome, lifted verbatim from an existing /pdufa page so hubs are visually identical --
HEAD_CSS = ("""<style>*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased;line-height:1.5}a{color:#6fb6ff;text-decoration:none}a:hover{text-decoration:underline}.wrap{max-width:820px;margin:0 auto;padding:22px 18px 60px}.top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;padding-bottom:12px;flex-wrap:wrap;row-gap:6px}.brand{font-size:19px;font-weight:800}.brand b{color:#e3ba5e}.nav{display:flex;flex-wrap:wrap;gap:4px 12px;justify-content:flex-end}.nav a{color:#a7bcd9;font-size:13px;margin-left:14px}.nav a:first-child{margin-left:0}.bc{font-size:12px;color:#94a9c9;margin:16px 0 4px}.bc a{color:#94a9c9}h1{font-size:27px;line-height:1.18;letter-spacing:-.4px;margin:6px 0 4px}h1 .g{color:#e3ba5e}h2{font-size:18px;margin:26px 0 8px;color:#e3ba5e}.sub{color:#a7bcd9;font-size:15px;margin:6px 0 16px}.card{background:#0c1d38;border:1px solid #1a3358;border-radius:12px;padding:14px 16px;margin:14px 0}.kv{display:flex;justify-content:space-between;gap:12px;font-size:14px;padding:7px 0;border-bottom:1px solid #112b48}.kv:last-child{border:0}.kv span{color:#a7bcd9}.kv b{color:#f2f6fc;text-align:right}.badge{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;margin-left:8px;vertical-align:middle}.app{background:#0e3320;color:#7ee2a0;border:1px solid #1f6e42}.crl{background:#3a1010;color:#ff8a8a;border:1px solid #6e2020}.past{background:#16233a;color:#a7bcd9;border:1px solid #2a496f}.chip{display:inline-block;font-size:12px;color:#a7bcd9;border:1px solid #2a496f;border-radius:20px;padding:4px 11px;margin:3px 6px 3px 0}.cta{display:block;background:linear-gradient(135deg,#13315c,#0c1d38);border:1px solid #e3ba5e;border-radius:12px;padding:15px 16px;margin:20px 0;color:#f2f6fc}.cta b{color:#e3ba5e}.note{font-size:12px;color:#94a9c9}.row{display:block;background:#0c1d38;border:1px solid #1a3358;border-radius:10px;padding:11px 13px;color:#f2f6fc;margin:8px 0}.row:hover{border-color:#2a496f;text-decoration:none}.row .t{font-weight:800}.row .d{font-size:12.5px;color:#a7bcd9}footer{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;font-size:11.5px;color:#94a9c9;line-height:1.6}footer b{color:#a7bcd9}</style>"""
    """<link rel="preload" href="/fonts/SpaceGrotesk-700.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/IBMPlexMono-600.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="/fonts/fonts.css"><style id="typesys">h1,h2,h3,.brand{font-family:'Space Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif !important;letter-spacing:-.5px}body{font-variant-numeric:tabular-nums;font-feature-settings:"tnum" 1}.tk,.dt,.dd,.row .t,.count{font-family:'IBM Plex Mono',ui-monospace,SFMono-Regular,Menlo,monospace;font-variant-numeric:tabular-nums;letter-spacing:-.2px}</style><link rel="icon" type="image/svg+xml" href="/favicon.svg">""")

NAV = ('<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>'
       '<div class="nav"><a href="/calendar">Calendar</a><a href="/conferences">Conferences</a>'
       '<a href="/adcomm">AdComm</a><a href="/decisions">Decisions</a><a href="/readouts">Readouts</a>'
       '<a href="/research">Research</a><a href="/account">Account</a></div></div>')

FOOTER = ('<footer><b>Not affiliated with or endorsed by the FDA.</b> pdufa.bio is an independent '
          'service; "FDA", "PDUFA", and all company, drug, and ticker names are used descriptively '
          'and remain the property of their owners. <b>Informational and educational only, not '
          'investment advice.</b> Data and historical statistics only; no trade recommendations and '
          'no individual-drug approval probabilities. Verify every date and outcome against primary '
          'FDA / SEC / company filings. &copy; ' + COPYRIGHT_YEAR + ' pdufa.bio</footer>')

MON = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return html.escape(str(s or ''), quote=True)


def pretty(iso):
    try:
        d = dt.date.fromisoformat(iso[:10]); return f'{MON[d.month]} {d.day}, {d.year}'
    except Exception:
        return iso or ''


_ACT = None
FDAREC_DAY = re.compile(r'<!--FDAREC:BEGIN-->.*?<b>FDA record of the action:</b> the FDA [a-z ]+? on <b>([A-Z][a-z]+ \d{1,2}, \d{4})</b>, per <a href="https://www\.(?:accessdata\.)?fda\.gov/', re.S)


def fda_action_day(tk, page_date):
    """(day, known) for /fda-decision/{tk}-{page_date}: the dataset's fda_action_date, else the page's own key facts
    ("FDA decision date"). With neither (the page says "not found in a public FDA record"), the page date and False."""
    global _ACT
    if _ACT is None:
        try:
            from calendar_decided_rows_once import action_dates
            _ACT = action_dates()
        except Exception:  # noqa: BLE001
            _ACT = {}
    fad = _ACT.get(f"/fda-decision/{tk}-{page_date}")
    if fad:
        return fad, True
    pth = os.path.join(SITE, 'fda-decision', f'{tk}-{page_date}', 'index.html')
    if os.path.exists(pth):
        doc = open(pth, encoding='utf-8', errors='replace').read()
        m = re.search(r'<div class="kv"><span>FDA decision date</span><b>(\d{4}-\d{2}-\d{2})</b>', doc)
        if m:
            return m.group(1), True
        m = FDAREC_DAY.search(doc)       # the page's "FDA record of the action" block, linking the FDA's letter
        if m:
            return dt.datetime.strptime(m.group(1), '%B %d, %Y').date().isoformat(), True
    return page_date, False


from announced_day import announced_iso  # noqa: E402

SMALL = '<small style="font-weight:400;color:#a7bcd9">'


def history_when(tk, page_date):
    """The history row's date: the FDA's day, naming the announcement where it differs; or, with no public FDA
    record of the day, the announcement, said to be one."""
    act, known = fda_action_day(tk, page_date)
    # 2026-12-24 (OMW): the announcement is the day the page's own "Announced" fact gives, not its slug. A page keyed to
    # the first trading day after a weekend or after-close release (ALVO-2025-11-03, Alvotech's release of Sunday Nov 2)
    # read "(announced Nov 3, 2025)".
    pth = os.path.join(SITE, 'fda-decision', f'{tk}-{page_date}', 'index.html')
    ann = announced_iso(open(pth, encoding='utf-8', errors='replace').read() if os.path.exists(pth) else '', page_date)
    if not known:
        return f'{pretty(ann)} {SMALL}(announced; no public FDA record of the day)</small>'
    return pretty(act) if act == ann else f'{pretty(act)} {SMALL}(announced {pretty(ann)})</small>'


WIN = collections.defaultdict(list)   # ticker -> period-only PDUFA goals (filled by load_data)
ADCOM = collections.defaultdict(list)   # ticker -> FDA advisory committee meetings ahead (filled by load_data)


def load_data():
    src = open(os.path.join(SITE, 'api', 'data.js'), encoding='utf-8').read()
    i = src.find('const SLATE=')
    slate, _ = json.JSONDecoder().raw_decode(src[i + len('const SLATE='):])
    fwd = collections.defaultdict(list)
    name = {}
    # Audit 09-08c item 8 root cause: /ticker/PFE was titled "Roivant/Priovant (PFE)" -- the
    # partner half of the LISRAYA row carries the partner's company name under Pfizer's
    # ticker, and "longest name wins" let that one row out-vote ten Pfizer decision pages.
    # The query "pfizer pfe pdufa dates" sat at position 3.23 with 0 clicks under that
    # title. Now every source votes (slate rows, dataset readout rows, decision pages) and
    # the majority company names the hub; ties go to the longer, more formal name.
    votes = collections.defaultdict(collections.Counter)
    for c in slate['catalysts']:
        tk = c.get('ticker')
        if not tk:
            continue
        fwd[tk].append(dict(date=c.get('date'), drug=c.get('drug'), indication=c.get('indication')))
        nm = c.get('name')
        if nm and nm not in ('', tk):
            votes[tk][str(nm).strip()] += 1

    arch = open(os.path.join(SITE, 'decisions', 'index.html'), encoding='utf-8').read()
    past = collections.defaultdict(list)
    for tk, d, body in re.findall(
            r'<a class="row" href="/fda-decision/([A-Z]+)-(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</a>', arch, re.S):
        txt = re.sub('<[^>]+>', ' ', body)
        outc = 'Approved' if 'Approved' in txt else ('CRL' if 'CRL' in txt else '?')
        lab = txt.split('—', 1)[1].strip() if '—' in txt else ''
        lab = re.sub(r'\s+', ' ', lab)[:70]
        if lab.lower() in ('price-only', 'price only', ''):
            lab = ''   # placeholder archive row -> no fake drug label; the page says 'FDA decision'
        if not lab:
            # 2026-11-27 phone pass: the archive row now reads "<span>Approved</span>: NAME", not "— NAME", so every
            # hub decision row (397 of 397) said only "FDA decision". The name comes from that row, made whole
            # from the decision page's own names when an old build cut it, else from the page's <title> name.
            m = re.search(r'</span>:\s*([^<]+)', body)
            names = _page_names(f'{tk}-{d}')
            lab = _whole(html.unescape(m.group(1)).strip(), names) if m and m.group(1).strip() else (names[1] or '')
            if lab.lower() in ('price-only', 'price only'):
                lab = ''
        past[tk].append(dict(date=d, outcome=outc, label=lab))

    # company name also from decision pages: every decision page is one vote (this is what
    # covers past-only tickers with no slate row, and what outvotes a stray partner row)
    for d in os.listdir(os.path.join(SITE, 'fda-decision')):
        m = re.match(r'([A-Z]{2,6})-\d{4}-\d{2}-\d{2}$', d)
        if not m:
            continue
        p = os.path.join(SITE, 'fda-decision', d, 'index.html')
        if not os.path.exists(p):
            continue
        cm = re.search(r'<span>Company</span><b>([^<]+)</b>', open(p, encoding='utf-8', errors='replace').read())
        if cm:
            nm = html.unescape(cm.group(1)).strip()
            if nm and nm != m.group(1):
                votes[m.group(1)][nm] += 1

    # Clinical readouts from the dataset (the slate is PDUFA-only).
    readouts = collections.defaultdict(list)
    dsp = os.path.join(SITE, 'api', 'v1', 'dataset.mjs')
    if os.path.exists(dsp):
        dsrc = open(dsp, encoding='utf-8', errors='replace').read().replace('\x00', '')
        drows, _ = json.JSONDecoder().raw_decode(dsrc[dsrc.find('['):])
        for r in drows:
            if r.get('type') != 'Readout':
                continue
            tkr = str(r.get('t') or '').upper()
            if not tkr:
                continue
            readouts[tkr].append(dict(date=str(r.get('d') or ''), drug=r.get('name'),
                                      outcome=(r.get('_d') or {}).get('readout_outcome') or r.get('oc'), url=r.get('url'),
                                      precision=r.get('dp') or 'day',
                                      label=(r.get('_d') or {}).get('guided_label'),
                                      status=r.get('st'),
                                      resolution=((r.get('_d') or {}).get('resolution') or {}).get('state'),
                                      res_date=str(((r.get('_d') or {}).get('resolution') or {}).get('date') or ''),
                                      res_url=((r.get('_d') or {}).get('resolution') or {}).get('url'),
                                      res_kind=((r.get('_d') or {}).get('resolution') or {}).get('kind'),
                                      res_tip=is_tip((r.get('_d') or {}).get('resolution')),
                                      interim=_interim(r.get('_d') or {}, r),
                                      reg_status=str(((r.get('_d') or {}).get('registry') or {}).get('overall_status') or ''),
                                      drug_page=_drug_page(r),
                                      held=_held_label(r), held_url=(_held(r) or {}).get('url')))
            nm = r.get('company')
            if nm and str(nm).strip() not in ('', tkr):
                votes[tkr][str(nm).strip()] += 1
    # 2026-12-22: PDUFA goals the sponsor stated only as a quarter or the year (Zealand's dasiglucagon, "end of the
    # second quarter of 2027"; AstraZeneca's two Q2 2027 goals). The slate is day-dated only, so they reached no hub:
    # /ticker/ZLDPF did not exist and /ticker/AZN did not list them. Listed under the upcoming catalysts with the
    # period as the label, never a day.
    # 2027-01-02 (outside audit, Day 28): the FDA's Feb 8, 2027 advisory committee meeting on Biohaven's troriluzole
    # was on /adcomm and the event page but not on /ticker/BHVN. A meeting ahead (Eastern) on an open row, with the
    # FDA's own notice as its source, is listed with the upcoming catalysts.
    ADCOM.clear()
    if os.path.exists(dsp):
        for r in drows:
            dd = r.get('_d') or {}
            ad, src = str(dd.get('adcom_date') or ''), str(dd.get('adcom_source_url') or '')
            if not ad or ad < _ET_TODAY or not src.startswith('https://'):
                continue
            if str(r.get('st') or '').lower() in ('decided', 'withdrawn'):
                continue
            tkr = str(r.get('t') or '').upper()
            if tkr:
                ADCOM[tkr].append(dict(date=ad, drug=r.get('name') or '', url=str(r.get('url') or ''),
                                       committee=str(dd.get('adcom_committee') or 'FDA advisory committee')))
    WIN.clear()
    if os.path.exists(dsp):
        from site_windows import window_label, NOT_ANNOUNCED_LABEL
        for r in drows:
            if r.get('type') != 'PDUFA' or str(r.get('dp') or 'day') == 'day':
                continue
            if str(r.get('st') or '').lower() in ('decided', 'withdrawn'):
                continue
            tkr, url, lab = str(r.get('t') or '').upper(), str(r.get('url') or ''), window_label(r)
            if not tkr or lab == NOT_ANNOUNCED_LABEL or not url.startswith('/pdufa/') or \
                    not os.path.exists(os.path.join(SITE, url.strip('/'), 'index.html')) or str(r.get('d') or '') < _ET_TODAY:
                continue
            WIN[tkr].append(dict(label=lab, sort=str(r.get('d') or ''), url=url,
                                 drug=re.sub(r'\s+-\s+.*$', '', str(r.get('name') or '')),
                                 indication=(r.get('_d') or {}).get('filed_indication') or (r.get('_d') or {}).get('indication') or ''))
            nm = r.get('company')
            if nm and str(nm).strip() not in ('', tkr):
                votes[tkr][str(nm).strip()] += 1
    # Resolve: most votes wins; ties to the longer (more formal) name. A partner's name
    # under this ticker is a single vote against the company's own decision record.
    for tk, ctr in votes.items():
        top = max(ctr.items(), key=lambda kv: (kv[1], len(kv[0])))
        name[tk] = top[0]

    # An event the FDA has already acted on is not an "upcoming FDA catalyst". The slate in
    # data.js is the raw forward list and is NOT pruned when a decision lands -- the homepage
    # board resolves that separately, so a builder reading the slate straight will keep
    # advertising approved drugs as pending. On 2026-08-26 nine hubs did exactly that, BMY's
    # iberdomide and TAK's oveporexton among them, weeks after those approvals were published
    # on this same site. Resolve against dataset.mjs, which carries the decided status, and
    # let the decision-history section below pick the event up from the archive instead.
    if os.path.exists(dsp):
        done = set()
        for r in drows:
            if r.get('type') == 'PDUFA' and str(r.get('st') or '').lower() in ('decided', 'withdrawn'):
                for dt in (r.get('d'), r.get('dcd')):
                    if dt:
                        done.add((str(r.get('t') or '').upper(), str(dt)))
        moved = 0
        for tkr in list(fwd):
            keep = [e for e in fwd[tkr] if (tkr, str(e.get('date'))) not in done]
            moved += len(fwd[tkr]) - len(keep)
            fwd[tkr] = keep
        if moved:
            print(f'  dropped {moved} already-decided event(s) from the upcoming lists')

    # Conference presentations by ticker (08-29 ranking map, lever "rescue the conference
    # pages"): the 4 /conference/* pages earning impressions sat at position ~7.9 with 0%
    # CTR and NOTHING on the site linked them from the companies actually presenting. The
    # dataset's conference rows carry presenter tickers, so each hub can link its own
    # company's presentations -- a real fact, not link filler.
    confs = collections.defaultdict(list)
    if os.path.exists(dsp):
        for r in drows:
            if r.get('type') != 'Conference':
                continue
            cslug = str(r.get('t') or '').upper()
            if not cslug or not os.path.exists(os.path.join(SITE, 'conference', cslug,
                                                            'index.html')):
                continue
            for pres in ((r.get('_d') or {}).get('presenters') or []):
                ptk = str(pres.get('ticker') or '').upper()
                if ptk:
                    confs[ptk].append(dict(conf=cslug, name=str(r.get('name') or cslug),
                                           date=str(r.get('d') or ''),
                                           drug=str(pres.get('drug') or ''),
                                           ptype=str(pres.get('pres_type') or '')))

    # /pdufa/{slug} detail pages that exist, grouped by ticker. 2026-11-25: a folder counts only when it holds a
    # page; six leftover folders (SMMT, INCY, INO, IRD, MLYS, PHVS) hold just an og.png and 301 to the real page
    # in vercel.json, and counting them printed "DEAD /pdufa/SMMT" every run for a link no page carries.
    slugs = collections.defaultdict(list)
    for d in sorted(os.listdir(os.path.join(SITE, 'pdufa'))):
        if os.path.isfile(os.path.join(SITE, 'pdufa', d, 'index.html')):
            mm = re.match(r'([A-Z]{2,6})(?:-.*)?$', d)
            if mm:
                slugs[mm.group(1)].append(d)
    return fwd, past, name, slugs, readouts, confs


def _listing():
    """2026-11-28: listings that changed while the hub keeps its original address (ticker_listing.json). Karyopharm's
    Nov 17, 2026 release names it "OTC Pink: KPTIQ"; /ticker/KPTI kept showing only KPTI."""
    try:
        d = json.load(open(os.path.join(HERE, 'ticker_listing.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if not k.startswith('_') and isinstance(v, dict) and v.get('current')}


def _status():
    """{ticker: {"items": [...]}}: sourced program status lines (ticker_status.json, 2026-12-24). /ticker/CABA said only
    "no upcoming catalyst on file" after Cabaletta withdrew its rese-cel guidance and the FDA placed a clinical hold;
    the hub now states both, each linking the company's filing."""
    try:
        d = json.load(open(os.path.join(HERE, 'ticker_status.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if not k.startswith('_') and isinstance(v, dict) and v.get('items')}


_ANN = None


def _announced_crls():
    """{ticker: [company-announced CRL records]} that are NOT already one of the tracked decisions (2026-12-22).

    crl_company_announced.json (red-teamed against each company's own release or filing) feeds /crl and its day pages
    but no hub, so /ticker/RDY never named Dr. Reddy's DRL_AB letter (Dec 18, disclosed Dec 19). A record that
    build_crl_months.match_all() pairs with a tracked decision is left out here, because the decision history above
    already lists that letter; only records with a ticker are shown. Newest first."""
    global _ANN
    if _ANN is None:
        _ANN = collections.defaultdict(list)
        try:
            import build_crl_months as C
            ann = C.announced()
            ours, _ = C.tracked()
            thref = C.match_all(ann, [o for v in ours.values() for o in v])
            for r in ann:
                if r.get("ticker") and not thref.get(r["id"]):
                    _ANN[r["ticker"].upper()].append(r)
        except (OSError, ValueError, KeyError, ImportError, SystemExit) as e:
            print(f"  announced CRLs: skipped ({e})")
    return _ANN


def render(tk, fwd, past, name, slugs, readouts, confs):
    company = name.get(tk, '')
    lst = _listing().get(tk)
    disp = f'{tk} — {esc(company)}' if company else tk
    pdue = _pastdue().get(tk, {})
    overdue = [c for c in fwd.get(tk, []) if str(c.get('date') or '') in pdue]
    n_up, n_past = len(fwd.get(tk, [])) - len(overdue) + len(WIN.get(tk, [])), len(past.get(tk, []))
    title = f'{tk} FDA Calendar: PDUFA Dates & Decision History | pdufa.bio'
    desc = (f'{tk}{" (" + esc(company) + ")" if company else ""} FDA catalyst hub: '
            f'{n_up} upcoming PDUFA/decision page(s) and {n_past} past FDA decision(s) with dates '
            f'and outcomes. Facts only — verify against primary filings.')
    if lst:   # the current symbol goes first, where search snippets show it
        desc = (f'{tk}, now {esc(lst["current"])} ({esc(lst["venue"])}){", " + esc(company) if company else ""}: '
                f'{n_up} upcoming PDUFA/decision page(s), {n_past} past FDA decision(s). Facts only.')
    if len(desc) > 158:      # long company names blow the 160 cap (the /ticker/IRD CI red)
        desc = desc[:158].rsplit(' ', 1)[0].rstrip(',;:') + '.'
    url = f'https://www.pdufa.bio/ticker/{tk}'

    out = [f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           f'<title>{esc(title)}</title><meta name="description" content="{desc}">'
           f'<link rel="canonical" href="{url}"><meta name="robots" content="index,follow,max-image-preview:large">'
           f'<meta name="theme-color" content="#02060d">'
           f'<meta property="og:type" content="website"><meta property="og:site_name" content="pdufa.bio">'
           f'<meta property="og:url" content="{url}"><meta property="og:title" content="{esc(title)}">'
           f'<meta property="og:description" content="{desc}">{HEAD_CSS}']

    # JSON-LD: breadcrumb + an ItemList of this company's decision pages (no scores)
    items = []
    for j, p in enumerate(sorted(past.get(tk, []), key=lambda x: x['date'], reverse=True), 1):
        if os.path.exists(os.path.join(SITE, 'fda-decision', f"{tk}-{p['date']}", 'index.html')):
            # 2026-12-24 (SEO thread, site audit): each entry carries a name, so structured-data readers (Search
            # Console's report, OpenSEO) list the decision instead of "Unnamed item" on 142 ticker pages
            _w = ("FDA approval" if p.get('outcome') == 'Approved' else
                  "Complete Response Letter" if p.get('outcome') == 'CRL' else "FDA decision")
            _l = str(p.get('label') or '').strip()
            items.append({"@type": "ListItem", "position": len(items) + 1,
                          "name": f"{_l}: {_w}" if _l else _w,
                          "url": f"https://www.pdufa.bio/fda-decision/{tk}-{p['date']}"})
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
            {"@type": "ListItem", "position": 2, "name": "Tickers", "item": "https://www.pdufa.bio/calendar"},
            {"@type": "ListItem", "position": 3, "name": tk, "item": url}]},
        {"@type": "ItemList", "name": f"{tk} FDA catalysts and decisions",
         "numberOfItems": len(items), "itemListElement": items}]}
    out.append(f'<script type="application/ld+json">{json.dumps(ld)}</script></head><body><div class="wrap">')
    out.append(NAV)
    out.append(f'<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/calendar">PDUFA Calendar</a> &rsaquo; {tk}</div>')
    out.append(f'<h1>{tk} <span class="g">FDA calendar</span> &amp; decision history</h1>')
    sub = []
    if company:
        sub.append(esc(company))
    if overdue:
        sub.append(f'{len(overdue)} past {"its" if len(overdue) == 1 else "their"} goal date')
    # 2026-11-28 (live check): /ticker/SLGL said "no upcoming catalyst on file" above its own Nov 30 Phase 3 topline
    # row. The count is of FDA decision pages; a hub with readouts still ahead says so.
    n_rd = sum(1 for r in readouts.get(tk, []) if r.get('status') != 'Reported' and not r.get('outcome')
               and not r.get('resolution') and not r.get('held') and _window_end(r['date'], r.get('precision')) >= _ET_TODAY)
    if n_up:
        sub.append(f'{n_up} upcoming')
    elif n_rd:
        sub.append(f'no upcoming FDA decision on file, {n_rd} upcoming readout{"s" if n_rd != 1 else ""}')
    else:
        sub.append('no upcoming catalyst on file')
    sub.append(f'{n_past} past FDA decision{"s" if n_past != 1 else ""}')
    out.append(f'<div class="sub">{" · ".join(sub)}</div>')
    if lst:
        su = str(lst.get('source_url') or '')
        src = f'<a href="{esc(su)}" rel="nofollow noopener">company release</a>' if su.startswith('https://') else 'company release'
        # "since" is the first company statement of the new listing, not the day the listing moved
        line = (f'Now listed as <b>{esc(lst["current"])}</b> ({esc(lst["venue"])}), per the {pretty(lst["since"])} '
                f'{src}; formerly {esc(lst.get("former") or tk)}. This page keeps the {tk} address.')
        cu = str(lst.get('context_url') or '')
        if lst.get('context'):
            ctx = esc(lst['context']).rstrip('.')
            # 2026-12-30: a context read on an SEC filing (Werewolf/Ambros 8-K) is labelled a filing, not a release
            _cl = 'SEC filing' if cu.startswith('https://www.sec.gov/') else 'release'
            line += ' ' + ctx + (f' (<a href="{esc(cu)}" rel="nofollow noopener">{_cl}</a>)'
                                 if cu.startswith('https://') else '') + '.'
        out.append(f'<p class="sub" data-listing="{esc(lst["current"])}">{line}</p>')
    for it in sorted((_status().get(tk) or {}).get('items', []), key=lambda x: x.get('date') or '', reverse=True):
        u = str(it.get('url') or '')
        if not (it.get('date') and it.get('text') and u.startswith('https://')):
            continue
        out.append(f'<p class="sub" data-status="{esc(it["date"])}"><b>{pretty(it["date"])}:</b> {esc(it["text"])} '
                   f'(<a href="{esc(u)}" rel="nofollow noopener">{esc(it.get("label") or "filing")}</a>)</p>')

    # Upcoming — driven by the CURRENT SLATE, not the /pdufa slug directories.
    # The slug dirs are stale static pages: a swept/decided catalyst (e.g. MRK-keytruda, approved
    # 2026-07-10) still has its /pdufa page saying "target 2026-08-17". Listing slug dirs would
    # resurrect exactly the decided-as-pending phantoms we spent sessions removing. The slate is
    # the authoritative forward calendar; link each slate row to a matching detail page by drug
    # token when one exists, else to the month calendar. Never link a swept page back onto a hub.
    def _href(drug, date=''):
        s = pick_event_slug(tk, drug, date, slugs)
        return f'/pdufa/{s}' if s else '/calendar'

    if overdue:
        out.append('<h2>Past the goal date, no decision yet</h2>')
        for c in sorted(overdue, key=lambda x: x.get('date') or ''):
            x = pdue[str(c.get('date'))]
            drug = c.get('drug') or x.get('drug') or ''
            href = x.get('url') if str(x.get('url') or '').startswith('/pdufa/') else _href(drug, c.get('date'))
            if x.get('miss_date') and x.get('miss_text'):
                st = (f'On {pretty(x["miss_date"])} the sponsor said the FDA would not act by the goal date'
                      + ('; the review is ongoing' if 'ongoing' in x['miss_text'].lower() else '')
                      + f'. No decision on record as of {pretty(_ET_TODAY)}.')
            else:
                st = f'No FDA decision or sponsor announcement on record as of {pretty(_ET_TODAY)}.'
            out.append(f'<a class="row" href="{esc(href)}"><span class="t">{tk} · goal {esc(x["goal_words"])} passed'
                       f'</span><span class="d">{esc(drug) or "FDA decision"}: {esc(st)}</span></a>')

    up = sorted((c for c in fwd.get(tk, []) if c not in overdue), key=lambda x: x.get('date') or '9999')
    wins = sorted(WIN.get(tk, []), key=lambda x: x['sort'])
    adc = sorted(ADCOM.get(tk, []), key=lambda x: x['date'])
    if up or wins or adc:
        out.append('<h2>Upcoming FDA catalysts</h2>')
        for a in adc:
            href = a['url'] if a['url'].startswith('/pdufa/') and os.path.exists(
                os.path.join(SITE, a['url'].strip('/'), 'index.html')) else '/adcomm'
            out.append(f'<a class="row" href="{esc(href)}"><span class="t">{tk} · {pretty(a["date"])} '
                       f'<small style="font-weight:400;color:#a7bcd9">(FDA advisory committee meeting)</small></span>'
                       f'<span class="d">{esc(a["committee"])}, per the FDA\'s notice: {esc(a["drug"])}. '
                       f'The committee advises; the FDA is not bound by its advice.</span></a>')
        for c in up:
            drug, ind, date = c.get('drug') or '', c.get('indication') or '', c.get('date') or ''
            href = _href(drug, date)
            label = f'{tk} · {pretty(date)}' if date else tk
            d2 = ' — '.join(x for x in (esc(drug) or 'FDA decision', esc(ind)) if x)
            out.append(f'<a class="row" href="{href}"><span class="t">{label}</span>'
                       f'<span class="d">{d2}</span></a>')
        for w in wins:   # the period the sponsor gave, never its sort-key day
            d2 = ' — '.join(x for x in (esc(w['drug']) or 'FDA decision', esc(w['indication'])) if x)
            out.append(f'<a class="row" href="{esc(w["url"])}"><span class="t">{tk} · {esc(w["label"])} '
                       f'<small style="font-weight:400;color:#a7bcd9">(no day stated)</small></span>'
                       f'<span class="d">{d2}</span></a>')

    # Decision history — link to the existing /fda-decision pages, newest first, verified to exist
    ph = sorted(past.get(tk, []), key=lambda x: (fda_action_day(tk, x['date'])[0], x['date']), reverse=True)
    ph = [p for p in ph if os.path.exists(os.path.join(SITE, 'fda-decision', f"{tk}-{p['date']}", 'index.html'))]
    if ph:
        out.append(f'<h2>FDA decision history ({len(ph)})</h2>')
        for p in ph:
            badge = '<span class="badge app">✓ Approved</span>' if p['outcome'] == 'Approved' else \
                    ('<span class="badge crl">✕ CRL</span>' if p['outcome'] == 'CRL' else '')
            lab = esc(p['label']) or 'FDA decision'
            # 2026-11-18 (design red team, change 2): the row printed the archive link's date, which is when the
            # decision was made public. CAPR's 2025 letter is dated Jul 9 but the row said Jul 11. The row now
            # prints the FDA's own action day and names the announcement only where it differs.
            when = history_when(tk, p['date'])
            out.append(f'<a class="row" href="/fda-decision/{tk}-{p["date"]}">'
                       f'<span class="t">{when}{badge}</span>'
                       f'<span class="d">{lab}</span></a>')

    # 2026-12-22: CRLs the company announced itself that are not tracked decisions, each linking its /crl day page
    # (which carries the company's own source). Never blended into the decision history count above.
    ac = _announced_crls().get(tk, [])
    if ac:
        # one record can stand for more than one letter (Regeneron's odronextamab release: 2), so the count is letters
        n_let = sum(int(r.get("letters") or 1) for r in ac)
        out.append(f'<h2 id="announced-crls">Complete Response Letters the company announced ({n_let})</h2>')
        for r in ac:
            iso = r["announce_date"]
            d = dt.date.fromisoformat(iso)
            href = f"/crl/{d.year}/{d.strftime('%B').lower()}/{d.day}"
            drug = r.get("drug_short") or r.get("drug") or "application"
            app = r.get("application") or ""
            k = int(r.get("letters") or 1)
            many = f"; {k} letters" if k > 1 else ""
            letter = (f"; the company says the letter is dated {pretty(r['crl_date'])}"
                      if r.get("crl_date") and r["crl_date"] != iso else "")
            out.append(f'<a class="row" href="{href}"><span class="t">{pretty(iso)} '
                       f'<small style="font-weight:400;color:#a7bcd9">(announced)</small><span class="badge crl">✕ CRL</span>'
                       f'</span><span class="d">{esc(drug)}{" (" + esc(app) + ")" if app else ""}{many}{esc(letter)}</span></a>')

    # Clinical readouts. The hub has always SAID it covers "PDUFA dates, advisory committee
    # meetings and clinical readouts", but it was built only from the PDUFA slate and the
    # decisions archive, so a company whose catalyst is a readout had no hub at all: AMLX posted
    # a positive Phase 3 on 2026-08-18 (published to /readouts at +63.8%) and /ticker/AMLX was a
    # 404 for six days. Readouts come from the dataset, and a reported one carries its outcome.
    rh = sorted(readouts.get(tk, []), key=lambda x: x['date'], reverse=True)
    if rh:
        out.append(f'<h2 id="readouts">Clinical readouts ({len(rh)})</h2>')  # change 9: the screener links here
        for r in rh:
            oc = str(r.get('outcome') or '')
            badge = (f'<span class="badge app">✓ {esc(oc)}</span>' if oc.lower().startswith('pos')
                     else (f'<span class="badge crl">✕ {esc(oc)}</span>'
                           if oc.lower().startswith('neg') else ''))
            if not badge and r.get('status') == 'Reported':
                # 2026-11-30 (live check): /ticker/SLGL listed Sol-Gel's Nov 30 Phase 3 top-line, reported that morning,
                # as a bare "Nov 30, 2026" row, because its outcome is worded "Met primary endpoint" (not pos/neg). A
                # reported row always says so, with the outcome in the row's own words when it has one.
                # red team: KYTX's row reads "Trial terminated; no readout"; "Reported ·" in front would contradict it.
                badge = ('<span class="badge past">' + esc(oc) + '</span>'
                         if re.search(r'terminat|no readout|withdrawn|discontinu', oc, re.I) else
                         '<span class="badge past">Reported' + (f' · {esc(oc)}' if oc else '') + '</span>')
            # 2026-12-15: Disc's bitopertin APOLLO row is dated Dec 15 and Disc posted the ASH results that day. The
            # row said nothing on its own day, because the label waited for the date to pass. Once a company has
            # released or posted the results, the hub says so on the day itself.
            if not badge and r.get('held') and r.get('status') != 'Reported':
                # 2026-12-24 (held_rows.py): a held row is never shown as on track; the badge names why, and the row
                # links the filing.
                badge = '<span class="badge past">' + esc(r['held']) + '</span>'
            _released = (r.get('resolution') == 'sponsor_release' and len(r.get('res_date') or '') == 10
                         and r['res_date'] <= _ET_TODAY)
            if not badge and r.get('status') != 'Reported' and (
                    _window_end(r['date'], r.get('precision')) < _ET_TODAY or _released):
                # red team 2026-11-17: SRPT's Sep 2026 registry window was listed with no status, two
                # months after it closed, reading like a catalyst still to come.
                lab = _PAST_LABEL.get(r.get('resolution'), 'Date passed, no result yet')
                if r.get('resolution') == 'sponsor_release' and r.get('res_kind') == 'presentation':
                    lab = 'Results presented'  # 2026-12-01: a company-posted talk/poster, not a press release
                # 2026-11-27: a registry-dated row whose trial ClinicalTrials.gov lists as terminated, withdrawn or
                # suspended said "Date passed, no result yet" here while the API and /readouts said "Terminated per
                # registry". With no sponsor finding on the row, the hub now states the registry's status too.
                if not r.get('resolution') and r.get('reg_status') in _REG_STOP:
                    lab = _REG_STOP[r['reg_status']]
                if r.get('precision') == 'day' and r.get('resolution') == 'no_topline':
                    # 2026-11-27: a dated presentation is not a topline window (NTLA ISA e-poster, INBX CTOS talk).
                    lab = 'Scheduled date passed, no company results release found'
                if r.get('resolution') == 'sponsor_release' and len(r.get('res_date') or '') == 10:
                    # 2026-11-27 (live check): KPTI's XPORT-EC-042 row read "2026-05 Results released", the registry
                    # month beside the label, as if results came out in May. They came out on Jul 30 (PR Newswire).
                    # The hub now names the release day and links the release.
                    lab = ('Results presented ' if r.get('res_kind') == 'presentation' else 'Results released ') \
                        + pretty(r['res_date'])
                    if r.get('res_tip'):
                        # 2026-12-20: a trial-in-progress poster gives the study design only (Geron IMAGINE, ASH #3402)
                        lab = f"{TIP_LABEL}, {pretty(r['res_date'])}"
                elif r.get('res_tip'):
                    lab = TIP_LABEL
                badge = '<span class="badge past">' + lab + '</span>'
            when = (pretty(r['date']) if r.get('precision') == 'day' else f"Q{(int(r['date'][5:7]) - 1) // 3 + 1} {r['date'][:4]}" if (r.get('precision') == 'quarter' and len(r['date']) >= 7) else esc(r['label']) if (r.get('precision') == 'year' and r.get('label')) else r['date'][:4] if r.get('precision') == 'year' else r['date'][:7])  # 2026-11-17: a year-precision window is not its December; 2026-12-24: nor a quarter its last month ("2027-03" read as March for Cocrystal's "first quarter of 2027")
            href = r.get('url') or '/readouts'
            if r.get('held') and str(r.get('held_url') or '').startswith('https://') and r.get('status') != 'Reported':
                href = r['held_url']
            if r.get('resolution') == 'sponsor_release' and str(r.get('res_url') or '').startswith('https://') \
                    and r.get('status') != 'Reported':
                href = r['res_url']
            ext = ' rel="nofollow"' if str(href).startswith('http') else ''
            out.append(f'<a class="row" href="{esc(href)}"{ext}>'
                       f'<span class="t">{when}{badge}</span>'
                       f'<span class="d">{esc(r.get("drug") or "Clinical readout")}</span></a>')
            if r.get('interim') and r.get('status') != 'Reported':
                # 2026-12-25 (upkeep red team): interim data the company released before the window closed, linked
                # (readout_interim). Shown while the window is open too (Cardiff's CRDF-004 ASCO data, Jun 2, 2026).
                out.append(f'<div class="note" style="margin:-2px 0 8px 12px;font-size:12.5px">Interim data released '
                           f'{pretty(r["interim"]["date"])}{", before the window closed" if "badge past" in badge else ""}: '
                           f'<a href="{esc(r["interim"]["url"])}" rel="nofollow">company release</a></div>')

        # 2026-11-25 (David: link the readouts): each readout row links its source, so the drug pages those
        # readouts belong to are listed once beneath them (only pages that exist; readout_links.py).
        dps = []
        for r in rh:
            dp_ = r.get('drug_page')
            if dp_ and dp_ not in [x[0] for x in dps]:
                dps.append((dp_, _drug_title(dp_) or dp_.rsplit('/', 1)[-1]))
        if dps:
            out.append('<div style="margin:10px 0 4px">' + ''.join(
                f'<a class="chip" href="{esc(u)}">{esc(n[:40])} drug page →</a>' for u, n in dps[:12]) + '</div>')

    ch = sorted(confs.get(tk, []), key=lambda x: x['date'])
    if ch:
        out.append(f'<h2>Conference presentations ({len(ch)})</h2>')
        for c in ch:
            pt = f" ({esc(c['ptype'])})" if c.get('ptype') else ''
            out.append(f'<a class="row" href="/conference/{esc(c["conf"])}">'
                       f'<span class="t">{pretty(c["date"])}</span>'
                       f'<span class="d">{esc(c.get("drug") or "Presentation")} at '
                       f'{esc(c["name"])}{pt}</span></a>')

    out.append('<div style="margin:16px 0">'
               '<a class="chip" href="/calendar">Full PDUFA calendar →</a>'
               '<a class="chip" href="/decisions">All FDA decisions →</a>'
               '<a class="chip" href="/readouts">Phase readouts →</a></div>')
    out.append('<a class="cta" href="/calendar"><b>See the full 2026 PDUFA calendar &rarr;</b></a>')
    out.append('<p class="note">This page aggregates ' + tk + "'s FDA catalysts from pdufa.bio's own "
               'calendar and decision archive. Each item links its own page, which names its source or says '
               'plainly that it has none. Facts and dates '
               'only; verify against primary FDA / SEC / company filings.</p>')
    out.append(FOOTER)
    out.append('</div><script src="/cmdk.js" defer></script></body></html>')
    return "".join(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    fwd, past, name, slugs, readouts, confs = load_data()
    tickers = set(fwd) | set(past) | set(readouts) | set(WIN)
    # 2026-12-24 (rebuild blocked): a ticker whose only lines are sourced status lines (ticker_status.json: CABA after
    # its readout rows left on the Dec 22 clinical hold) fell out of this set, so its hub kept the old template and
    # test_ticker_status_lines failed. Every ticker with a status line gets a hub.
    tickers |= set(_status())
    # 2026-11-26 (red team): a hub whose last readout row left the dataset (company acquired, readout reported
    # and retired, estimate replaced under another ticker) fell out of this set and was never rebuilt, so it kept
    # listing the removed rows and linking drug pages that no longer exist (12 hubs, CSTL still showed FCX-007,
    # which is Castle Creek's, not Castle Biosciences'). Rebuild any hub on disk that this builder wrote with a
    # readouts section, so the stale rows leave it; keep the company name the page already carried.
    hub_dir = os.path.join(SITE, 'ticker')
    for tk in sorted(os.listdir(hub_dir)):
        hp = os.path.join(hub_dir, tk, 'index.html')
        if tk in tickers or not os.path.exists(hp):
            continue
        old = open(hp, encoding='utf-8', errors='replace').read()
        if 'Clinical readouts (' not in old:
            continue
        tm = re.search(r'<title>(.+?) \(' + re.escape(tk) + r'\)', old)
        if tm and tk not in name:
            nm = html.unescape(tm.group(1)).strip()
            if nm and nm != tk:
                name[tk] = nm
        tickers.add(tk)
        print(f'  rebuilt with no rows on file: {tk}')
    tickers = sorted(tickers)
    print(f'{len(tickers)} ticker hubs to build '
          f'({sum(1 for t in tickers if slugs.get(t) and past.get(t))} with both, '
          f'{sum(1 for t in tickers if slugs.get(t) and not past.get(t))} upcoming-only, '
          f'{sum(1 for t in tickers if past.get(t) and not slugs.get(t))} history-only)')

    built, links, deadlinks = 0, 0, 0
    for tk in tickers:
        h = render(tk, fwd, past, name, slugs, readouts, confs)
        links += len(re.findall(r'href="/(?:pdufa|fda-decision)/', h))
        if a.dry_run:
            continue
        d = os.path.join(SITE, 'ticker', tk)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)
        built += 1

    # verify every outbound event link resolves to a real file (no manufactured 404s)
    for tk in tickers:
        for s in slugs.get(tk, []):
            if not os.path.exists(os.path.join(SITE, 'pdufa', s, 'index.html')):
                deadlinks += 1; print(f'  DEAD /pdufa/{s}')
    print(f'built {built} hubs, {links} internal links, {deadlinks} dead links (must be 0)')

    if a.dry_run:
        print('--dry-run: nothing written'); return

    # sitemap: add every hub
    P = os.path.join(SITE, 'sitemap.xml'); s = open(P, encoding='utf-8').read()
    import shutil; shutil.copy2(P, P + '.bak_' + TODAY + '_hubs')
    added = 0
    anchor = re.search(r'<url><loc>https://www\.pdufa\.bio/[^<]*</loc>.*?</url>\n?', s, re.S)
    if anchor is None:
        # build_sitemap.py owns the sitemap now and reformats it; this legacy insert step just
        # crashed on the new format (2026-08-20). The hubs are already written; build_sitemap
        # picks them up on its own pass.
        print('sitemap: anchor not found (build_sitemap.py owns the file now); skipped')
        return
    ins = anchor.end()
    block = ''
    for tk in tickers:
        loc = f'https://www.pdufa.bio/ticker/{tk}'
        if loc + '</loc>' in s:
            continue
        block += f'<url><loc>{loc}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq></url>\n'
        added += 1
    s = s[:ins] + block + s[ins:]
    open(P, 'w', encoding='utf-8').write(s)
    import xml.dom.minidom as X; X.parseString(s)
    print(f'sitemap: +{added} hub URLs, now {s.count("<loc>")} total, well-formed')


if __name__ == '__main__':
    main()

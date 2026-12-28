# -*- coding: utf-8 -*-
"""build_fda_signature_times.py -- /research/fda-letter-signing-times: when the FDA e-signed its released CRLs.

OMW 2026-12-28 (moat map item 3). Since 2019 the signature page of a CDER letter prints the date and time of each
electronic signature ("ALIZA M THOMPSON 07/28/2021 04:27:54 PM"). The FDA's CRL release (openFDA transparency/crl)
carries that page in each letter's text. This page counts those stamps: by hour of day, by weekday, the share signed
at or after 4 PM, the Friday share, and by year. No other source publishes these counts.

What is counted, per Complete Response Letter in the newest corpus snapshot (one per letter, the /crl/facts repeat rule):
  * the LAST e-signature stamp on the letter's signature page (a letter with two signers takes effect at the second);
  * only when that stamp's date is the letter's own printed date (a stamp on another date would belong to another
    letter in a combined PDF; the build prints how many, so far none);
  * letters this site has hand-verified as corrected or reissued versions (_crl_letter_findings.json gives an FDA
    action date other than the printed date) are left out: their stamp is when the later version was signed.
Letters with no stamp time are counted by reason: the older signature page (before 2019) prints the date only,
CBER letters in the release print no electronic signature page, and a record with no text.

TIME ZONE. The stamps print no zone. Gate check 2026-12-28 (OMW): they read as US Eastern clock time, daylight saving
included (EDT in summer, EST in winter):
  * Awiqli approval letter (BLA 761326 Orig 2) stamped 03/26/2026 06:57:47 PM; Novo Nordisk's announcement page is
    timestamped 2026-03-26T23:36:45Z (7:36 PM EDT). Read as Central time or later, or as fixed EST, the stamp would
    come after the announcement. Novo's icodec CRL (07/10/2024 03:22:11 PM vs 2024-07-10T21:45:38Z) and Wegovy HD
    letter (03/19/2026 09:20:19 AM vs 2026-03-19T15:40:54Z) rule out Pacific time as well.
  * Read as UTC, the stamps would put FDA signatures between 3 AM and 6 PM Eastern with almost none in the evening,
    and a UTC clock would shift the hours by one between EDT and EST months; the median signing time in EDT months
    and EST months is within a quarter hour (1:46 PM and 1:33 PM on the Dec 18 snapshot; the page prints it).
  * Every stamp's date equals the letter's printed date (none differ).
The evidence table on the page lists the checks against US-listed sponsors' own announcements, each with its source.

Per-letter rows (public-only rule): only letters that one of this site's decision pages carries (a US-listed company's
page links the FDA's PDF in its CRLSRC block). Aggregates use every stamped letter.

FACTS ONLY. Counts of past letters. Nothing here says when any pending application will be acted on.
Writes the page, data/fda-letter-signing-times.csv (the counts), a card on /research.
tests/test_fda_signature_times.py recounts from the corpus with its own parser.

    python build_fda_signature_times.py
"""
import collections
import csv
import datetime as dt
import glob
import io
import json
import os
import re
import statistics
import sys
from urllib.parse import unquote as _uq

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
SLUG = "/research/fda-letter-signing-times"
ROOT = os.path.join(SITE, "research", "fda-letter-signing-times")
INDEX = os.path.join(ROOT, "index.html")
CSV_REL = "data/fda-letter-signing-times.csv"
BASE = "https://www.pdufa.bio"
CRL_API = "https://open.fda.gov/apis/transparency/completeresponseletters/"
FINDINGS = os.path.join(HERE, "_crl_letter_findings.json")

from build_crl_facts import esc, load_letters, pretty  # noqa: E402
from build_crl_companies import page  # noqa: E402
from cite_box import cite_box  # noqa: E402

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CARD_BEGIN, CARD_END = "<!--SIGNTIMES-CARD:BEGIN-->", "<!--SIGNTIMES-CARD:END-->"
SIGPAGE = "electronic signatures for this electronic record"
STAMP = re.compile(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})\s*([AP]M)")
OLD_PAGE = "manifestation of the electronic signature"

# The zone check, US-listed sponsors only (public-only rule). Each: what the FDA letter is, its stamp as printed, the
# sponsor's own statement and the time its source gives, the source, and what the pair rules out.
EVIDENCE = [
    {"letter": "Awiqli (insulin icodec-abae) approval letter, BLA 761326 Original 2, Novo Nordisk",
     "letter_url": "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761326Orig2s000ltr.pdf",
     "stamp": "03/26/2026 06:57:47 PM",
     "said": "Novo Nordisk today announced that the US Food and Drug Administration (FDA) has approved Awiqli®",
     "when": "page timestamp 2026-03-26T23:36:45Z (7:36 PM EDT)",
     "src": "https://www.novonordisk.com/news-and-media/news-and-ir-materials/news-details.html?id=916521",
     "rules_out": "Central, Mountain and Pacific time, and a fixed EST clock: each would put the signature after the announcement"},
    {"letter": "Wegovy HD (semaglutide) approval letter, NDA 215256 S-029, Novo Nordisk",
     "letter_url": "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/215256Orig1s029;218316Orig1s005ltr.pdf",
     "stamp": "03/19/2026 09:20:19 AM",
     "said": "the US Food and Drug Administration (FDA) has approved Wegovy® HD (once-weekly injectable semaglutide 7.2 mg)",
     "when": "page timestamp 2026-03-19T15:40:54Z (11:40 AM EDT)",
     "src": "https://www.novonordisk.com/news-and-media/news-and-ir-materials/news-details.html?id=916516",
     "rules_out": "Pacific time (12:20 PM EDT, after the announcement)"},
    {"letter": "Insulin icodec Complete Response Letter, BLA 761326, Novo Nordisk",
     "letter_url": "https://download.open.fda.gov/crl/CRL_BLA761326_20240710.pdf",
     "stamp": "07/10/2024 03:22:11 PM",
     "said": "Novo Nordisk today announced that the US Food and Drug Administration (FDA) has issued a Complete Response Letter (CRL)",
     "when": "page timestamp 2024-07-10T21:45:38Z (5:45 PM EDT)",
     "src": "https://www.novonordisk.com/news-and-media/news-and-ir-materials/news-details.html?id=168532",
     "rules_out": "Pacific time (6:22 PM EDT, after the announcement)"},
    {"letter": "Patritumab deruxtecan Complete Response Letter, BLA 761366 (Daiichi Sankyo, with Merck)",
     "letter_url": "https://download.open.fda.gov/crl/CRL_BLA761366_20240626.pdf",
     "stamp": "06/26/2024 03:58:39 PM",
     "said": "The U.S. Food and Drug Administration (FDA) has issued a Complete Response Letter (CRL)",
     "when": "Merck's release, June 26, 2024 7:45 pm EDT",
     "src": "https://www.merck.com/news/patritumab-deruxtecan-bla-submission-receives-complete-response-letter-from-fda-due-to-inspection-findings-at-third-party-manufacturer/",
     "rules_out": "nothing on its own; consistent with Eastern time"},
    {"letter": "Bitopertin Complete Response Letter, NDA 220707, Disc Medicine",
     "letter_url": "https://download.open.fda.gov/crl/CRL_NDA220707_20260213.pdf",
     "stamp": "02/13/2026 12:35:22 PM",
     "said": "On February 13, 2026, the Company received a CRL from the FDA",
     "when": "Form 8-K, accepted by EDGAR 2026-02-13 16:28:52 (EDGAR times are Eastern)",
     "src": "https://www.sec.gov/Archives/edgar/data/1816736/000119312526051504/0001193125-26-051504-index.html",
     "rules_out": "nothing on its own; same day, before the filing"},
    {"letter": "Troriluzole Complete Response Letter, NDA 210862, Biohaven",
     "letter_url": "https://download.open.fda.gov/crl/CRL_NDA210862_20251104.pdf",
     "stamp": "11/04/2025 10:20:43 AM",
     "said": "Following receipt of the CRL today, Biohaven is in the process of formally requesting a meeting as soon as possible.",
     "when": "Biohaven's release, November 4, 2025 at 8:06 PM EST",
     "src": "https://ir.biohaven.com/news-releases/news-release-details/fda-issues-complete-response-letter-biohavens-vyglxia",
     "rules_out": "nothing on its own; same day, two days after the change to EST"},
]


def us_dst(d):
    """True when US Eastern clocks were on daylight time that day (2007 rule; letters here are 2019 on)."""
    m = dt.date(d.year, 3, 8)
    m += dt.timedelta(days=(6 - m.weekday()) % 7)        # second Sunday in March
    n = dt.date(d.year, 11, 1)
    n += dt.timedelta(days=(6 - n.weekday()) % 7)        # first Sunday in November
    return m <= d < n


def stamps_of(text):
    """Every stamp on the newer signature page (after its header), as datetimes, in page order."""
    i = text.find(SIGPAGE)
    if i < 0:
        return None
    out = []
    for mo, da, yr, h, mi, s, ap in STAMP.findall(text[i:]):
        hh = int(h) % 12 + (12 if ap.upper() == "PM" else 0)
        out.append(dt.datetime(int(yr), int(mo), int(da), hh, int(mi), int(s)))
    return out


def clock(t):
    h = t.hour % 12 or 12
    return f"{h}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}"


def hour_label(h):
    a = h % 12 or 12
    return f"{a}:00 to {a}:59 {'AM' if h < 12 else 'PM'}"


def pct(k, n):
    if not n:
        return "n/a"
    x = 100.0 * k / n
    return f"{x:.1f}%" if 0 < x < 1 else f"{x:.0f}%"


def median_clock(ts):
    mins = statistics.median(t.hour * 60 + t.minute + t.second / 60.0 for t in ts)
    m = int(round(mins))
    return clock(dt.datetime(2000, 1, 1, m // 60, m % 60))


def collect():
    R = load_letters()
    try:
        act = {x["file_name"]: x["fda_action_date"] for x in json.load(io.open(FINDINGS, encoding="utf-8"))["letters"]
               if x.get("fda_action_date")}
    except Exception:
        act = {}
    rows, why = [], collections.Counter()
    for L in R["crl"]:
        t = L["text"]
        st = stamps_of(t)
        if not t.strip():
            why["no_text"] += 1
            continue
        if not st:
            if st == [] or OLD_PAGE in t:        # a signature page with a date and no time (2018 and earlier)
                why["date_only"] += 1
                why["date_only_last"] = max(why["date_only_last"], L["date"].toordinal())
            elif "Center for Biologics Evaluation and Research" in t:
                why["no_sigpage"] += 1               # CBER letters: the released text has no e-signature page
            else:
                why["no_sigpage_other"] += 1
            continue
        last = max(st)
        if last.time() == dt.time(0, 0, 0):          # "12:00:00 AM" exactly reads as a date with no time recorded
            why["midnight"] += 1
            continue
        if last.date() != L["date"]:
            why["stamp_other_date"] += 1
            continue
        a = act.get(L["file"])
        if a and a != L["date"].isoformat():
            why["corrected"] += 1
            continue
        rows.append({"L": L, "t": last, "n_sig": len(st), "dst": us_dst(last.date())})
    return R, rows, why


def decision_pages():
    """FDA PDF file name -> decision page slug, for this site's decision pages that carry the released letter."""
    out = {}
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        m = re.search(r'<!--CRLSRC:BEGIN-->.*?href="https://download\.open\.fda\.gov/crl/([^"]+)"', doc, re.S)
        if m:
            out.setdefault(_uq(m.group(1)), os.path.basename(os.path.dirname(p)))
    return out


def ticker_of(slug):
    """'ALVO-2025-11-03' -> 'ALVO' (a decision page's slug is the ticker and the decision date)."""
    m = re.match(r"(.+?)-\d{4}-\d{2}-\d{2}(?:-.*)?$", slug)
    return m.group(1) if m else slug


def main():
    R, rows, why = collect()
    if not rows:
        print("fda-letter-signing-times: no stamped letters found; page left as it was")
        return 0
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    N = len(rows)
    n_cr = len(R["crl"])
    ts = [r["t"] for r in rows]
    by_hour = collections.Counter(t.hour for t in ts)
    by_day = collections.Counter(t.weekday() for t in ts)
    by_year = collections.defaultdict(list)
    for t in ts:
        by_year[t.year].append(t)
    at4 = sum(1 for t in ts if t.hour >= 16)
    at5 = sum(1 for t in ts if t.hour >= 17)
    noon = sum(1 for t in ts if t.hour < 12)
    fri = by_day[4]
    wkend = by_day[5] + by_day[6]
    multi = sum(1 for r in rows if r["n_sig"] > 1)
    lo, hi = min(t.date() for t in ts), max(t.date() for t in ts)
    edt = [r["t"] for r in rows if r["dst"]]
    est = [r["t"] for r in rows if not r["dst"]]
    med_all = median_clock(ts)
    snap, upd = R["snap"], R["last_updated"]
    yr_after4 = {y: sum(1 for t in v if t.hour >= 16) for y, v in by_year.items()}
    yr_fri = {y: sum(1 for t in v if t.weekday() == 4) for y, v in by_year.items()}

    # ---- CSV: the counts on the page ----
    with io.open(os.path.join(ROOT, *CSV_REL.split("/")), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["table", "group", "letters", "of_letters", "share_pct", "time_zone", "corpus_snapshot", "license"])
        tz = "US Eastern (EDT or EST, as on the day)"
        for h in range(24):
            if by_hour[h]:
                w.writerow(["hour_of_day", hour_label(h), by_hour[h], N, f"{100.0 * by_hour[h] / N:.1f}", tz, snap,
                            "CC BY 4.0 https://pdufa.bio"])
        for i, d in enumerate(DAYS):
            w.writerow(["weekday", d, by_day[i], N, f"{100.0 * by_day[i] / N:.1f}", tz, snap, "CC BY 4.0 https://pdufa.bio"])
        for lab, k in (("signed at or after 4:00 PM", at4), ("signed at or after 5:00 PM", at5),
                       ("signed before 12:00 PM", noon), ("signed on a Friday", fri),
                       ("signed on a Saturday or Sunday", wkend), ("two or more signatures", multi)):
            w.writerow(["summary", lab, k, N, f"{100.0 * k / N:.1f}", tz, snap, "CC BY 4.0 https://pdufa.bio"])
        for y in sorted(by_year):
            v = by_year[y]
            w.writerow(["year_letters", str(y), len(v), N, f"{100.0 * len(v) / N:.1f}", tz, snap, "CC BY 4.0 https://pdufa.bio"])
            w.writerow(["year_at_or_after_4pm", str(y), yr_after4[y], len(v), f"{100.0 * yr_after4[y] / len(v):.1f}", tz,
                        snap, "CC BY 4.0 https://pdufa.bio"])
            w.writerow(["year_friday", str(y), yr_fri[y], len(v), f"{100.0 * yr_fri[y] / len(v):.1f}", tz, snap,
                        "CC BY 4.0 https://pdufa.bio"])
        for lab, k in (("no stamp time: signature page prints the date only (older format)", why["date_only"]),
                       ("no stamp time: no electronic signature page in the text (CBER letters)", why["no_sigpage"]),
                       ("no stamp time: no electronic signature page in the text (other letters)", why["no_sigpage_other"]),
                       ("no stamp time: record has no text", why["no_text"]),
                       ("left out: corrected or reissued letter", why["corrected"]),
                       ("left out: stamp reads exactly 12:00:00 AM", why["midnight"]),
                       ("left out: stamp dated other than the letter", why["stamp_other_date"])):
            w.writerow(["not_counted", lab, k, n_cr, f"{100.0 * k / n_cr:.1f}", "", snap, "CC BY 4.0 https://pdufa.bio"])

    # ---- page ----
    lede = (f"Of {N} FDA Complete Response Letters whose signature page prints a time ({pretty(lo)} to {pretty(hi)}), "
            f"{at4} ({pct(at4, N)}) were e-signed at or after 4:00 PM Eastern time and {fri} ({pct(fri, N)}) on a "
            f"Friday. The median signing time is {med_all}.")
    title = f"When the FDA Signs CRLs: Time of Day on {N} Letters | pdufa.bio"
    desc = (f"{at4} of {N} released FDA CRLs were e-signed at or after 4 PM Eastern and {fri} on a "
            "Friday: counts by hour, weekday and year from the letters' signature pages.")
    parts = []
    if why["date_only"]:
        parts.append(f"{why['date_only']} whose signature page prints the date only (the older format, on letters "
                     f"dated up to {pretty(dt.date.fromordinal(why['date_only_last']))})")
    if why["no_sigpage"]:
        parts.append(f"{why['no_sigpage']} from the FDA's biologics center (CBER), whose released text carries no "
                     "electronic signature page")
    if why["no_sigpage_other"]:
        parts.append(f"{why['no_sigpage_other']} other letters whose released text carries no electronic signature page")
    if why["no_text"]:
        parts.append(f"{why['no_text']} released with no text")
    if why["corrected"]:
        parts.append(f"{why['corrected']} that this site has checked as corrected or reissued versions, whose stamp is "
                     "when the later version was signed, not the date of the FDA's action")
    if why["midnight"]:
        parts.append(f"{why['midnight']} whose stamp reads exactly 12:00:00 AM, which reads as a date with no time "
                     "recorded")
    if why["stamp_other_date"]:
        parts.append(f"{why['stamp_other_date']} whose stamp is dated other than the letter")
    not_txt = (f"The release holds {n_cr} Complete Response Letters. {N} print a signing time and are counted."
               + (" Not counted: " + "; ".join(parts[:-1]) + ("; and " if len(parts) > 1 else "") + parts[-1] + "."
                  if parts else ""))
    B = ['<h1>When the FDA <span class="g">signs its letters</span></h1>',
         f'<p class="sub" data-signtimes="lede">{esc(lede)}</p>',
         '<p class="sub" data-signtimes="what">The FDA signs its action letters electronically, and the signature page '
         'of each letter prints the date and time of every signature. This page counts those times on the Complete '
         'Response Letters the FDA has released (<a href="/learn/what-is-a-crl">what a CRL is</a>), read from the '
         f'letters\' text in <a href="{CRL_API}">openFDA</a> (last updated {esc(upd)}; snapshot {esc(snap)}). Where a '
         'letter has two or more signatures, the last one counts, because the letter is complete then. A signing time '
         'is not the time the company received the letter or announced it. All times are US Eastern time, as the '
         'stamps read (EDT in summer, EST in winter); the stamps print no zone, and how that was checked is set out '
         'below. These are counts of past letters only, not a forecast: they do not say when any pending application '
         'will be acted on.</p>',
         f'<p class="sub" data-signtimes="not-counted">{esc(not_txt)}</p>',
         '<h2>Signing time by hour of day (US Eastern time)</h2>',
         '<table data-signtimes="hour"><tr><th>Signed between</th><th>Letters</th><th>Share</th></tr>']
    for h in range(24):
        if by_hour[h]:
            B.append(f'<tr><td>{esc(hour_label(h))}</td><td>{by_hour[h]}</td><td>{pct(by_hour[h], N)}</td></tr>')
    B.append(f'<tr><td>All</td><td>{N}</td><td>100%</td></tr></table>')
    B.append(f'<p class="sub" data-signtimes="shares">{at4} letters ({pct(at4, N)}) were signed at or after 4:00 PM '
             f'and {at5} ({pct(at5, N)}) at or after 5:00 PM; {noon} ({pct(noon, N)}) were signed before noon. '
             f'{multi} of the {N} letters carry two or more signatures.</p>')
    B.append('<h2>Signing day by weekday</h2>'
             '<table data-signtimes="weekday"><tr><th>Weekday</th><th>Letters</th><th>Share</th></tr>')
    for i, d in enumerate(DAYS):
        B.append(f'<tr><td>{d}</td><td>{by_day[i]}</td><td>{pct(by_day[i], N)}</td></tr>')
    B.append('</table>')
    dp = decision_pages()
    wk_rows = sorted((r for r in rows if r["t"].weekday() >= 5), key=lambda r: r["t"])
    wk_named = [r for r in wk_rows if r["L"]["file"] in dp]
    wk_other = len(wk_rows) - len(wk_named)
    wk_txt = "; ".join(f'<a href="/fda-decision/{esc(dp[r["L"]["file"]])}">{esc(ticker_of(dp[r["L"]["file"]]))}</a> '
                       f'{esc(r["L"]["app_txt"])}, {esc(DAYS[r["t"].weekday()])} {esc(pretty(r["t"].date()))} at '
                       f'{esc(clock(r["t"]))}' for r in wk_named)
    if wk_other:
        wk_txt += ("; and " if wk_txt else "") + (f"{wk_other} letter" if wk_other == 1 else f"{wk_other} letters") + \
            " to a company with no decision page on this site"
    B.append(f'<p class="sub" data-signtimes="weekend">{wkend} of the {N} letters were signed on a Saturday or Sunday'
             + (": " + wk_txt if wk_rows else "") + '.</p>')
    B.append('<h2>By year</h2><table data-signtimes="year"><tr><th>Year</th><th>Letters with a time</th>'
             '<th>Median signing time</th><th>At or after 4 PM</th><th>On a Friday</th></tr>')
    for y in sorted(by_year, reverse=True):
        v = by_year[y]
        B.append(f'<tr><td>{y}</td><td>{len(v)}</td><td>{esc(median_clock(v))}</td>'
                 f'<td>{yr_after4[y]} ({pct(yr_after4[y], len(v))})</td><td>{yr_fri[y]} ({pct(yr_fri[y], len(v))})</td></tr>')
    B.append('</table>')

    # zone check
    B.append('<h2>Which clock the stamps use</h2>')
    B.append(f'<p class="sub" data-signtimes="zone">The stamps print no time zone. They read as US Eastern clock time, '
             f'the time at the FDA\'s headquarters in Silver Spring, Maryland, with daylight saving time. Three checks: '
             f'every stamp carries the letter\'s own printed date; the median signing time is {esc(median_clock(edt))} in '
             f'the {len(edt)} letters signed while daylight time was in force and {esc(median_clock(est))} in the '
             f'{len(est)} signed on standard time, so the stamps move with US clock changes, which a UTC clock would '
             f'not; and the FDA letters below, set against the sponsors\' own announcements, rule out the zones west '
             f'of Eastern. The Awiqli letter, signed after the US clock change of March 8, 2026, also rules out a '
             f'clock fixed on standard time.</p>')
    B.append('<table data-signtimes="evidence"><tr><th>FDA letter</th><th>Stamp as printed</th><th>Sponsor\'s statement</th>'
             '<th>When the sponsor said it</th><th>Rules out</th></tr>')
    for e in EVIDENCE:
        B.append(f'<tr><td><a href="{esc(e["letter_url"])}">{esc(e["letter"])}</a></td><td>{esc(e["stamp"])}</td>'
                 f'<td>&ldquo;{esc(e["said"])}&rdquo;</td><td><a href="{esc(e["src"])}">{esc(e["when"])}</a></td>'
                 f'<td>{esc(e["rules_out"])}</td></tr>')
    B.append('</table>')

    # per-letter rows, listed companies only
    mine = sorted((r for r in rows if r["L"]["file"] in dp), key=lambda r: r["t"], reverse=True)
    if mine:
        B.append('<h2>Letters on this site\'s decision pages</h2>')
        B.append(f'<p class="sub" data-signtimes="rows-lede">{len(mine)} of the {N} counted letters are carried on '
                 'this site\'s decision pages, which cover US-listed companies (the ticker shown is the listed company; '
                 'the letter may name its subsidiary). Each is listed with its signing time. The counts above use every '
                 'letter.</p>')
        B.append('<table data-signtimes="rows"><tr><th>Decision</th><th>Application</th><th>Signed (US Eastern)</th>'
                 '<th>FDA letter</th></tr>')
        for r in mine:
            L, t = r["L"], r["t"]
            s = dp[L["file"]]
            B.append(f'<tr><td><a href="/fda-decision/{esc(s)}">{esc(ticker_of(s))}</a></td><td>{esc(L["app_txt"])}</td>'
                     f'<td>{esc(DAYS[t.weekday()])}, {esc(pretty(t.date()))}, {esc(clock(t))} '
                     f'{"EDT" if r["dst"] else "EST"}</td><td><a href="{esc(L["url"])}">PDF</a></td></tr>')
        B.append('</table>')

    B.append('<h2>Method</h2>')
    B.append('<p class="sub" data-signtimes="method">One row per Complete Response Letter in the release, a repeated '
             'record counted once (same date, type, application numbers and text, the rule of <a href="/crl/facts">CRL '
             'facts</a>). The stamp is read from the text after the signature page\'s heading ("manifestations of any '
             'and all electronic signatures for this electronic record"); the latest stamp counts, and only when its date '
             'is the letter\'s printed date. Hours are clock hours as printed (4:00 PM to 4:59 PM is the 4 PM row). '
             'Weekdays are read from the printed date. Some older letters were released inside a later approval package '
             'and carry a second, later FDA reference number; their stamp is counted as printed. The time a letter was '
             'signed can differ from the time it was sent or received.</p>')
    B.append(cite_box("When the FDA signs its letters", SLUG, f"openFDA CRL snapshot {snap}",
                      f'the FDA\'s released Complete Response Letters, <a href="{CRL_API}">openFDA</a>',
                      csv_path=f"{SLUG}/{CSV_REL}"))
    B.append(f'<p class="sub">The counts as data: <a href="{SLUG}/{CSV_REL}">fda-letter-signing-times.csv</a>. '
             'The FDA\'s data is in the US public domain; this file is free under CC BY 4.0: cite pdufa.bio and link this '
             'page. &middot; <a href="/crl/facts">CRL facts</a> &middot; <a href="/crl">Every released CRL</a> &middot; '
             '<a href="/crl/offices">Which FDA office signed each CRL</a> &middot; '
             '<a href="/research/fda-approval-weekdays">Approval weekdays</a> &middot; <a href="/research">All research</a></p>')
    ld = {"@context": "https://schema.org", "@type": "Dataset",
          "name": "FDA Complete Response Letter e-signature times by hour, weekday and year (pdufa.bio)",
          "description": (f"Hour of day (US Eastern time), weekday and year of the last electronic signature on {N} "
                          f"FDA Complete Response Letters released through openFDA, {lo.isoformat()} to {hi.isoformat()}: "
                          f"{at4} signed at or after 4 PM, {fri} on a Friday. Counts of past letters, not a forecast."),
          "url": BASE + SLUG, "license": "https://creativecommons.org/licenses/by/4.0/",
          "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE + "/"},
          "isBasedOn": [CRL_API], "temporalCoverage": f"{lo.isoformat()}/{hi.isoformat()}",
          "dateModified": upd or snap,
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{BASE}{SLUG}/{CSV_REL}"}]}
    B.append('<script type="application/ld+json">' + json.dumps(ld, separators=(",", ":")) + '</script>')
    io.open(INDEX, "w", encoding="utf-8").write(page(title, desc, SLUG, B))

    card = (f"{CARD_BEGIN}<a class='row' href='{SLUG}'><div class='t'>When the FDA signs its letters</div>"
            f"<div class='d'>{at4} of {N} released FDA complete response letters were e-signed at or after 4 PM "
            f"Eastern and {fri} on a Friday, counted by hour, weekday and year from the letters' own signature "
            f"pages.</div></a>{CARD_END}")
    hub = os.path.join(SITE, "research", "index.html")
    if os.path.exists(hub):
        t = io.open(hub, encoding="utf-8", errors="replace").read()
        if CARD_BEGIN in t:
            t2 = re.sub(re.escape(CARD_BEGIN) + ".*?" + re.escape(CARD_END), lambda m: card, t, flags=re.S)
        else:
            t2 = t.replace("<div class='grid'>", "<div class='grid'>" + card, 1)
        if t2 != t:
            io.open(hub, "w", encoding="utf-8").write(t2)
    print(f"{SLUG}: {N} of {n_cr} CRLs stamped; at/after 4 PM {at4}, Friday {fri}, weekend {wkend}, median {med_all}; "
          f"EDT median {median_clock(edt)} (n={len(edt)}), EST median {median_clock(est)} (n={len(est)}); "
          f"not counted { {k: v for k, v in why.items() if k != 'date_only_last'} }; {len(mine)} decision-page rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())

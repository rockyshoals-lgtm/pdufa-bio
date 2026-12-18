# -*- coding: utf-8 -*-
"""search_weekly_report.py -- one weekly search report for pdufa.bio, from Google and Bing's own APIs (2026-12-18).

WHY: the weekly read of Search Console and Bing Webmaster was done by hand in Claude sessions (and Chrome). Both
already answer an API with keys the repo holds (GSC_SERVICE_ACCOUNT_JSON, BING_WEBMASTER_API_KEY), so a scheduled
job reads them and writes one GitHub issue a week. It reads only; nothing is submitted or changed anywhere.

What it reports, in order:
  1. The goal: "100k impressions and 4k clicks a month by EOQ1 2027" (David, 2026-12-17), against the last 28 days
     of Google plus Bing's last four weekly buckets.
  2. Google this week against last week: clicks, impressions, average position.
  3. Google queries that moved most, striking-distance queries (positions 4-15), top pages, and pages seen but not
     clicked.
  4. Bing's latest week against the week before, and its striking-distance queries.

Time zones: Search Console's days are Pacific time (Google's own reporting day); Bing returns weekly buckets dated
as it labels them. Google's newest data is usually 2-3 days old, so "this week" is the 7 days ending on the newest
day Google has, not the calendar week.

    python search_weekly_report.py --out report.md     # needs the two secrets; prints what it could not read
    python search_weekly_report.py --self-test          # offline (tests/test_search_weekly_report.py)
"""
import argparse
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

GOAL_IMPRESSIONS = 100_000
GOAL_CLICKS = 4_000
GOAL_DATE = dt.date(2027, 3, 31)       # end of Q1 2027
SITE = "https://www.pdufa.bio"


def fmt(n):
    return f"{int(round(n)):,}"


def pct(new, old):
    if not old:
        return "new" if new else "no change"
    return f"{(new - old) / old * 100:+.0f}%"


def q_md(q):
    """A search query typed by anyone, made safe for a public GitHub issue: no code-span break-out, no @mention,
    no link, no HTML."""
    q = " ".join(str(q).split())[:120]
    for a, b in (("`", "'"), ("@", "(at)"), ("[", "("), ("]", ")"), ("<", "&lt;"), (">", "&gt;")):
        q = q.replace(a, b)
    return f"`{q}`"


def n_of(k, word):
    return f"{k} {word}" if k == 1 else f"{k} {word}s"


def n_of_f(k, word):
    return f"{fmt(k)} {word}" if k == 1 else f"{fmt(k)} {word}s"




def wsum(rows):
    """Totals of daily or query rows: clicks, impressions, impression-weighted position."""
    c = sum(r["clicks"] for r in rows)
    i = sum(r["impressions"] for r in rows)
    p = (sum(r["position"] * r["impressions"] for r in rows) / i) if i else 0.0
    return c, i, round(p, 1)


def google_windows(daily):
    """daily: {YYYY-MM-DD: {clicks, impressions, position}}. Returns (end, this-week rows, last-week rows, last 28,
    prior 28), with weeks ending on the newest day Google has."""
    if not daily:
        return None, [], [], [], []
    end = dt.date.fromisoformat(max(daily))

    def span(a, b):
        return [dict(v, date=d) for d, v in daily.items()
                if (end - dt.timedelta(days=b)).isoformat() < d <= (end - dt.timedelta(days=a)).isoformat()]
    return end, span(0, 7), span(7, 14), span(0, 28), span(28, 56)


def query_moves(now, prev, n=8):
    """now/prev: {query: {clicks, impressions, position}}. The queries whose clicks, then impressions, changed most."""
    keys = set(now) | set(prev)
    z = {"clicks": 0, "impressions": 0, "position": 0.0}
    moves = []
    for q in keys:
        a, b = now.get(q, z), prev.get(q, z)
        moves.append((a["clicks"] - b["clicks"], a["impressions"] - b["impressions"], q, a, b))
    up = sorted([m for m in moves if (m[0], m[1]) > (0, 0)], key=lambda m: (-m[0], -m[1]))[:n]
    down = sorted([m for m in moves if (m[0], m[1]) < (0, 0)], key=lambda m: (m[0], m[1]))[:n]
    return up, down


def striking(qs, lo=4.0, hi=15.0, min_impr=20, n=15):
    rows = [dict(v, query=q) for q, v in qs.items() if lo <= v["position"] <= hi and v["impressions"] >= min_impr]
    return sorted(rows, key=lambda r: -r["impressions"])[:n]


def bing_weeks(rows):
    """rows: [{query, impressions, clicks, position, date}] as bing_rank_report builds them (one row per query per
    weekly bucket). Returns the bucket dates, newest last, and {date: {query: totals}}."""
    by = {}
    for r in rows:
        if not r.get("date"):
            continue
        o = by.setdefault(r["date"], {}).setdefault(r["query"], {"clicks": 0, "impressions": 0, "_pw": 0.0})
        o["clicks"] += r["clicks"]
        o["impressions"] += r["impressions"]
        o["_pw"] += r["position"] * r["impressions"]
    for qs in by.values():
        for o in qs.values():
            o["position"] = round(o["_pw"] / o["impressions"], 1) if o["impressions"] else 0.0
            del o["_pw"]
    return sorted(by), by


def build_report(today, g_daily=None, g_q_now=None, g_q_prev=None, g_pages=None, bing_rows=None, notes=()):
    """Markdown for the issue. Any input may be None (that source could not be read); the report says so."""
    out = []
    w = out.append
    g_end, g7, g7p, g28, g28p = google_windows(g_daily or {})
    b_dates, b_by = bing_weeks(bing_rows or [])

    w(f"Read {today.isoformat()} from the Google Search Console API and the Bing Webmaster API. Read-only: nothing was "
      "submitted or changed. Google's days are Pacific time and its newest data is usually 2-3 days old; Bing's "
      "weeks are the buckets Bing returns.")
    w("")

    # 1. goal
    w(f"## Goal: {fmt(GOAL_IMPRESSIONS)} impressions and {fmt(GOAL_CLICKS)} clicks a month by {GOAL_DATE:%B} {GOAL_DATE.day}, {GOAL_DATE.year}")
    tot_c = tot_i = 0
    have = []
    if g28:
        c, i, _ = wsum(g28)
        cp, ip, _ = wsum(g28p)
        tot_c, tot_i = tot_c + c, tot_i + i
        have.append(f"Google ({len(g28)} days to {g_end})")
        if len(g28) >= 28 and len(g28p) >= 28:
            w(f"- **Google, 28 days to {g_end}:** {fmt(c)} clicks ({pct(c, cp)}), {fmt(i)} impressions "
              f"({pct(i, ip)}) against the 28 days before")
        else:
            w(f"- **Google, {len(g28)} of the 28 days to {g_end}:** {fmt(c)} clicks, {fmt(i)} impressions. No change "
              f"shown, because Search Console returned {len(g28)} and {len(g28p)} of the 28 days in the two windows")
    else:
        w("- **Google:** could not be read this week (see notes)")
    b_full = [d for d in b_dates if d <= (today - dt.timedelta(days=7)).isoformat()]
    if b_full:
        last4 = b_full[-4:]
        prev4 = b_full[-8:-4]
        bc = sum(o["clicks"] for d in last4 for o in b_by[d].values())
        bi = sum(o["impressions"] for d in last4 for o in b_by[d].values())
        bcp = sum(o["clicks"] for d in prev4 for o in b_by[d].values())
        bip = sum(o["impressions"] for d in prev4 for o in b_by[d].values())
        tot_c, tot_i = tot_c + bc, tot_i + bi
        have.append(f"Bing ({n_of(len(last4), 'weekly bucket')} {last4[0]} to {last4[-1]})")
        if len(last4) == 4 and len(prev4) == 4:
            chc, chi = f" ({pct(bc, bcp)})", f" ({pct(bi, bip)})"
            tail = " against the 4 before"
        else:
            chc = chi = ""
            tail = f"; no change shown, because only {len(prev4)} of 4 earlier buckets came back"
        w(f"- **Bing, {n_of(len(last4), 'weekly bucket')} {last4[0]} to {last4[-1]}:** {fmt(bc)} clicks{chc}, "
          f"{fmt(bi)} impressions{chi}{tail}. Summed over the queries Bing lists, so Bing's own site totals can be "
          "higher")
    elif b_dates:
        w(f"- **Bing:** no weekly bucket at least 7 days old yet (newest is {b_dates[-1]})")
    else:
        w("- **Bing:** could not be read this week (see notes)")
    if have:
        days_left = (GOAL_DATE - today).days
        w(f"- **Together, {' + '.join(have)}:** {fmt(tot_i)} impressions ({tot_i / GOAL_IMPRESSIONS:.0%} of the "
          f"monthly goal) and {fmt(tot_c)} clicks ({tot_c / GOAL_CLICKS:.0%}). These are sums over 28 days or "
          f"fewer set against a monthly goal, so they understate a full month a little. {max(days_left, 0)} days to "
          f"{GOAL_DATE:%B} {GOAL_DATE.day}")
    w("")

    # 2-3. Google
    if g7:
        c, i, p = wsum(g7)
        cp, ip, pp = wsum(g7p)
        mv = "" if not pp else (", better" if p < pp else ", worse" if p > pp else "")
        w(f"## Google, week ending {g_end}")
        if len(g7) >= 7 and len(g7p) >= 7:
            w(f"- {fmt(c)} clicks ({pct(c, cp)}), {fmt(i)} impressions ({pct(i, ip)}), average position {p} "
              f"(was {pp if pp else 'n/a'}{mv})")
        else:
            w(f"- {fmt(c)} clicks, {fmt(i)} impressions, average position {p}. No change shown, because Search "
              f"Console returned {len(g7)} and {len(g7p)} of the 7 days in this week and last")
        if g_q_now is not None and g_q_prev is not None:
            up, down = query_moves(g_q_now, g_q_prev)
            if getattr(g_q_now, "cut", False) or getattr(g_q_prev, "cut", False):
                # a query past the row limit would read as lost; only list losses when both weeks are whole
                up, down = [], []
            if up:
                w("")
                w("**Queries gaining most** (clicks, then impressions, this week vs last)")
                for dc, di, q, a, b in up:
                    w(f"- {q_md(q)}: {n_of(a['clicks'], 'click')} ({dc:+}), {n_of_f(a['impressions'], 'impression')} ({di:+,}), "
                      f"position {a['position'] or '-'}")
            if down:
                w("")
                w("**Queries losing most**")
                for dc, di, q, a, b in down:
                    w(f"- {q_md(q)}: {n_of(a['clicks'], 'click')} ({dc:+}), {n_of_f(a['impressions'], 'impression')} ({di:+,}), "
                      f"position {a['position'] or '-'} (was {b['position'] or '-'})")
            st = striking(g_q_now)
            if st:
                w("")
                w("**Striking distance** (positions 4-15, 20+ impressions this week; a page edit can move these)")
                for r in st:
                    w(f"- {q_md(r['query'])}: position {r['position']}, {fmt(r['impressions'])} impressions, "
                      f"{n_of(r['clicks'], 'click')}")
        if g_pages:
            pages = sorted(({"page": k, **v} for k, v in g_pages.items()), key=lambda r: (-r["clicks"], -r["impressions"]))
            top = [r for r in pages if r["clicks"]][:10]
            if top:
                w("")
                w("**Top pages by clicks this week**")
                for r in top:
                    w(f"- {q_md(r['page'].replace(SITE, '') or '/')}: {n_of(r['clicks'], 'click')}, {n_of_f(r['impressions'], 'impression')}, "
                      f"impressions, position {r['position']}")
            seen = sorted((r for r in pages if not r["clicks"] and r["impressions"] >= 50),
                          key=lambda r: -r["impressions"])[:10]
            if seen:
                w("")
                w("**Seen but not clicked** (50+ impressions this week, no clicks; the title or snippet is the lever)")
                for r in seen:
                    w(f"- {q_md(r['page'].replace(SITE, '') or '/')}: {fmt(r['impressions'])} impressions, "
                      f"position {r['position']}")
        w("")

    # 4. Bing
    if b_full:
        last, prev = b_full[-1], (b_full[-2] if len(b_full) > 1 else None)
        c, i, p = wsum(list(b_by[last].values()))
        w(f"## Bing, weekly bucket {last} (newest bucket at least 7 days old)")
        if prev:
            cp, ip, pp = wsum(list(b_by[prev].values()))
            w(f"- {n_of(int(c), 'click')} ({pct(c, cp)}), {fmt(i)} impressions ({pct(i, ip)}), average position {p} "
              f"(was {pp if pp else 'n/a'} in the bucket {prev})")
        else:
            w(f"- {n_of(int(c), 'click')}, {fmt(i)} impressions, average position {p}")
        st = striking(b_by[last], lo=2.0, hi=10.0, min_impr=10, n=12)
        if st:
            w("")
            w("**Striking distance on Bing** (positions 2-10, 10+ impressions in the bucket)")
            for r in st:
                w(f"- {q_md(r['query'])}: position {r['position']}, {fmt(r['impressions'])} impressions, "
                  f"{n_of(r['clicks'], 'click')}")
        w("")

    if notes:
        w("## Notes")
        for n in notes:
            w(f"- {n}")
        w("")
    w("_Written by search_weekly_report.py in the weekly search report workflow. It reads Search Console and Bing "
      "Webmaster only; AI-citation figures are not in either API, so they still come from the monthly check._")
    return "\n".join(out) + "\n"


# ---------- live reads ----------

def scrub(text, *secrets):
    """Error text goes into a GitHub issue, which is public while the repo is public. A key must never reach it,
    even if a library one day puts the request URL (Bing's carries ?apikey=) into an exception message."""
    text = str(text)
    import re as _re
    expanded = list(secrets)
    for s in secrets:
        try:
            j = json.loads(s) if s and s.lstrip().startswith("{") else None
        except Exception:  # noqa: BLE001
            j = None
        if isinstance(j, dict):
            expanded += [str(j.get(k) or "") for k in ("private_key", "private_key_id", "client_email", "client_id")]
    text = _re.sub(r"-----BEGIN[^-]*-----.*?(-----END[^-]*-----|$)", "***", text, flags=_re.S)
    for s in expanded:
        if s and len(s) >= 6:
            text = text.replace(s, "***")
    return _re.sub(r"(apikey|key|token|access_token|private_key)=[^&\s\"']+", r"\1=***", text, flags=_re.I)


def read_google(today, notes):
    raw = os.environ.get("GSC_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        notes.append("Google: GSC_SERVICE_ACCOUNT_JSON is not set for this workflow.")
        return None, None, None, None
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        creds = service_account.Credentials.from_service_account_info(
            json.loads(raw), scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
        svc = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
        sites = [s["siteUrl"] for s in (svc.sites().list().execute().get("siteEntry") or [])]
        prop = next((s for s in sites if s == "sc-domain:pdufa.bio"), None) or \
            next((s for s in sites if s == SITE + "/"), None)
        if not prop:
            notes.append(f"Google: the service account sees no pdufa.bio property ({len(sites)} visible).")
            return None, None, None, None

        def q(start, end, dims, limit, pages=1):
            got = []
            for k in range(pages):
                rows = svc.searchanalytics().query(siteUrl=prop, body={
                    "startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": dims,
                    "rowLimit": limit, "startRow": k * limit}).execute().get("rows") or []
                got += rows
                if len(rows) < limit:
                    return got, False
            return got, True

        end = today - dt.timedelta(days=1)
        rows, _ = q(end - dt.timedelta(days=69), end, ["date"], 100)
        daily = {r["keys"][0]: {"clicks": int(r["clicks"]), "impressions": int(r["impressions"]),
                                "position": r["position"]}
                 for r in rows}
        if not daily:
            notes.append("Google: Search Analytics returned no days.")
            return None, None, None, None
        g_end = dt.date.fromisoformat(max(daily))

        class Rows(dict):
            cut = False

        def by_key(res):
            rows, cut = res
            d = Rows({r["keys"][0]: {"clicks": int(r["clicks"]), "impressions": int(r["impressions"]),
                                     "position": round(r["position"], 1)} for r in rows})
            d.cut = cut
            return d
        now = by_key(q(g_end - dt.timedelta(days=6), g_end, ["query"], 25000, pages=4))
        prev = by_key(q(g_end - dt.timedelta(days=13), g_end - dt.timedelta(days=7), ["query"], 25000, pages=4))
        pages = by_key(q(g_end - dt.timedelta(days=6), g_end, ["page"], 25000, pages=2))
        if now.cut or prev.cut:
            notes.append("Google: more than 100,000 query rows in a week, so losses are not listed this week.")
        return daily, now, prev, pages
    except Exception as e:  # noqa: BLE001
        notes.append(f"Google: {type(e).__name__}: {scrub(e, raw)[:160]}")
        return None, None, None, None


def read_bing(notes):
    key = os.environ.get("BING_WEBMASTER_API_KEY", "").strip()
    if not key:
        notes.append("Bing: BING_WEBMASTER_API_KEY is not set for this workflow.")
        return None
    try:
        import bing_rank_report as B
        qs = B.call("GetQueryStats", key, B.SITE) or []
        rows = [{"query": x.get("Query"), "impressions": int(x.get("Impressions") or 0),
                 "clicks": int(x.get("Clicks") or 0), "position": round(float(x.get("AvgImpressionPosition") or 0), 1),
                 "date": B.wcf_date(x.get("Date"))} for x in qs if isinstance(x, dict) and x.get("Query")]
    except Exception as e:  # noqa: BLE001
        notes.append(f"Bing: {type(e).__name__}: {scrub(e, key)[:160]}")
        return None
    if not rows:
        notes.append("Bing: GetQueryStats returned no rows.")
        return None
    return rows


def self_test():
    today = dt.date(2026, 12, 21)
    daily = {}
    for k in range(56):
        d = (dt.date(2026, 12, 18) - dt.timedelta(days=k)).isoformat()
        daily[d] = {"clicks": 4 if k < 7 else 2, "impressions": 400 if k < 28 else 200, "position": 9.0}
    now = {"pdufa calendar": {"clicks": 10, "impressions": 900, "position": 6.2},
           "crl list": {"clicks": 0, "impressions": 30, "position": 11.0}}
    prev = {"pdufa calendar": {"clicks": 4, "impressions": 500, "position": 7.0},
            "old query": {"clicks": 3, "impressions": 80, "position": 5.0}}
    pages = {SITE + "/calendar": {"clicks": 9, "impressions": 700, "position": 6.0},
             SITE + "/crl": {"clicks": 0, "impressions": 120, "position": 12.0}}
    bing = [{"query": "pdufa", "impressions": 300, "clicks": 30, "position": 3.0, "date": f"2026-11-{d:02d}"}
            for d in (6, 13, 20, 27)] + \
           [{"query": "pdufa", "impressions": 100, "clicks": 5, "position": 4.0, "date": f"2026-10-{d:02d}"}
            for d in (2, 9, 16, 23)]
    md = build_report(today, daily, now, prev, pages, bing)
    checks = [
        ("Google, 28 days to 2026-12-18:** 70 clicks" in md, "28-day Google clicks"),
        ("11,200 impressions (+100%)" in md, "28-day Google impressions and change"),
        ("1,200 impressions (+200%)" in md, "Bing 4-bucket impressions"),
        ("12,400 impressions (12% of the monthly goal)" in md and "190 clicks (5%)" in md, "goal progress"),
        ("100 days to March 31" in md, "days to goal"),
        ("`pdufa calendar`: 10 clicks (+6)" in md, "query gain"),
        ("`old query`: 0 clicks (-3)" in md, "query loss"),
        ("`crl list`: position 11.0" in md, "striking distance"),
        ("- `/calendar`: 9 clicks" in md and "- `/crl`: 120 impressions" in md, "pages"),
        ("## Bing, weekly bucket 2026-11-27" in md and "`pdufa`: position 3.0" in md, "Bing week and striking"),
    ]
    checks += [("SECRETKEY123" not in scrub("HTTP 400 for https://x/y?apikey=SECRETKEY123&siteUrl=z", "SECRETKEY123"),
                "key scrubbed from error text"),
               ("abcdef" not in scrub("GET https://x?apikey=abcdef&q=1"), "apikey parameter scrubbed")]
    short = {k: v for k, v in daily.items() if k >= "2026-12-09"}       # 10 days only
    md3 = build_report(today, short, {"a`b @octocat [x](http://e)": {"clicks": 1, "impressions": 40, "position": 5.0}},
                       {}, {}, bing[:5])
    checks += [("10 of the 28 days" in md3 and "returned 10 and 0 of the 28 days" in md3, "partial 28 days"),
               ("returned 7 and 3 of the 7 days" in md3 and "(+133%)" not in md3, "partial week"),
               ("no change shown" in md3 and "(+3900%)" not in md3, "partial Bing buckets"),
               ("@octocat" not in md3 and "](http" not in md3 and "`a'b (at)octocat (x)(http://e)`" in md3,
                "query escaped"),
               ("1 click (+1)" in md3, "singular click"),
               ("MIIEv" not in scrub('bad "private_key": "-----BEGIN PRIVATE KEY-----\\nMIIEvQ\\n-----END PRIVATE KEY-----"'),
                "PEM block scrubbed"),
               ("svc@x.iam" not in scrub("denied for svc@x.iam", '{"client_email": "svc@x.iam", "private_key": "k"}'),
                "service-account email scrubbed")]
    md4 = build_report(today, daily, now, prev, {SITE + "/x?ref=@someone&u=[a](http://evil)": {
        "clicks": 0, "impressions": 90, "position": 8.0}},
        bing + [{"query": "pdufa", "impressions": 1, "clicks": 1, "position": 3.0, "date": "2026-12-18"}])
    checks += [("@someone" not in md4 and "](http" not in md4, "page path escaped"),
               ("## Bing, weekly bucket 2026-11-27" in md4 and "2026-12-18" not in md4.split("## Bing")[1],
                "filling Bing bucket left out"),
               ("no weekly bucket at least 7 days old" in build_report(today, None, None, None, None, [
                   {"query": "q", "impressions": 5, "clicks": 0, "position": 2.0, "date": "2026-12-18"}]),
                "only a filling Bing bucket")]
    md2 = build_report(today, None, None, None, None, None, notes=["Google: down", "Bing: down"])
    checks += [("could not be read" in md2 and "## Notes" in md2 and "of the goal" not in md2, "both sources down")]
    bad = [name for ok, name in checks if not ok]
    if bad:
        print("FAIL -- search_weekly_report self-test: " + ", ".join(bad))
        print(md)
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="search_report.md")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if a.self_test:
        if not self_test():
            return 1
        print("OK -- weekly search report: goal progress, Google week over week, movers, striking distance, pages "
              "and Bing, and a plain note when a source cannot be read.")
        return 0
    today = dt.datetime.now(dt.timezone.utc).date()
    notes = []
    g = read_google(today, notes)
    b = read_bing(notes)
    md = build_report(today, *g, b, notes=notes)
    io.open(a.out, "w", encoding="utf-8").write(md)
    print(md)
    if g[0] is None and b is None:
        print("search_weekly_report: neither Google nor Bing could be read")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

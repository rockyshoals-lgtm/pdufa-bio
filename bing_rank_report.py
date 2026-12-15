# -*- coding: utf-8 -*-
"""bing_rank_report.py -- track Bing separately, because Search Console was hiding a top-3 position.

We are #3 on Bing for the head query and had no idea, because every measurement we take comes from
Google Search Console. That is not a small blind spot. It means the channel where we are actually
winning is the one channel we never look at, so we cannot tell which pages are working, we cannot
tell when we move, and we cannot tell if a change helped or hurt.

Bing Webmaster Tools exposes this over a JSON API, and unlike Google's it gives average position
per query directly. This pulls it, stores a dated snapshot, and reports movement against the last
one.

What it reports, in the order that matters:

  * STRIKING DISTANCE. Queries ranking 2-10. These are worth more attention than anything ranking
    30th, because the distance from 4 to 1 is a page edit and the distance from 34 to 1 is a
    different site. This is the list to work from.
  * MOVEMENT since the previous snapshot, so a change can be attributed to a deploy.
  * Everything with impressions but no clicks, which usually means we rank but the snippet is not
    answering the question.

Setup is owner-only and takes about two minutes: Bing Webmaster Tools -> Settings -> API Access ->
generate an API key, then set BING_WEBMASTER_API_KEY. Without it this prints what to do and exits
zero, so it never breaks a build.

    python bing_rank_report.py [--site https://www.pdufa.bio] [--json]
"""
import argparse, datetime as dt, json, os, re, sys, urllib.error, urllib.parse, urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(HERE, "_bing_rank_history.json")
# THE AUG 31 RETIREMENT BANNER DOES NOT APPLY TO THIS ENDPOINT. BWT displays "Legacy SOAP and POX
# APIs will be retired on August 31, 2026" and a red-team audit flagged this file as dated
# breakage. Checked against Microsoft's own protocol table
# (learn.microsoft.com/bingwebmaster/api-protocols): SOAP and POX retire; JSON/HTTP -- this exact
# ssl.bing.com/webmaster/api.svc/json/METHOD format -- is the SUPPORTED protocol they migrate you
# to, same key, same quotas. No migration needed here; do not "fix" this on the strength of the
# banner alone.
BASE = "https://ssl.bing.com/webmaster/api.svc/json"
# Trailing slash is REQUIRED and is not cosmetic. Bing matches siteUrl against the verified
# property string exactly: "https://www.pdufa.bio" returns an empty result set with HTTP 200 and no
# error, which is indistinguishable from "no data yet". The property registered in Webmaster Tools
# is "https://www.pdufa.bio/", confirmed via GetUserSites.
SITE = "https://www.pdufa.bio/"


def call(method, key, site, timeout=45):
    url = f"{BASE}/{method}?" + urllib.parse.urlencode({"apikey": key, "siteUrl": site})
    req = urllib.request.Request(url, headers={"User-Agent": "pdufa.bio/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace")).get("d")


def wcf_date(v):
    """These endpoints return .NET epoch strings like /Date(1754524800000)/."""
    m = re.search(r"/Date\((-?\d+)", str(v or ""))
    if not m:
        return str(v or "")
    return dt.datetime.fromtimestamp(int(m.group(1)) / 1000, dt.timezone.utc).strftime("%Y-%m-%d")


def load_history():
    try:
        return json.load(open(HISTORY, encoding="utf-8"))
    except Exception:
        return {"snapshots": []}


def agg(rows):
    """Sum rows per query: impressions and clicks add up, position is impression-weighted."""
    out = {}
    for r in rows:
        o = out.setdefault(r["query"], {"query": r["query"], "impressions": 0, "clicks": 0, "_pw": 0.0})
        o["impressions"] += r["impressions"]
        o["clicks"] += r["clicks"]
        o["_pw"] += r["position"] * r["impressions"]
    for o in out.values():
        o["position"] = round(o["_pw"] / o["impressions"], 1) if o["impressions"] else 0.0
        del o["_pw"]
    return out


TRACKED = ["pdufa calendar", "pdufa calendar 2026", "pdufa", "pdufa date", "pdufa dates", "what is a pdufa date",
           "fda calendar 2026", "fda calendar", "fda approval decision biotech", "upcoming pdufa dates"]


def report(rows, out=print):
    dates = sorted({r["date"] for r in rows if r["date"]})
    last = dates[-1] if dates else None
    prev = dates[-2] if len(dates) > 1 else None
    allq = agg(rows)
    lastq = agg([r for r in rows if r["date"] == last])
    prevq = agg([r for r in rows if r["date"] == prev])

    tot_i = sum(r["impressions"] for r in rows)
    tot_c = sum(r["clicks"] for r in rows)
    span = f"{dates[0]} to {last}" if dates else "no dates"
    out(f"Bing: {len(allq)} distinct queries, {tot_i:,} impressions, {tot_c:,} clicks, weeks {span} "
        f"({len(dates)} date buckets as Bing returns them)")

    out("\nTOTALS BY DATE BUCKET (most recent last)")
    for d in dates[-8:]:
        wk = [r for r in rows if r["date"] == d]
        out(f"  {d}  {sum(r['impressions'] for r in wk):>7,} impr  {sum(r['clicks'] for r in wk):>6,} clicks  "
            f"{len({r['query'] for r in wk}):>5} queries")

    def move(q):
        if q not in prevq or q not in lastq:
            return "  new" if q in lastq else "    -"
        d = prevq[q]["position"] - lastq[q]["position"]          # positive = moved up the page
        return "   ==" if abs(d) < 0.1 else f"{d:+5.1f}"

    out(f"\nTRACKED QUERIES (latest bucket {last} vs {prev}; all buckets summed on the right)")
    out(f"  {'query':<32} {'pos':>5} {'move':>5} {'impr':>6} {'clk':>4} | {'pos':>5} {'impr':>7} {'clk':>5}")
    for q in TRACKED:
        l, t = lastq.get(q), allq.get(q)
        if not t:
            out(f"  {q:<32} {'-':>5} {'':>5} {'':>6} {'':>4} |   (no impressions in the pull)")
            continue
        lp = f"{l['position']:>5}" if l else f"{'-':>5}"
        li = f"{l['impressions']:>6,}" if l else f"{0:>6}"
        lc = f"{l['clicks']:>4,}" if l else f"{0:>4}"
        out(f"  {q:<32} {lp} {move(q):>5} {li} {lc} | {t['position']:>5} {t['impressions']:>7,} {t['clicks']:>5,}")

    ranked = sorted(allq.values(), key=lambda o: -o["impressions"])
    strike = [o for o in ranked if 1.5 <= o["position"] <= 10][:20]
    if strike:
        out("\nSTRIKING DISTANCE (all weeks, positions 2-10; a page edit can win these)")
        out(f"  {'pos':>5} {'move':>5} {'impr':>7} {'clicks':>7}  query")
        for o in strike:
            out(f"  {o['position']:>5} {move(o['query']):>5} {o['impressions']:>7,} {o['clicks']:>7,}  {o['query']}")

    top = [o for o in ranked if o["position"] < 1.5][:10]
    if top:
        out("\nALREADY #1 (all weeks)")
        for o in top:
            out(f"  {o['position']:>5} {o['impressions']:>7,} impr  {o['query']}")

    dead = [o for o in ranked if o["impressions"] >= 25 and o["clicks"] == 0][:12]
    if dead:
        out("\nIMPRESSIONS BUT NO CLICKS (all weeks; we rank, the snippet is not answering)")
        for o in dead:
            out(f"  pos {o['position']:>5} {o['impressions']:>7,} impr  {o['query']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--json", action="store_true", help="print the snapshot as JSON")
    a = ap.parse_args()

    key = os.environ.get("BING_WEBMASTER_API_KEY", "").strip()
    if not key:
        print("Bing Webmaster API: NOT CONFIGURED.")
        print("  We rank #3 on Bing and currently measure only Google, so every Bing gain is")
        print("  invisible to us. To fix, once: Bing Webmaster Tools -> Settings -> API Access ->")
        print("  generate an API key, then set BING_WEBMASTER_API_KEY (repo secret for CI).")
        print("  Exiting 0 so this never blocks a build.")
        return 0

    try:
        queries = call("GetQueryStats", key, a.site) or []
    except urllib.error.HTTPError as e:
        hint = {401: "key rejected", 403: "key lacks access to this site",
                400: "siteUrl must match the property exactly, including https:// and www"}
        print(f"  Bing API: HTTP {e.code} ({hint.get(e.code, e.reason)}). No data pulled.")
        return 0
    except Exception as e:
        print(f"  Bing API unreachable ({type(e).__name__}). No data pulled.")
        return 0

    if not queries:
        # Empty is ambiguous and the two causes need opposite responses, so ask which it is.
        # GetUserSites returns the properties this key can actually see. If ours is not among them,
        # the siteUrl string is wrong (http vs https, www vs apex, trailing slash) and no amount of
        # waiting will fix it. If it IS among them, there is simply no data yet: Bing typically
        # needs a day or two after verification before query stats appear.
        try:
            sites = call("GetUserSites", key, a.site) or []
            urls = [s.get("Url") for s in sites if s.get("Url")]
        except Exception:
            urls = None

        print("  Bing returned 0 queries.")
        if urls is None:
            print("    Could not list verified sites, so the cause is undetermined.")
        elif not urls:
            print("    This key sees NO verified properties. Finish site verification first.")
        elif a.site in urls:
            print(f"    {a.site} IS verified, so this is simply no data yet. Bing usually needs a")
            print( "    day or two after verification before query stats appear. Nothing to fix;")
            print( "    the next scheduled run will pick them up.")
        else:
            print(f"    {a.site} is NOT among the verified properties, so the siteUrl does not")
            print( "    match and stats will always come back empty. Verified properties are:")
            for u in urls:
                print(f"      {u}")
            print( "    Re-run with --site set to one of those exactly.")
        return 0

    rows = []
    for q in queries:
        rows.append({
            "query": q.get("Query"),
            "impressions": int(q.get("Impressions") or 0),
            "clicks": int(q.get("Clicks") or 0),
            # AvgImpressionPosition is the ranking figure; AvgClickPosition only counts positions
            # that were actually clicked, which flatters us and is not what we want to track.
            "position": round(float(q.get("AvgImpressionPosition") or 0), 1),
            "date": wcf_date(q.get("Date")),
        })
    rows.sort(key=lambda r: -r["impressions"])

    # 2026-12-15 (search plan C): GetQueryStats returns one row per query PER WEEK, so the old report listed
    # "pdufa" sixteen times and ranked weeks, not queries. And the history file is written after the rebuild's
    # commit step, so it never reached the repo and every CI run said "(first snapshot)". Both fixed here without
    # needing saved state: queries are summed across weeks, and movement is the latest week against the week before,
    # both read from the same pull.
    hist = load_history()
    today = dt.date.today().isoformat()
    hist["snapshots"] = [s for s in hist["snapshots"] if s.get("date") != today]
    hist["snapshots"].append({"date": today, "site": a.site, "rows": rows})
    hist["snapshots"] = hist["snapshots"][-30:]
    try:
        json.dump(hist, open(HISTORY, "w", encoding="utf-8"), indent=1)
    except Exception:
        pass

    if a.json:
        print(json.dumps(rows, indent=1)); return 0

    report(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())

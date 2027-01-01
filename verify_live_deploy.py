"""Post-deploy verifier: audits the LIVE site the way the auditor does (2026-09-08 ORDER 1).

For each graded URL, N fetches spaced S seconds apart with Cache-Control: no-cache, and asserts:
  * body md5 == ETag (Vercel's ETag is the body md5; a mismatch is the stale-body window seen
    on 2026-09-07 when the CDN served a 40-hour-old body under the new build's headers);
  * bodies are byte-identical across passes (no flip-flop between two builds);
  * /build-info.json `built` is not older than --min-built (ISO), if given;
  * /api/v1/events meta.as_of == Eastern date now (T-1 rule: a build is never dated tomorrow);
  * /calendar lede sums: ahead + decided + awaiting + (est.) rows + withdrawn rows == total.

Exit 0 only if every check passes on every pass. Prints one line per fetch so the output can be
pasted verbatim into a builder ack.

Usage:  python verify_live_deploy.py [--passes 3] [--gap 45] [--min-built 2026-09-08T16:00:00+00:00]
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

BASE = "https://www.pdufa.bio"
PAGES = ["/calendar", "/fda-this-month", "/api/v1/events?limit=5",
         "/pdufa/SRRK-apitegromab", "/pdufa/NRXP", "/build-info.json"]
EASTERN = ZoneInfo("America/New_York")


def stable_digest(path, body):
    """md5 of the body without the fields a function writes per request.

    2026-10-17: /build-info.json carries served_at (api/build-info.mjs), so any edge MISS returned a new body.
    2026-12-02: /api/v1/* JSON carries meta.request_id, a fresh random id per request (api/v1/_lib.mjs). Run 669
    (2026-12-01 13:33Z) failed "BODY CHANGED on the last pass" on /api/v1/events?limit=5: passes 1 and 3 were edge
    MISSes, so each got a new request_id, though the data, as_of and data_built_at were the same build. meta.quota_state
    can also flip per request (a metering timeout reads "unmetered") and says nothing about the build. Only these
    per-request fields are dropped; every other byte still has to hold across passes."""
    bare = path.split("?")[0]
    drop_top = ("served_at",) if bare.endswith("build-info.json") else ()
    drop_meta = ("request_id", "quota_state") if bare.startswith("/api/") else ()
    if not (drop_top or drop_meta):
        return hashlib.md5(body).hexdigest()
    try:
        j = json.loads(body)
    except Exception:  # noqa: BLE001  (CSV or non-JSON: compare the raw bytes)
        return hashlib.md5(body).hexdigest()
    if isinstance(j, dict):
        for k in drop_top:
            j.pop(k, None)
        if isinstance(j.get("meta"), dict):
            for k in drop_meta:
                j["meta"].pop(k, None)
    return hashlib.md5(json.dumps(j, sort_keys=True).encode()).hexdigest()


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={
        "Cache-Control": "no-cache", "Pragma": "no-cache",
        "User-Agent": "pdufa.bio-verify/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        return body, {k.lower(): v for k, v in r.headers.items()}


HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATEMOD = re.compile(r'"dateModified"\s*:\s*"([^"]{10,32})"')


def repo_date(path):
    """The dateModified in THIS checkout's copy of `path`, or '' when there is no such file.

    This is the reference the live body is graded against: after a deploy, the served page
    must equal the file that was deployed. Only static page paths resolve; /api/* and
    /build-info.json are generated at build time and have no comparable file here."""
    p = path.split("?")[0].strip("/")
    f = os.path.join(SITE, p, "index.html") if p else os.path.join(SITE, "index.html")
    if not os.path.isfile(f):
        return ""
    try:
        m = DATEMOD.search(io.open(f, encoding="utf-8", errors="replace").read())
    except Exception:
        return ""
    return m.group(1)[:10] if m else ""


class _NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        return None


def check_fold_redirects():
    """2026-11-20: every folded stage-named drug page (_drug_slug_folds.json) must 301/308 LIVE to its drug.
    build_drug_pages.py rewrites all /drug/ redirects each run and once dropped these 26, leaving 404s."""
    fp = os.path.join(HERE, "_drug_slug_folds.json")
    if not os.path.exists(fp):
        return []
    folds = json.load(io.open(fp, encoding="utf-8")).get("folds", {})
    drug = os.path.join(SITE, "drug")
    opener = urllib.request.build_opener(_NoFollow)
    out, n = [], 0
    for old, new in sorted(folds.items()):
        if not os.path.isdir(os.path.join(drug, new)) or os.path.isdir(os.path.join(drug, old)):
            continue
        n += 1
        code, loc = None, ""
        try:
            opener.open(urllib.request.Request(BASE + "/drug/" + old, headers={
                "User-Agent": "pdufa.bio-verify/1.0"}), timeout=30)
            code = 200
        except urllib.error.HTTPError as e:
            code, loc = e.code, e.headers.get("location", "")
        except Exception as e:  # noqa: BLE001
            out.append(f"/drug/{old}: fetch error {e}")
            continue
        if code not in (301, 308) or not loc.rstrip("/").endswith("/drug/" + new):
            out.append(f"/drug/{old}: HTTP {code} {loc!r}, expected a permanent redirect to /drug/{new}")
    print(f"fold redirects: {n - len(out)} of {n} live")
    return out


# WHY THIS IS A FLAG AND NOT AUTOMATIC (2026-09-09, caught before it shipped):
# The first version inferred "the deployed tree is this checkout" by comparing /build-info.json's
# `commit` with local HEAD. That is wrong. CI stamps build-info with the commit it BUILT FROM,
# then regenerates data on top and deploys the result -- so the SHA can match while the files
# differ, and the check reported /calendar "live 09-09 vs deployed 09-08" on a perfectly healthy
# site. The comparison is only sound where the working tree IS the deployed artifact, which is
# the CI runner immediately after its own push. So CI opts in explicitly; a dev box never does.
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--gap", type=int, default=45)
    ap.add_argument("--min-built", default=None)
    ap.add_argument("--expect-commit", default=None,
                    help="comma list of short SHAs the live build-info commit_at_build may name "
                         "(CI: the pushed commit and its parent, since the stamp is taken before "
                         "the CI commit)")
    ap.add_argument("--compare-repo", action="store_true",
                    help="Grade each live page's dateModified against this checkout's copy. "
                         "ONLY valid where the working tree is the deployed artifact (the CI "
                         "runner right after its own push); see the note above.")
    a = ap.parse_args()

    fails = []
    first = {}
    changes = {}
    today_et = dt.datetime.now(EASTERN).date().isoformat()
    for p in range(a.passes):
        stamp = dt.datetime.now(EASTERN).strftime("%H:%M:%S ET")
        # LIVE vs REPO, per pass. Auditor 09-08e asks which of two things produced the stale
        # bodies: (1) the production alias still pointed at an older deployment -- then EVERY
        # url is old together and it is promotion timing, not caching; or (2) the edge served
        # one url's old body while others were new -- a routing/cache fault a purge might fix.
        #
        # RETRACTED FIRST ATTEMPT (2026-09-09, before it ever ran in CI): I compared the urls'
        # dateModified values to each other and flagged disagreement. That is wrong and would
        # have failed every healthy run. dateModified is deliberately each page's CONTENT-change
        # date (build_date_modified.py, which refuses to emit build time), so /calendar at
        # 09-08 and /pdufa/SRRK-apitegromab at 09-06 is correct by construction. Verified: the
        # local file on disk carries the same 09-06 the edge served.
        #
        # The sound reference is the repo itself. After a deploy the served page must equal the
        # file we deployed, so compare each live page's dateModified with the same file's
        # dateModified in this checkout -- and only when the live build names this tree, which
        # is the case in CI right after the push and rarely the case on a dev box.
        vintage, live_commit = {}, ""
        for path in PAGES:
            try:
                body, h = fetch(path)
            except Exception as e:  # noqa: BLE001
                fails.append(f"{path}: fetch error {e}")
                print(f"[{stamp}] {path}: FETCH ERROR {e}")
                continue
            md5 = hashlib.md5(body).hexdigest()
            etag = (h.get("etag") or "").replace("W/", "").strip('"')
            cache = h.get("x-vercel-cache", "?")
            # Static files: Vercel's ETag is the body md5. /api/* is a function response whose
            # ETag is not a body hash (observed 2026-09-08: "d43bc993bfc..." vs md5 a2940748ce89),
            # so only body stability across passes is asserted there.
            static = not path.startswith("/api/")
            ok_etag = (etag == md5) if (etag and static) else True
            # 2026-10-17: /build-info.json is computed per request (api/build-info.mjs) and carries served_at, so
            # any edge cache MISS returns a new body. Run 39043463353 failed "body differs from pass 1" on a
            # deploy that was correct (commit and built identical on all three passes). Stability is asserted
            # on the body without its per-request field; every other field must still match.
            stable = stable_digest(path, body)
            same = first.setdefault(path, stable) == stable
            note = []
            # Audit 2026-09-10 item 2. The reported /calendar-vs-/calendar/ split turned out
            # to be our service worker in the auditor's browser, not the deployment -- but the
            # server-side version of that fault (a leftover flat file shadowing a directory
            # index) is real, cheap to check, and would look identical from outside. One extra
            # fetch per static page: the two forms must be the same bytes.
            if static and not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
                try:
                    alt_body, _ = fetch(path + "/")
                    alt = hashlib.md5(alt_body).hexdigest()
                    if alt != md5:
                        note.append("SLASH FORM DIFFERS")
                        fails.append(f"{path} pass{p+1}: '{path}' md5 {md5[:12]} != "
                                     f"'{path}/' md5 {alt[:12]} -- one URL is serving a "
                                     f"different artifact than the other")
                except Exception as e:  # noqa: BLE001
                    note.append(f"slash-form fetch error {e}")
            if not ok_etag:
                note.append(f"ETAG MISMATCH etag={etag[:12]}")
                fails.append(f"{path} pass{p+1}: md5 {md5[:12]} != etag {etag[:12]}")
            if not same:
                # 2026-10-19: run 39287871245 failed here on /api/v1/events?limit=5: pass 1 (MISS) and pass 2
                # (MISS, 32 s later) returned different bodies, then pass 3 equalled pass 2. The deployment of the
                # commit this job had just pushed went live between the two passes (build-info age reset to 0 on
                # pass 2), so pass 1 read the outgoing build. One transition that then HOLDS is a deploy landing,
                # not an unstable edge. So: one change re-baselines and must hold for every later pass; a second
                # change (flip-flop) or a change on the LAST pass (convergence unverified) still fails.
                changes[path] = changes.get(path, 0) + 1
                if changes[path] > 1:
                    note.append("BODY CHANGED AGAIN (flip-flop)")
                    fails.append(f"{path} pass{p+1}: body changed a second time; the edge is alternating builds")
                elif p == a.passes - 1:
                    note.append("BODY CHANGED on the last pass")
                    fails.append(f"{path} pass{p+1}: body differs from the earlier passes and no later pass "
                                 f"confirms it held")
                else:
                    note.append(f"BODY CHANGED vs pass {p} (re-baselined; must hold from here)")
                    first[path] = stable
            text = body.decode("utf-8", "replace")
            dm = DATEMOD.search(text)
            if dm:
                vintage[path] = dm.group(1)[:10]
            if path == "/build-info.json":
                info = json.loads(text)
                built, live_commit = info.get("built", ""), str(info.get("commit", ""))
                note.append(f"built={built}")
                # Audit 09-15 section 5: the stamp must name the build that produced the served
                # bytes, and the edge must agree with itself. Record what a second client sees.
                note.append(f"last-modified={h.get('last-modified', '?')} age={h.get('age', '?')} "
                            f"edge={str(h.get('x-vercel-id', '?')).split('::')[0]}")
                if a.expect_commit:
                    want = {c.strip() for c in a.expect_commit.split(",") if c.strip()}
                    cab = str(info.get("commit_at_build") or live_commit)
                    if cab not in want:
                        fails.append(f"build-info commit_at_build {cab} is not the pushed build "
                                     f"({sorted(want)}); the edge is serving a stale stamp")
                        note.append("STALE STAMP")
                if a.min_built and built < a.min_built:
                    fails.append(f"build-info built {built} < {a.min_built}")
                    note.append("OLDER THAN MIN")
            elif path.startswith("/api/v1/events"):
                meta = json.loads(text).get("meta", {})
                note.append(f"as_of={meta.get('as_of')}")
                if meta.get("as_of") != today_et:
                    fails.append(f"api as_of {meta.get('as_of')} != Eastern today {today_et}")
                    note.append("AS_OF NOT TODAY")
            elif path == "/calendar":
                # THREE buckets, not two (fixed 2026-09-14). This asserted ahead + decided ==
                # total and failed the run the first day the third bucket was non-zero: TLX's
                # goal date passed on 2026-09-11 with no decision disclosed, so the lede
                # correctly read "96 ... 42 are still ahead, and 53 have been decided ... 1
                # passed its target date without a published decision" and this check called
                # 42+53!=96 a defect. build_hub_lede has always been able to emit that third
                # sentence; the verifier simply never knew about it. A row waiting on the FDA
                # past its goal date is neither ahead nor decided, and the page is right to say
                # so -- so count it.
                # 2026-11-10 (audit 11-09 item 3): the lede now opens forward-first, "{ahead} FDA PDUFA goal dates
                # are still ahead in {year}, ... This page lists {tot} FDA decision dates ... {dec} of them have been
                # decided". Both forms are read; the sum rule is unchanged.
                m = re.search(r"(\d+) FDA decision dates.*?(\d+) are still ahead, and (\d+) "
                              r"have been decided", text, re.S)
                # 2026-12-30: at year end the lede opens "No FDA PDUFA goal date is still ahead in 2026; 70 are already
                # set for 2027 ..." (build_hub_lede's year-end sentence); "No" is 0 ahead and the sum rule still holds.
                m2 = re.search(r"(\d+|No) FDA PDUFA goal dates? (?:are|is) still ahead in \d{4}.*?This page lists (\d+) "
                               r"FDA decision dates.*?(\d+) of them have been decided", text, re.S)
                if m2:
                    ahead, tot, dec = (0 if x == "No" else int(x) for x in m2.groups())
                if m or m2:
                    if m:
                        tot, ahead, dec = (int(x) for x in m.groups())
                    aw = re.search(r"(\d+) (?:passed its|have passed their) target date "
                                   r"without a published decision", text)
                    awaiting = int(aw.group(1)) if aw else 0
                    # 2026-11-18 (design change 8): a fourth bucket. A row marked (est.) gives an estimated quarter
                    # with no source, so the lede no longer counts it as "still ahead" and says so in its own words
                    # ("except 2 rows marked (est.), which give an estimated quarter ... not counted among the goal
                    # dates still ahead"). Run 44407202365 failed here on 16+88+1!=107 because this check did not
                    # know that sentence; the page was right, 16+88+1+2 = 107.
                    es = re.search(r"except (\d+) rows? marked \(est\.\)", text)
                    est = int(es.group(1)) if es else 0
                    # 2027-01-01: a fifth bucket. build_hub_lede now names a row withdrawn by its sponsor in its own
                    # sentence ("1 was withdrawn by its sponsor before a decision.") instead of counting it as past
                    # its target date. Runs 53129145384 and 53142103290 failed here on 0+131+1!=133; the page was
                    # right, 0+131+1+1 = 133.
                    wd = re.search(r"(\d+) (?:was|were) withdrawn by (?:its sponsor|their sponsors) before a decision", text)
                    withdrawn = int(wd.group(1)) if wd else 0
                    note.append(f"lede {tot}={ahead}+{dec}"
                                + (f"+{awaiting}aw" if awaiting else "")
                                + (f"+{est}est" if est else "")
                                + (f"+{withdrawn}wd" if withdrawn else ""))
                    if ahead + dec + awaiting + est + withdrawn != tot:
                        fails.append(f"calendar lede {ahead}+{dec}"
                                     + (f"+{awaiting}" if awaiting else "")
                                     + (f"+{est}est" if est else "")
                                     + (f"+{withdrawn}wd" if withdrawn else "") + f"!={tot}")
                else:
                    fails.append("calendar lede not found")
                    note.append("LEDE MISSING")
            print(f"[{stamp}] {path}: md5={md5[:12]} etag={'ok' if ok_etag else 'BAD'} "
                  f"cache={cache} {' '.join(note)}")
        # The 09-08e discriminator, printed every pass so a stale body is diagnosed the moment
        # it is caught rather than argued about afterwards.
        checkable = {k: v for k, v in vintage.items() if repo_date(k)}
        if not a.compare_repo:
            print(f"[{stamp}] live-vs-repo comparison off (--compare-repo not set; live build "
                  f"{live_commit or '?'}), not credited")
        elif checkable:
            stale = {k: (v, repo_date(k)) for k, v in checkable.items() if repo_date(k) != v}
            if stale:
                spread = ", ".join(f"{k}: live {v[0]} vs deployed {v[1]}"
                                   for k, v in sorted(stale.items()))
                print(f"[{stamp}] STALE BODY vs the tree this build deployed: {spread}")
                if len(stale) < len(checkable):
                    print(f"[{stamp}]   -> {len(stale)} of {len(checkable)} stale. Some but not "
                          f"all means the alias is NOT lagging on an older deployment (that "
                          f"would make every url stale together): routing or cache. Purge and "
                          f"re-fetch; if it clears, the 09-07 finding is a caching fault.")
                else:
                    print(f"[{stamp}]   -> EVERY url stale: the alias is still serving an "
                          f"older deployment. Promotion timing, not caching; a purge will "
                          f"not help and the wait loop above ended too early.")
                fails.append(f"pass{p+1}: stale vs deployed tree: {spread}")
            else:
                print(f"[{stamp}] live matches the deployed tree on {len(checkable)} url(s)")
        if p < a.passes - 1:
            time.sleep(a.gap)
    fails += check_fold_redirects()
    print("RESULT:", "PASS" if not fails else "FAIL")
    for f in fails:
        print("  " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

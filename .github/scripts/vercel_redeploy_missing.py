# -*- coding: utf-8 -*-
"""Ask Vercel for the git deployment its webhook missed (2026-12-01: refresh 8ea989962 never reached Vercel).

Usage: python .github/scripts/vercel_redeploy_missing.py <full commit sha>
Env:   VERCEL_TOKEN, VERCEL_ORG_ID (team id), VERCEL_PROJECT_ID

1. If Vercel already has a deployment for this sha (building, queued or ready), do nothing: it is on its way.
2. Otherwise create one from the same GitHub commit (repo rockyshoals-lgtm/pdufa-bio, ref main), target production --
   exactly what the git integration would have built. Exit 0 when a deployment exists or was created, 1 otherwise.
Never prints the token.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.vercel.com"
PROJECT_NAME = "pdufa-bio-staging"


def call(method, path, body=None):
    tok = os.environ["VERCEL_TOKEN"]
    q = urllib.parse.urlencode({"teamId": os.environ["VERCEL_ORG_ID"]})
    req = urllib.request.Request(f"{API}{path}{'&' if '?' in path else '?'}{q}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    sha = sys.argv[1]
    pid = os.environ["VERCEL_PROJECT_ID"]
    try:
        have = call("GET", f"/v7/deployments?projectId={pid}&sha={sha}&target=production&limit=5").get("deployments", [])
    except urllib.error.HTTPError as e:
        print(f"::warning::Vercel deployment lookup failed: HTTP {e.code}")
        return 1
    # check the sha ourselves: if the API ignored the filter, the newest deployments would read as "already there"
    live = [d for d in have if sha in ((d.get("meta") or {}).get("githubCommitSha"), (d.get("gitSource") or {}).get("sha"))
            and d.get("state") not in ("ERROR", "CANCELED", "DELETED")]
    if live:
        print(f"Vercel already has {len(live)} deployment(s) for {sha[:9]} ({live[0].get('state')}); waiting for it")
        return 0
    # never roll production back: if main has moved on, the newer commit's own deployment is the one to keep
    try:
        head = subprocess.run(["git", "ls-remote", "origin", "refs/heads/main"], capture_output=True, text=True,
                              timeout=60).stdout.split()[:1]
    except Exception:
        head = []
    if head != [sha]:
        print(f"::warning::main is at {(head or ['?'])[0][:9]}, not {sha[:9]}; not re-requesting an older commit")
        return 1
    body = {"name": PROJECT_NAME, "project": pid, "target": "production",
            "gitSource": {"type": "github", "org": "rockyshoals-lgtm", "repo": "pdufa-bio", "ref": "main", "sha": sha}}
    try:
        d = call("POST", "/v13/deployments?skipAutoDetectionConfirmation=1", body)
    except urllib.error.HTTPError as e:
        print(f"::warning::Vercel redeploy request failed: HTTP {e.code} {e.read()[:300]!r}")
        return 1
    print(f"::warning::Vercel had no deployment for {sha[:9]} (webhook missed); requested {d.get('id')} ({d.get('readyState')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

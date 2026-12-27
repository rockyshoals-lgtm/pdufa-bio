"""Vercel's ignored build step (pdufa_site_src/vercel.json "ignoreCommand"), added 2026-12-27 to cut build spend
(David: "Yes, do both", fewer builds). Exit 0 = Vercel skips the build, exit 1 = it builds.

Rules, each checked below by running the command under sh:
- production builds by default (a missing or unknown VERCEL_ENV builds too, so a settings change can never stop the live site);
- a production commit whose message carries [deploy-via-rebuild] is skipped: the merger dispatches the rebuild, whose
  own commit deploys the same pages a few minutes later, so the merge commit doesn't build twice;
- a preview (any branch but main) is skipped unless its commit message carries [preview].
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMD = json.load(open(os.path.join(ROOT, "pdufa_site_src", "vercel.json")))["ignoreCommand"]

CASES = [
    # (VERCEL_ENV, commit message, expected exit code, why)
    ("production", "chore: daily data refresh 2026-12-27", 1, "refresh commit builds"),
    ("production", "OMW: five readouts (#1000)", 1, "plain merge builds"),
    ("production", "OMW batch: 999-1003 [deploy-via-rebuild]", 0, "merge with a rebuild to follow skips"),
    (None, "anything", 1, "no VERCEL_ENV builds"),
    ("", "anything", 1, "empty VERCEL_ENV builds"),
    ("development", "anything", 1, "unknown env builds"),
    ("preview", "Readouts: five rows", 0, "preview skipped by default"),
    ("preview", "Readouts: five rows [preview]", 1, "preview asked for builds"),
    ("preview", "", 0, "preview with empty message skipped"),
]


def run(env_name, msg, cmd):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    if env_name is not None:
        env["VERCEL_ENV"] = env_name
    env["VERCEL_GIT_COMMIT_MESSAGE"] = msg
    return subprocess.run(["sh", "-c", cmd], env=env).returncode


def main():
    bad = []
    # PLANT_IGNORE=1 swaps in a command that skips every build: the guard must then fail (proves it bites).
    cmd = "exit 0" if os.environ.get("PLANT_IGNORE") else CMD
    if len(cmd) > 256:
        bad.append(f"ignoreCommand is {len(cmd)} chars; Vercel allows 256")
    for env_name, msg, want, why in CASES:
        got = run(env_name, msg, cmd)
        if got != want:
            bad.append(f"{why}: VERCEL_ENV={env_name!r} msg={msg!r} exit {got}, want {want}")
    if bad:
        print("FAIL test_vercel_ignore_step:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print(f"ok test_vercel_ignore_step: {len(CASES)} cases")


if __name__ == "__main__":
    main()

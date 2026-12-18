# -*- coding: utf-8 -*-
"""test_search_weekly_report.py -- the weekly search report must add up, and must never print a key.

Runs search_weekly_report.py --self-test offline: Google and Bing figures from fixed inputs, goal
progress, week-over-week movers, striking distance, a plain note when a source cannot be read, and
a check that an API key in an error message is replaced before it can reach the (public) issue.

    python tests/test_search_weekly_report.py
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    env = dict(os.environ)
    env.pop("GSC_SERVICE_ACCOUNT_JSON", None)
    env.pop("BING_WEBMASTER_API_KEY", None)
    r = subprocess.run([sys.executable, os.path.join(HERE, "search_weekly_report.py"), "--self-test"],
                       cwd=HERE, env=env, capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip())
    if r.returncode != 0 or not r.stdout.startswith("OK"):
        print("FAIL -- search_weekly_report self-test")
        sys.exit(1)
    print("PASS -- weekly search report self-test")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""CI guard: public email alert pages follow alerts_launch.json (2026-12-22, build_alerts_pages.py).

Closed (the default): no /alerts or /terms page this script wrote, and no page links to /alerts, so the site never
invites a sign-up that cannot work. Open: /alerts and /terms exist and name the operator, postal address, state and
contact address from the config with no bracketed placeholder left, /privacy carries the alerts section, and every
Follow strip offers the email link.

    python tests/test_alerts_pages.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_alerts_pages as A  # noqa: E402

SITE = A.SITE


def read(p):
    return io.open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def main():
    fails = []
    c = A.config()
    pages = {s: os.path.join(SITE, s, "index.html") for s in A.PAGES}
    if not A.is_open(c):
        for s, p in pages.items():
            if A.MARK in read(p):
                fails.append(f"/{s}: alerts are closed but the page is still there")
        for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
            if p in pages.values():
                continue
            if re.search(r'href="(?:https://www\.pdufa\.bio)?/alerts[?/"]', read(p)):
                fails.append("/" + os.path.relpath(p, SITE).replace("\\", "/") + ": links to /alerts while alerts are closed")
                break
        if "If you sign up for email alerts" in read(os.path.join(SITE, "privacy", "index.html")):
            fails.append("/privacy: describes email alerts while they are closed")
    else:
        want = [A.e(c[k]) for k in ("operator_legal_name", "contact_email", "postal_address")]
        for s, p in pages.items():
            doc = read(p)
            if A.MARK not in doc:
                fails.append(f"/{s}: missing")
                continue
            for w in want:
                if w not in doc:
                    fails.append(f"/{s}: does not name {w[:30]}")
            if re.search(r"\[[A-Z][A-Z ,]+\]", re.sub(r"<script.*?</script>", "", doc, flags=re.S)):
                fails.append(f"/{s}: a bracketed placeholder is left")
        if A.e(c["state"]) not in read(pages["terms"]):
            fails.append("/terms: does not name the governing state")
        if "If you sign up for email alerts" not in read(os.path.join(SITE, "privacy", "index.html")):
            fails.append("/privacy: no email alerts section")
        if not any('href="/alerts?t=' in read(h) for h in glob.glob(os.path.join(SITE, "ticker", "*", "index.html"))):
            fails.append("no /ticker hub offers the email link")
    if fails:
        print("ALERT PAGES: FAIL")
        print("  fix: python build_alerts_pages.py && python inject_analytics.py && python build_follow.py")
        for f in fails[:30]:
            print("  -", f)
        return 1
    print(f"alert pages: OK ({'open' if A.is_open(c) else 'closed'})")
    return 0


def test_alerts_pages():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())

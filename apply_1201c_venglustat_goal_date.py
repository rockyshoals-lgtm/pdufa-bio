# -*- coding: utf-8 -*-
"""apply_1201c_venglustat_goal_date.py -- Infilbray (venglustat) had a disclosed PDUFA goal date; our pages said none.

The /fda-decision/SNY-2026-11-18 page, its FAQ and /drug/venglustat said "We hold no publicly disclosed PDUFA goal
date for this application". Sanofi's own release of May 28, 2026 ("Sanofi's venglustat accepted for priority review
in the US to treat type 3 Gaucher disease", sanofi.com) states: "The target action date for the FDA decision is
November 25, 2026." The FDA approved Infilbray on November 18, 2026 (FDA news release of that day), seven days before
it. Found 2026-11-30 ET while rechecking the venglustat LEAP Phase 2 readout row; read on sanofi.com by two passes.

Fixes the sentence everywhere it is stored (manual drug row, decision spec, extra FAQ, the committed decision page
HTML) and appends a /corrections entry. Idempotent. Facts only, not investment advice.

    python apply_1201c_venglustat_goal_date.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAN = "https://www.sanofi.com/en/media-room/press-releases/2026/2026-05-28-05-00-00-3302498"
QUOTE = "The target action date for the FDA decision is November 25, 2026."
A = 'rel="noopener" style="color:#e3ba5e"'

OLD_NOTE = ("We hold no publicly disclosed PDUFA goal date for this application, so it was never a dated event on our "
            "calendar.")
NEW_NOTE_TXT = ("Sanofi had disclosed a target action date of November 25, 2026 (release of May 28, 2026); the FDA "
                "approved it seven days before that date. That goal date was not on our calendar before the decision.")
NEW_NOTE_HTML = (f'Sanofi had disclosed a target action date of November 25, 2026 (<a href="{SAN}" {A}>Sanofi, May 28, '
                 f'2026</a>); the FDA approved it seven days before that date. That goal date was not on our calendar '
                 f'before the decision.')
OLD_FAQ = ("We hold no publicly disclosed goal date for it, so it was not a dated event on our calendar. The FDA's "
           "release says the application had Priority Review and Orphan Drug designation.")
NEW_FAQ = ("Yes. Sanofi's release of May 28, 2026 states: “" + QUOTE + "” The FDA approved Infilbray on "
           "November 18, 2026, seven days before that date. The application had Priority Review and Orphan Drug "
           "designation. That goal date was not on our calendar before the decision.")
PAGE = os.path.join(HERE, "pdufa_site_src", "fda-decision", "SNY-2026-11-18", "index.html")
CORR = {
    "date": "2026-12-01",
    "page": "/fda-decision/SNY-2026-11-18",
    "was": ("The Infilbray (venglustat) approval page, its FAQ and the venglustat drug page said no PDUFA goal date had "
            "been publicly disclosed for the application."),
    "now": ("Sanofi disclosed a target action date of November 25, 2026 on May 28, 2026. The pages now say so, and that "
            "the FDA approved Infilbray on November 18, 2026, seven days before it."),
    "source": "Sanofi press release, May 28, 2026 (sanofi.com)",
}


def swap(path, pairs, write):
    s = io.open(path, encoding="utf-8").read()
    t = s
    for old, new in pairs:
        t = t.replace(old, new)
    left = [o for o, _ in pairs if o in t]
    assert not left, f"{path}: still holds {left[0][:60]}"
    if t != s and write:
        io.open(path, "w", encoding="utf-8", newline="").write(t)
    return t != s


def jswap(path, pairs, write):
    """Same text swap on a JSON file, done on the parsed strings so escaping can't hide a match."""
    data = json.load(io.open(path, encoding="utf-8"))
    hit = [0]

    def walk(x):
        if isinstance(x, str):
            y = x
            for o, n in pairs:
                y = y.replace(o, n)
            hit[0] += y != x
            return y
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    new = walk(data)
    assert not any(o in json.dumps(new, ensure_ascii=False) for o, _ in pairs), path
    if hit[0] and write:
        io.open(path, "w", encoding="utf-8").write(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    return hit[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    w = not ap.parse_args().dry_run
    out = {
        "_drug_pages_manual.json": jswap(os.path.join(HERE, "_drug_pages_manual.json"),
                                         [(OLD_NOTE, NEW_NOTE_TXT)], w),
        "decision_pages_2026_11_18_sny.json": jswap(os.path.join(HERE, "decision_pages_2026_11_18_sny.json"),
                                                    [(OLD_NOTE, NEW_NOTE_HTML)], w),
        "_decision_extra_faq.json": jswap(os.path.join(HERE, "_decision_extra_faq.json"), [(OLD_FAQ, NEW_FAQ)], w),
        "decision page": swap(PAGE, [(OLD_NOTE, NEW_NOTE_HTML),
                                     (OLD_FAQ.replace("'", "&#x27;"), NEW_FAQ.replace("'", "&#x27;")),
                                     (OLD_FAQ, NEW_FAQ)], w),
    }
    cp = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(cp, encoding="utf-8"))
    if not any(e.get("page") == CORR["page"] and e.get("source") == CORR["source"] for e in c["entries"]):
        c["entries"].append(CORR)
        out["_corrections.json"] = 1
        if w:
            io.open(cp, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    for k, v in out.items():
        print(f"  {k}: {'changed' if v else 'already current'}")
    print("done" if w else "--dry-run: nothing written")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""CI guard: re-reading a source that says what it said before does not date a page as changed (2026-12-31).

Every night 330 to 400 pages told Google and Bing they had changed because the day we last re-read the same record is
printed on them. build_sitemap.CHECKED masks that day, in those sentences only. Fails if:

  1. a new re-read day alone moves the hash;
  2. a real change in the same sentence (a count, a result, an undecided date, another database) stops moving it;
  3. state written under the definition before this one (hv 3) re-dates a page whose re-read day alone moved;
  4. the Drugs@FDA or the device sentence is not on the built site any more, so its mask guards nothing.
"""
import glob
import io
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_sitemap as B  # noqa: E402

D1, D2 = "December 30, 2026", "January 1, 2027"
S1, S2 = "Dec 30, 2026", "Jan 1, 2027"
ROWS = [
    "From Drugs@FDA, the FDA&#x27;s database of approved drugs, read {L}. The approved label is the full prescribing information.",
    "(content current as of August 27, 2026, read {L}). One decision was read from the FDA's own record page.",
    "Page updated {S}. FDA records: NDA 215390",
    "Phase 2 &middot; no topline found as of {S}",
    "As of {L}, pdufa.bio lists 11 FDA decision dates in August 2026. 11 have already been decided: TUDRIQEV",
    "As of {L}, pdufa.bio lists 1 FDA decision date in May 2026. 1 has already been decided: DRUG",
]
REAL = [
    (ROWS[0], lambda t: t.replace("The approved label", "Drugs@FDA lists no approved label")),
    (ROWS[1], lambda t: t.replace("August 27", "December 3")),
    (ROWS[3], lambda t: t.replace("no topline found as of Dec 30, 2026", "topline reported Dec 30, 2026")),
    (ROWS[4], lambda t: t.replace("lists 11 ", "lists 12 ")),
    ("As of {L}, pdufa.bio lists 5 FDA decision dates in January 2027. 2 have already been decided: X", lambda t: t.replace(D1, D2)),
    ("Upcoming FDA PDUFA dates, updated {L}", lambda t: t.replace(D1, D2)),
]


def page(t, l, s):
    return f"<html><body><h1>X</h1><p>{t.format(L=l, S=s)}</p></body></html>"


def test_reread_dates():
    bad = []
    for t in ROWS:
        a, b = page(t, D1, S1), page(t, D2, S2)
        if a == b or B.content_hash(a) != B.content_hash(b):
            bad.append(f"a re-read day alone moves the hash: {t[:60]}")
    for t, change in REAL:
        a = page(t, D1, S1)
        if change(a) == a or B.content_hash(a) == B.content_hash(change(a)):
            bad.append(f"a real change no longer moves the hash: {t[:60]}")
    key, old, new = "pdufa_site_src/x/index.html", page(ROWS[0], D1, S1), page(ROWS[0], D2, S2)
    state, heads = B._STATE, B._HEAD_BLOBS
    try:
        for label, html, want in (("re-read only", new, "2026-12-24"), ("real change", new.replace("full", "FULL new"), B.TODAY)):
            B._STATE, B._HEAD_BLOBS = {key: {"hash": B.content_hash_v3(old), "date": "2026-12-24", "hv": 3}}, {key: old}
            got = B.last_changed("x/index.html", os.devnull, html)
            if got != want:
                bad.append(f"hv 3 state, {label}: dated {got}, not {want}")
    finally:
        B._STATE, B._HEAD_BLOBS = state, heads
    files = (glob.glob(os.path.join(B.SITE, "fda-decision", "*", "index.html")) + glob.glob(os.path.join(B.SITE, "readouts", "20*", "*", "index.html"))
             + glob.glob(os.path.join(B.SITE, "devices", "decisions", "20*", "index.html")))
    seen = set()
    for f in files:
        html = io.open(f, encoding="utf-8", errors="replace").read()
        seen |= {i for i, (rx, _) in enumerate(B.CHECKED) if i not in seen and rx.search(html)}
    if 0 not in seen or 1 not in seen:
        bad.append(f"the Drugs@FDA and device re-read sentences are not on the built site, found {sorted(seen)} (template reworded?)")
    assert not bad, "; ".join(bad)


if __name__ == "__main__":
    test_reread_dates()
    print("PASS")

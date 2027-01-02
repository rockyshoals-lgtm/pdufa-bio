# -*- coding: utf-8 -*-
"""CI guard: a decided PDUFA entry sits on the FDA's action day and keeps its UID (2027-01-01, OMW 0102c).

build_pdufa_ics.decision_day puts a decided row's event on _d.fda_action_date wherever an FDA letter or record gives
one, naming the announcement day in the notes; a row dated only by the sponsor's announcement
(_d.decision_date_unsourced) stays on that day and its title says "announced". The UID must be the one the builder
wrote before the change (row id, never the date), so subscribers' calendars move the entry instead of adding one.

Fails if a synthetic decided row with an FDA action day sits on its announcement day, if its UID differs from the
value computed the old way, if an announcement-only row moves or lacks "announced", or if /calendar/pdufa.ics (when
built) carries a decided row off its FDA action day.

    python tests/test_ics_action_day.py
"""
import datetime as dt
import hashlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_pdufa_ics as P  # noqa: E402
import build_upcoming_csv as U  # noqa: E402


def old_uid(r):
    """The UID as build_pdufa_ics.uid wrote it before 2027-01-01 (row id, else ticker + name)."""
    key = str(r.get("id") or "").strip() or \
        f"{str(r.get('t') or '').upper()}|{re.sub(r'[^a-z0-9]+', ' ', str(r.get('name') or '').lower()).strip()}"
    return "pdufa-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + "@pdufa.bio"


def field(lines, k):
    return next((x.split(":", 1)[1] for x in lines if x.startswith(k + ":")), "")


def main():
    bad = []
    today = dt.date(2027, 1, 1)
    base = {"t": "TEST", "name": "Synthetic", "type": "PDUFA", "d": "2026-12-27", "dp": "day", "st": "Decided",
            "oc": "CRL", "dcd": "2026-12-15", "url": "/fda-decision/TEST-2026-12-15"}
    fda = dict(base, id="pdufa_test_2026-12-27", _d={
        "fda_action_date": "2026-12-14", "fda_action_source_url": "https://download.open.fda.gov/crl/x.pdf",
        "decision_source_url": "https://download.open.fda.gov/crl/x.pdf", "goal_source_url": "https://example.com/g"})
    u = P.uid(fda, set())
    if u != old_uid(fda):
        bad.append(f"UID changed: {u} vs {old_uid(fda)} computed the old way")
    lines, s, end, summary, notes = P.event(fda, "decided", today, u)
    if s.isoformat() != "2026-12-14" or (end - s).days != 1:
        bad.append(f"decided row with an FDA action day sits on {s} (want 2026-12-14)")
    if field(lines, "UID") != old_uid(fda):
        bad.append("event UID differs from the old UID")
    if "announced December 15, 2026" not in " ".join(notes):
        bad.append("the announcement day is not named in the notes")
    if "announced" in summary:
        bad.append(f"an entry on the FDA's action day is titled 'announced': {summary}")
    # a row with no id keeps its ticker + name UID when the day moves
    noid = dict(fda)
    noid.pop("id")
    if P.uid(noid, set()) != old_uid(noid):
        bad.append("a row with no id changed UID")
    # announcement only: stays on the announcement day, title says announced
    ann = dict(base, id="pdufa_test2", _d={"decision_date_unsourced": True,
                                          "decision_source_url": "https://example.com/release"})
    lines, s, end, summary, notes = P.event(ann, "decided", today, P.uid(ann, set()))
    if s.isoformat() != "2026-12-15":
        bad.append(f"announcement-only row moved to {s} (want 2026-12-15)")
    if not summary.startswith("TEST FDA decision announced (CRL"):
        bad.append(f"announcement-only title lacks 'announced': {summary}")
    # the built feed, when present: every decided row with an FDA action day sits on it
    if os.path.exists(P.FEED):
        raw = io.open(P.FEED, encoding="utf-8", newline="").read().replace("\r\n ", "")
        starts = {}
        for blk in raw.split("BEGIN:VEVENT")[1:]:
            m, n = re.search(r"\r\nUID:([^\r]+)", blk), re.search(r"\r\nDTSTART;VALUE=DATE:(\d{8})", blk)
            if m and n:
                starts[m.group(1)] = n.group(1)
        seen = set()
        for r, kind, partners in P.grouped(P.selected(U.load_rows(), U.eastern_today())):
            uu = P.uid(r, seen)
            dd = r.get("_d") or {}
            fad = str(dd.get("fda_action_date") or "")[:10]
            if kind == "decided" and P.DAY.match(fad) and not dd.get("decision_date_unsourced") \
                    and uu in starts and starts[uu] != fad.replace("-", ""):
                bad.append(f"{r.get('t')} {r.get('name')}: feed entry on {starts[uu]}, FDA acted {fad}")
    return bad


def test_ics_action_day():
    bad = main()
    assert not bad, "calendar action days:\n  " + "\n  ".join(bad[:30])


if __name__ == "__main__":
    b = main()
    print("\n".join(b) if b else "calendar action days: OK")
    sys.exit(1 if b else 0)

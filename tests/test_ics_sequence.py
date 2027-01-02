# -*- coding: utf-8 -*-
"""CI guard: calendar feed SEQUENCE and LAST-MODIFIED (2027-01-02, OMW 0102d; ics_seq.py, build_pro_ics_seq.mjs).

RFC 5545 3.8.7.4: an event's SEQUENCE rises when its content changes, and some calendar apps keep an event they hold
unless a newer copy carries a higher SEQUENCE. pdufa.bio derives it with no server state: the static feeds compare
themselves with the published copy (ics_seq.py), the keyed Pro feed reads a state file written on each rebuild
(build_pro_ics_seq.mjs, _ics_pro_seq.mjs).

Fails if an unchanged rebuild changes an event's SEQUENCE, LAST-MODIFIED or DTSTAMP-vs-content; if a changed event
(DTSTART, DTEND, SUMMARY, DESCRIPTION, LOCATION, STATUS or URL) does not get exactly one more (1 where the published
copy had none); if a new event is not 0; if a change to DTSTAMP, SEQUENCE or LAST-MODIFIED alone counts as a change;
if folding changes the hash; if DTSTAMP precedes LAST-MODIFIED; if an event seeded in ics_seq_seed.json (PR 1079's moves) whose published copy has no SEQUENCE does not end at SEQUENCE 1 with the seed's LAST-MODIFIED, whether the published copy shows the old or the new placement, or the seed applies once a SEQUENCE was published; if a built feed (/calendar/pdufa.ics, /calendar.ics,
/calendar/ticker/*.ics, the /pdufa/*/event.ics files) lacks one SEQUENCE and one LAST-MODIFIED per event; or, where
node is installed, if build_pro_ics_seq.mjs churns on an unchanged dataset, misses a changed row, or the Pro feed's
stamp() is not the stored value, one above it after a change, or 0 for a new row.

    python tests/test_ics_sequence.py
"""
import datetime as dt
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_pdufa_ics as P  # noqa: E402
import ics_seq as S  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
V1 = os.path.join(SITE, "api", "v1")


def ev_lines(uid, day, summary="TEST PDUFA: Synthetic", dtstamp="20261201T000000Z", extra=()):
    d = dt.date.fromisoformat(day)
    return ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{dtstamp}", f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
            f"DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}", f"SUMMARY:{summary}",
            "DESCRIPTION:" + "A long note that has to fold over the 75 octet line limit\\, twice over " * 3,
            "URL:https://www.pdufa.bio/pdufa/TEST-synthetic", *extra, "TRANSP:TRANSPARENT", "END:VEVENT"]


def feed(*events):
    return P.calendar("t", "t", list(events))


def val(lines, k):
    return next((x.split(":", 1)[1] for x in lines if x.startswith(k + ":")), None)


def unit(bad):
    t1, t2 = "20270102T040000Z", "20270103T040000Z"
    a, b, c = "a@pdufa.bio", "b@pdufa.bio", "c@pdufa.bio"
    # a published feed with no SEQUENCE (the feeds before 2027-01-02)
    pub = S.parse(feed(ev_lines(a, "2026-12-15"), ev_lines(b, "2026-12-20", extra=["LAST-MODIFIED:20261130T000000Z"])))
    if pub[a]["seq"] != 0 or pub[b]["lm"] != "20261130T000000Z":
        bad.append(f"parse of a feed without SEQUENCE: {pub}")
    # build 1: a moves a day, b unchanged, c new
    one = [S.stamp(ev_lines(a, "2026-12-14"), pub, t1), S.stamp(ev_lines(b, "2026-12-20"), pub, t1),
           S.stamp(ev_lines(c, "2027-02-01", extra=["LAST-MODIFIED:20261225T000000Z"]), pub, t1)]
    want = [("1", t1), ("0", "20261130T000000Z"), ("0", "20261225T000000Z")]
    got = [(val(x, "SEQUENCE"), val(x, "LAST-MODIFIED")) for x in one]
    if got != want:
        bad.append(f"first build after the change: SEQUENCE/LAST-MODIFIED {got}, want {want}")
    if val(one[0], "DTSTAMP") != t1:
        bad.append(f"DTSTAMP {val(one[0], 'DTSTAMP')} precedes LAST-MODIFIED {t1}")
    if val(one[1], "DTSTAMP") != "20261201T000000Z":
        bad.append("an unchanged event's DTSTAMP, later than its LAST-MODIFIED, was rewritten")
    if any(sum(1 for ln in x if ln.startswith(k + ":")) != 1 for x in one for k in ("SEQUENCE", "LAST-MODIFIED")):
        bad.append("an event without exactly one SEQUENCE and one LAST-MODIFIED")
    text1 = feed(*one)
    # build 2, a day later, nothing changed except the builder's own DTSTAMP: no churn
    p1 = S.parse(text1)
    two = [S.stamp(ev_lines(a, "2026-12-14", dtstamp="20270103T000000Z"), p1, t2),
           S.stamp(ev_lines(b, "2026-12-20"), p1, t2),
           S.stamp(ev_lines(c, "2027-02-01", extra=["LAST-MODIFIED:20270102T120000Z"]), p1, t2)]
    if [(val(x, "SEQUENCE"), val(x, "LAST-MODIFIED")) for x in two] != want:
        bad.append("an unchanged rebuild changed SEQUENCE or LAST-MODIFIED: "
                   f"{[(val(x, 'SEQUENCE'), val(x, 'LAST-MODIFIED')) for x in two]}")
    if feed(*[S.stamp(ev_lines(a, "2026-12-14"), p1, t2), two[1], S.stamp(
            ev_lines(c, "2027-02-01", extra=["LAST-MODIFIED:20261225T000000Z"]), p1, t2)]) != text1:
        bad.append("an unchanged rebuild did not write a byte-identical feed")
    # build 3: each content property counts, once
    p2 = S.parse(feed(*two))
    for k, line in (("SUMMARY", "SUMMARY:TEST FDA decision (CRL): Synthetic"),
                    ("DESCRIPTION", "DESCRIPTION:other"), ("URL", "URL:https://www.pdufa.bio/x"),
                    ("LOCATION", "LOCATION:Online"), ("STATUS", "STATUS:CANCELLED"),
                    ("DTEND", "DTEND;VALUE=DATE:20261230")):
        base = [ln for ln in ev_lines(b, "2026-12-20") if not (ln.startswith(k + ":") or ln.startswith(k + ";"))]
        base.insert(-2, line)
        x = S.stamp(base, p2, t2)
        if (val(x, "SEQUENCE"), val(x, "LAST-MODIFIED")) != ("1", t2):
            bad.append(f"a {k} change gave SEQUENCE {val(x, 'SEQUENCE')}, LAST-MODIFIED {val(x, 'LAST-MODIFIED')}")
        p3 = S.parse(feed(x))
        y = S.stamp(base, p3, "20270104T000000Z")
        if (val(y, "SEQUENCE"), val(y, "LAST-MODIFIED")) != ("1", t2):
            bad.append(f"after a {k} change the next unchanged build moved SEQUENCE again")
        z = S.stamp(ev_lines(b, "2026-12-20"), p3, "20270105T000000Z")
        if val(z, "SEQUENCE") != "2":
            bad.append(f"changing {k} back did not raise SEQUENCE to 2 (it must never fall)")
    # stamping fields alone are not content
    x = S.stamp(ev_lines(b, "2026-12-20", dtstamp="20300101T000000Z", extra=["SEQUENCE:9"]), p2, t2)
    if val(x, "SEQUENCE") != "0":
        bad.append("DTSTAMP or a stale SEQUENCE line counted as a content change")


def real_rows(bad):
    """PR 1079's move on a real builder event: the old placement published, the new one built."""
    today = dt.date(2027, 1, 1)
    r = {"id": "pdufa_test_2026-12-27", "t": "TEST", "name": "Synthetic", "type": "PDUFA", "d": "2026-12-27",
         "dp": "day", "st": "Decided", "oc": "CRL", "dcd": "2026-12-15", "ua": "2026-12-15T22:00:00Z",
         "url": "/fda-decision/TEST-2026-12-15",
         "_d": {"decision_source_url": "https://download.open.fda.gov/crl/x.pdf", "goal_source_url": "https://e.com/g"}}
    u = P.uid(r, set())
    old, *_ = P.event(r, "decided", today, u)
    pub = S.parse(feed(old))   # published before the move: no SEQUENCE, LAST-MODIFIED the row's ua
    moved = dict(r, _d=dict(r["_d"], fda_action_date="2026-12-14",
                            fda_action_source_url="https://download.open.fda.gov/crl/x.pdf"))
    new, *_ = P.event(moved, "decided", today, u)
    x = S.stamp(new, pub, P.STAMP)
    if val(x, "SEQUENCE") != "1" or val(x, "DTSTART;VALUE=DATE") != "20261214":
        bad.append(f"a decision moved to the FDA's day: SEQUENCE {val(x, 'SEQUENCE')}, start "
                   f"{val(x, 'DTSTART;VALUE=DATE')}")
    y = S.stamp(new, S.parse(feed(x)), "20991231T000000Z")
    if y != x:
        bad.append("the moved decision changed again on an unchanged rebuild")
    z = S.stamp(old, pub, P.STAMP)
    if val(z, "SEQUENCE") != "0" or val(z, "LAST-MODIFIED") != "20261215T220000Z":
        bad.append("an unmoved decision lost SEQUENCE 0 or its row-dated LAST-MODIFIED")


SEED_LM = "20270102T041248Z"   # the #1082 merge time (PR 1079), UTC


def seeded(bad):
    """ics_seq_seed.json: an event PR 1079 moved, whose published copy has no SEQUENCE line, ends at SEQUENCE 1 with the
    seed's LAST-MODIFIED whether the published copy shows the old placement (a) or already the new one (b); a second
    build changes nothing; a published SEQUENCE (even 0) switches the seed off; other events are untouched."""
    S._SEED = None
    sd = S.seed()
    raw = json.load(io.open(S.SEED_FILE, encoding="utf-8"))
    if not sd or len(sd) != len(raw.get("seq") or {}) or any(s < 1 or not S.UTC.match(lm) for s, lm in sd.values()):
        bad.append(f"ics_seq_seed.json does not load as {{uid: (SEQUENCE >= 1, LAST-MODIFIED)}}: {len(sd)} entries")
    saved = S._SEED
    today = dt.date(2027, 1, 1)
    r = {"id": "pdufa_seed_2026-12-27", "t": "SEED", "name": "Synthetic", "type": "PDUFA", "d": "2026-12-27",
         "dp": "day", "st": "Decided", "oc": "CRL", "dcd": "2026-12-15", "ua": "2026-12-15T22:00:00Z",
         "url": "/fda-decision/SEED-2026-12-15",
         "_d": {"decision_source_url": "https://download.open.fda.gov/crl/x.pdf", "goal_source_url": "https://e.com/g"}}
    u = P.uid(r, set())
    other = dict(r, id="pdufa_seed2_2026-12-27", t="SEEDB", url="/fda-decision/SEEDB-2026-12-15")
    u2 = P.uid(other, {u})
    old, *_ = P.event(r, "decided", today, u)
    moved = dict(r, _d=dict(r["_d"], fda_action_date="2026-12-14",
                            fda_action_source_url="https://download.open.fda.gov/crl/x.pdf"))
    new, *_ = P.event(moved, "decided", today, u)
    oth, *_ = P.event(other, "decided", today, u2)
    try:
        S._SEED = {u: (1, SEED_LM)}
        for case, published in (("a (old placement published)", old), ("b (new placement published)", new)):
            pub = S.parse(feed(published, oth))
            x = S.stamp(new, pub, "20270102T090000Z")
            if (val(x, "SEQUENCE"), val(x, "LAST-MODIFIED"), val(x, "DTSTART;VALUE=DATE")) != ("1", SEED_LM, "20261214"):
                bad.append(f"seed, case {case}: SEQUENCE {val(x, 'SEQUENCE')}, LAST-MODIFIED "
                           f"{val(x, 'LAST-MODIFIED')}, start {val(x, 'DTSTART;VALUE=DATE')}")
            if val(x, "DTSTAMP") < SEED_LM:
                bad.append(f"seed, case {case}: DTSTAMP {val(x, 'DTSTAMP')} precedes LAST-MODIFIED")
            y = S.stamp(oth, pub, "20270102T090000Z")
            if val(y, "SEQUENCE") != "0":
                bad.append(f"seed, case {case}: an event not in the seed got SEQUENCE {val(y, 'SEQUENCE')}")
            text1 = feed(x, y)
            p1 = S.parse(text1)
            if feed(S.stamp(new, p1, "20270103T090000Z"), S.stamp(oth, p1, "20270103T090000Z")) != text1:
                bad.append(f"seed, case {case}: the second build changed the feed")
            renamed = [ln + " (renamed)" if ln.startswith("SUMMARY:") else ln for ln in new]
            z = S.stamp(renamed, p1, "20270104T090000Z")
            if (val(z, "SEQUENCE"), val(z, "LAST-MODIFIED")) != ("2", "20270104T090000Z"):
                bad.append(f"seed, case {case}: once SEQUENCE is published the seed still applied: "
                           f"{val(z, 'SEQUENCE')} {val(z, 'LAST-MODIFIED')}")
        # a published SEQUENCE:0 line switches the seed off
        pub0 = S.parse(feed(new[:3] + ["SEQUENCE:0"] + new[3:]))
        w = S.stamp(new, pub0, "20270102T090000Z")
        if val(w, "SEQUENCE") != "0":
            bad.append(f"seed: applied though the published copy carries SEQUENCE:0 ({val(w, 'SEQUENCE')})")
    finally:
        S._SEED = saved


def built_feeds(bad):
    files = [os.path.join(SITE, "calendar", "pdufa.ics"), os.path.join(SITE, "calendar.ics")] + \
        sorted(glob.glob(os.path.join(SITE, "calendar", "ticker", "*.ics"))) + \
        sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "event.ics")))
    for f in files:
        if not os.path.exists(f):
            continue
        cur = None
        for ln in S.unfold(io.open(f, encoding="utf-8", newline="", errors="replace").read()):
            if ln == "BEGIN:VEVENT":
                cur = []
            elif ln == "END:VEVENT" and cur is not None:
                n = {k: sum(1 for x in cur if S._name(x) == k) for k in ("SEQUENCE", "LAST-MODIFIED", "DTSTAMP")}
                ds, lm, sq = val(cur, "DTSTAMP"), val(cur, "LAST-MODIFIED"), val(cur, "SEQUENCE")
                if n != {"SEQUENCE": 1, "LAST-MODIFIED": 1, "DTSTAMP": 1} or not (sq or "").isdigit() \
                        or not S.UTC.match(lm or "") or not S.UTC.match(ds or "") or ds < lm:
                    bad.append(f"{os.path.relpath(f, SITE)} {S._uid(cur)}: SEQUENCE/LAST-MODIFIED/DTSTAMP {n} "
                               f"{sq} {lm} {ds}")
                    break
                cur = None
            elif cur is not None:
                cur.append(ln)


NODE_STAMP = r"""
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const V1 = process.argv[1];
const { proEvent, stamp } = await import(pathToFileURL(path.join(V1, '_ics_pro.mjs')).href);
const row = {id: 'pdufa_test_2026-12-15', t: 'TEST', type: 'PDUFA', name: 'Synthetic', d: '2026-12-15', dp: 'day',
  st: 'Decided', oc: 'Approved', dcd: '2026-12-15', ua: '2026-12-15T22:00:00Z', url: '/fda-decision/TEST-2026-12-15',
  ta: 'Rare disease', _d: {goal_unsourced: true, fda_action_date: '2026-12-14',
  fda_action_source_url: 'https://www.fda.gov/x'}};
const ev = proEvent(row);
const st = {[ev.uid]: [ev.hash.slice(0, 16), 3, '20270101T000000Z']};
const other = proEvent({...row, name: 'Renamed'});
const ann = proEvent({...row, _d: {goal_unsourced: true, decision_date_unsourced: true}});
console.log(JSON.stringify({line: ev.lines[0], same: stamp(ev, st, '2027-01-02T02:00:00+00:00', row.ua),
  changed: stamp(other, st, '2027-01-02T02:00:00+00:00', row.ua), fresh: stamp(ev, {}, '2027-01-02T02:00:00+00:00', row.ua),
  annLine: ann.lines[0], annSummary: ann.lines[1], sameUid: other.uid === ev.uid}));
"""

DATA_MOD = """export default [
 {"id":"pdufa_test_2026-12-15","t":"TEST","type":"PDUFA","name":"Synthetic","d":"2026-12-15","dp":"day","st":"Decided",
  "oc":"Approved","dcd":"2026-12-15","ua":"2026-12-15T22:00:00Z","url":"/fda-decision/TEST-2026-12-15","ta":"Rare",
  "_d":{"goal_unsourced":true,"fda_action_date":"%s"}},
 {"id":"readout_test_2027-03-01","t":"TEST","type":"Readout","name":"Trial","d":"2027-03-01","dp":"day","st":"Estimated",
  "url":"/readouts","ta":"Rare"},
 {"id":"readout_test_2027","t":"TEST","type":"Readout","name":"Trial","d":"2027-06-30","dp":"year","url":"/readouts"}
];
"""


def node_checks(bad):
    node = shutil.which("node")
    if not node:
        print("node not installed: Pro feed checks skipped")
        return
    r = subprocess.run([node, "--input-type=module", "-e", NODE_STAMP, V1], capture_output=True, timeout=60)
    if r.returncode:
        bad.append("Pro feed stamp check failed to run: " + r.stderr.decode("utf-8", "replace")[-300:])
        return
    o = json.loads(r.stdout.decode("utf-8").strip().splitlines()[-1])
    if o["line"] != "DTSTART;VALUE=DATE:20261214":
        bad.append(f"Pro feed: a decided goal-unsourced row dated by its announcement is not on the FDA's day: {o['line']}")
    if o["same"] != {"seq": 3, "lm": "20270101T000000Z"}:
        bad.append(f"Pro feed: an unchanged event is not the stored SEQUENCE/LAST-MODIFIED: {o['same']}")
    if o["changed"] != {"seq": 4, "lm": "20270102T020000Z"} or not o["sameUid"]:
        bad.append(f"Pro feed: an event changed since the state was written is not one above it: {o['changed']}")
    if o["fresh"] != {"seq": 0, "lm": "20261215T220000Z"}:
        bad.append(f"Pro feed: a new event is not SEQUENCE 0 with the row's LAST-MODIFIED: {o['fresh']}")
    if o["annLine"] != "DTSTART;VALUE=DATE:20261215" or "FDA decision announced" not in o["annSummary"]:
        bad.append(f"Pro feed: an announcement-only decision moved or lacks 'announced': {o['annLine']} {o['annSummary']}")
    # build_pro_ics_seq.mjs on a throwaway dataset and state
    tmp = tempfile.mkdtemp()
    try:
        data, state = os.path.join(tmp, "dataset.mjs"), os.path.join(tmp, "state.mjs")

        def run(fad, now):
            io.open(data, "w", encoding="utf-8").write(DATA_MOD % fad)
            subprocess.run([node, os.path.join(HERE, "build_pro_ics_seq.mjs"), "--data", data, "--state", state,
                            "--now", now], capture_output=True, timeout=60, check=True)
            txt = io.open(state, encoding="utf-8").read()
            return txt, json.loads(txt.split("export default", 1)[1].strip().rstrip(";"))["events"]

        t1, e1 = run("2026-12-14", "20270102T040000Z")
        if sorted(e1) != ["pdufa_test_2026-12-15@pdufa.bio", "readout_test_2027-03-01@pdufa.bio"] \
                or any(v[1] != 0 for v in e1.values()):
            bad.append(f"build_pro_ics_seq.mjs first run: {e1}")
        t2, e2 = run("2026-12-14", "20270103T040000Z")
        if t2 != t1:
            bad.append("build_pro_ics_seq.mjs rewrote its state on an unchanged dataset")
        t3, e3 = run("2026-12-13", "20270104T040000Z")
        k = "pdufa_test_2026-12-15@pdufa.bio"
        if e3[k][1:] != [1, "20270104T040000Z"] or e3["readout_test_2027-03-01@pdufa.bio"] != \
                e1["readout_test_2027-03-01@pdufa.bio"]:
            bad.append(f"build_pro_ics_seq.mjs after one row changed: {e3}")
        t4, e4 = run("2026-12-13", "20270105T040000Z")
        if t4 != t3:
            bad.append("build_pro_ics_seq.mjs changed its state again on the next unchanged run")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # the committed state covers every event the Pro feed serves today (else they are served as new or changed)
    st = os.path.join(V1, "_ics_pro_seq.mjs")
    if not os.path.exists(st):
        bad.append("pdufa_site_src/api/v1/_ics_pro_seq.mjs is missing")


def main():
    bad = []
    unit(bad)
    real_rows(bad)
    seeded(bad)
    built_feeds(bad)
    node_checks(bad)
    return bad


def test_ics_sequence():
    bad = main()
    assert not bad, "calendar SEQUENCE:\n  " + "\n  ".join(bad[:30])


if __name__ == "__main__":
    b = main()
    print("\n".join(b) if b else "calendar SEQUENCE and LAST-MODIFIED: OK")
    sys.exit(1 if b else 0)

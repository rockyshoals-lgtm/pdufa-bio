# -*- coding: utf-8 -*-
"""ics_seq.py -- SEQUENCE and LAST-MODIFIED for pdufa.bio's calendar feeds, with no server state (2027-01-02, OMW).

RFC 5545 gives each revision of an event a SEQUENCE number (3.8.7.4): it rises by one whenever the organizer makes a
significant change, and some calendar apps (Outlook, Apple Calendar on some versions) keep an event they already hold
unless a newer copy carries a higher SEQUENCE. The feeds had none, so an entry moved to another day (for example the
decisions moved to the FDA's action day on 2027-01-01) could stay on its old day in such an app.

How it is derived, deterministically and without a database:

  * A feed is compared with the copy of itself already published in the repo (the daily refresh commits every .ics
    file; a build reads the file before overwriting it, or the last committed copy via `git show HEAD:` when the
    working file is missing).
  * An event's content is its DTSTART, DTEND, SUMMARY, DESCRIPTION, LOCATION, STATUS and URL lines, exactly as
    written (after unfolding). The content hash is the SHA-1 of those lines.
  * Same UID, same content hash: SEQUENCE and LAST-MODIFIED are copied from the published copy, so an ordinary
    rebuild changes neither (a missing SEQUENCE reads as 0, RFC 5545's default).
  * Same UID, different content: SEQUENCE is the published value plus one (1 where the published copy had none) and
    LAST-MODIFIED is this build's time.
  * A UID the published copy does not hold: SEQUENCE 0; LAST-MODIFIED is the event's own (the row's last change,
    where the builder gives one), else this build's time. An event the published copy held without LAST-MODIFIED
    and whose content is unchanged gets the same, once; later builds copy it.

Seed (ics_seq_seed.json, 2027-01-02): the 18 events that PR 1079 (#1082, merged 2027-01-02 04:12:48 UTC) moved to the
FDA's action day or retitled "announced" (17 in /calendar/pdufa.ics and the per-ticker feeds, 1 in /calendar.ics). A
rebuild may publish those placements before SEQUENCE exists, and then the next build would see an unchanged hash and
keep SEQUENCE 0, so an app that goes by SEQUENCE would never move them. Where the published copy of such an event has
no SEQUENCE line, its SEQUENCE is at least the seeded value and its LAST-MODIFIED is the seed's (the #1082 merge time),
whether or not its content changed since. Once a published copy carries SEQUENCE the seed is never read for it, so the
seed has no effect after the first build that publishes SEQUENCE, and repeated builds write the same lines.

DTSTAMP stays whatever each builder writes (its reasons are in each builder), raised to LAST-MODIFIED when it would
otherwise be earlier, because an object's stamp cannot precede its own last revision.

tests/test_ics_sequence.py.
"""
import hashlib
import io
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = ("DTSTART", "DTEND", "SUMMARY", "DESCRIPTION", "LOCATION", "STATUS", "URL")
STAMPED = ("SEQUENCE", "LAST-MODIFIED")
UTC = re.compile(r"^\d{8}T\d{6}Z$")
SEED_FILE = os.path.join(HERE, "ics_seq_seed.json")
_SEED = None


def seed():
    """{uid: (seq, lm)} from ics_seq_seed.json ({} when missing or unreadable)."""
    global _SEED
    if _SEED is None:
        _SEED = {}
        try:
            d = json.load(io.open(SEED_FILE, encoding="utf-8"))
            lm = str(d.get("last_modified") or "")
            if UTC.match(lm):
                _SEED = {str(u): (int(s), lm) for u, s in (d.get("seq") or {}).items() if int(s) > 0}
        except Exception:  # noqa: BLE001 -- no seed: plain rules
            _SEED = {}
    return _SEED


def _name(line):
    """The property name of a content line (before any ';' parameter or the ':' value)."""
    m = re.match(r"^([A-Za-z0-9-]+)", line)
    return m.group(1).upper() if m else ""


def unfold(text):
    """Content lines of an .ics text: CRLF (or LF) followed by one space or tab continues the line (RFC 5545 3.1)."""
    return re.sub(r"\r?\n[ \t]", "", text).replace("\r\n", "\n").split("\n")


def content_hash(lines):
    """SHA-1 of the event's content lines (CONTENT), in the order written."""
    body = "\n".join(ln for ln in lines if _name(ln) in CONTENT)
    return hashlib.sha1(body.encode("utf-8")).hexdigest()


def _uid(lines):
    for ln in lines:
        if _name(ln) == "UID":
            return ln.split(":", 1)[1] if ":" in ln else ""
    return ""


def _value(lines, name):
    for ln in lines:
        if _name(ln) == name and ":" in ln:
            return ln.split(":", 1)[1]
    return ""


def parse(text):
    """{uid: {"hash", "seq", "lm"}} for every VEVENT in an .ics text (the first copy of a repeated UID)."""
    out, cur = {}, None
    for ln in unfold(text or ""):
        if ln == "BEGIN:VEVENT":
            cur = []
        elif ln == "END:VEVENT":
            if cur is not None:
                u = _uid(cur)
                if u and u not in out:
                    seq = _value(cur, "SEQUENCE")
                    lm = _value(cur, "LAST-MODIFIED")
                    out[u] = {"hash": content_hash(cur), "seq": int(seq) if seq.isdigit() else 0,
                              "lm": lm if UTC.match(lm) else "", "has_seq": seq.isdigit()}
            cur = None
        elif cur is not None:
            cur.append(ln)
    return out


def previous(path):
    """parse() of the published copy of a feed: the file on disk, else the last committed copy, else {}."""
    try:
        if os.path.exists(path):
            return parse(io.open(path, encoding="utf-8", newline="", errors="replace").read())
        rel = os.path.relpath(path, HERE).replace(os.sep, "/")
        r = subprocess.run(["git", "-C", HERE, "show", f"HEAD:{rel}"], capture_output=True, timeout=30)
        if r.returncode == 0:
            return parse(r.stdout.decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001 -- no published copy: every event is new
        pass
    return {}


def stamp(lines, prev, now):
    """The VEVENT lines with SEQUENCE and LAST-MODIFIED set (after DTSTAMP) and DTSTAMP no earlier than
    LAST-MODIFIED. `prev` is previous(); `now` the build time (YYYYMMDDTHHMMSSZ, UTC). Returns a new list."""
    own_lm = _value(lines, "LAST-MODIFIED")
    own_lm = own_lm if UTC.match(own_lm) else ""
    body = [ln for ln in lines if _name(ln) not in STAMPED]
    u, h = _uid(body), content_hash(body)
    p = prev.get(u) if u else None
    if p and p["hash"] == h:
        seq, lm = p["seq"], p["lm"] or own_lm or now
    elif p:
        seq, lm = p["seq"] + 1, now
    else:
        seq, lm = 0, own_lm or now
    sd = seed().get(u) if p and not p.get("has_seq", True) else None
    if sd:   # published before SEQUENCE existed and moved by PR 1079 (module docstring)
        seq, lm = max(seq, sd[0]), sd[1]
    out = []
    for ln in body:
        if _name(ln) == "DTSTAMP":
            ds = ln.split(":", 1)[1] if ":" in ln else ""
            out.append("DTSTAMP:" + (lm if not UTC.match(ds) or ds < lm else ds))
            out += [f"SEQUENCE:{seq}", f"LAST-MODIFIED:{lm}"]
        else:
            out.append(ln)
    if not any(_name(ln) == "DTSTAMP" for ln in body):   # RFC 5545 requires one; never expected here
        i = 2 if len(out) > 1 else len(out)
        out[i:i] = [f"DTSTAMP:{lm}", f"SEQUENCE:{seq}", f"LAST-MODIFIED:{lm}"]
    return out

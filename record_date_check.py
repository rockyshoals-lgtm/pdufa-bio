# -*- coding: utf-8 -*-
"""record_date_check.py -- write one re-check of an open date into _date_checks.json.

Use it only after opening the source yourself (or reading an independent red-team verdict that did):

    python record_date_check.py <row id> <CONFIRMED|FIXED|RESOLVED|STOPPED|HELD> <newest source url> [note]

The entry is dated today (US Eastern). tests/test_date_checks_current.py reads the ledger.
It also stores `sig` (date_check_sig.row_sig of the row as it is in the dataset NOW): when the check later
ages out on a row that is still unchanged, the guard holds that row instead of freezing the site. Record
the check AFTER the row is written; a row changed afterwards no longer matches and blocks again.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "_date_checks.json")
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
VERDICTS = ("CONFIRMED", "FIXED", "RESOLVED", "STOPPED", "HELD")


def eastern_today():
    try:
        from site_dates import eastern_today as et
        return et()
    except Exception:
        return (dt.datetime.utcnow() - dt.timedelta(hours=5)).date()


def load():
    if os.path.exists(LEDGER):
        return json.load(io.open(LEDGER, encoding="utf-8"))
    return {"_comment": "", "checks": {}}


def save(j):
    io.open(LEDGER, "w", encoding="utf-8").write(json.dumps(j, indent=1, ensure_ascii=False, sort_keys=False) + "\n")


_SIGS = {}


def current_sig(rid, dataset=DATASET):
    """row_sig of the row as the dataset on disk has it now; None when the row or the file is missing.
    Read once per version of the file (scripts that record hundreds of checks call this in a loop)."""
    try:
        sys.path.insert(0, HERE)
        from date_check_sig import row_sig
        key = (dataset, os.path.getmtime(dataset), os.path.getsize(dataset))
        if key not in _SIGS:
            src = io.open(dataset, encoding="utf-8").read()
            _SIGS.clear()
            _SIGS[key] = {r.get("id"): row_sig(r) for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
        return _SIGS[key].get(rid)
    except Exception:
        return None


def record(j, rid, verdict, url, note="", checked=None, by="manual"):
    if verdict not in VERDICTS:
        raise SystemExit(f"verdict must be one of {VERDICTS}")
    e = {"checked": (checked or eastern_today().isoformat()), "verdict": verdict, "source": url, "by": by}
    if note:
        e["note"] = note
    # a back-dated check read an older version of the row than the dataset holds now: no sig, so the row can
    # never be held on it (red team 2026-12-18)
    sig = current_sig(rid) if (checked is None or checked == eastern_today().isoformat()) else None
    if sig:
        e["sig"] = sig
    j.setdefault("checks", {})[rid] = e
    return e


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(2)
    j = load()
    e = record(j, sys.argv[1], sys.argv[2].upper(), sys.argv[3], " ".join(sys.argv[4:]))
    save(j)
    print(sys.argv[1], e)

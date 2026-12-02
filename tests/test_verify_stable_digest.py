"""verify_live_deploy.stable_digest ignores only the fields a function writes per request.

Run 669 (2026-12-01) failed its live check because /api/v1/events carries meta.request_id, a new random id on every
edge MISS. The check must still catch any real change: a different as_of, data_built_at or data row.

    python tests/test_verify_stable_digest.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import verify_live_deploy as V  # noqa: E402

bad = []


def check(cond, msg):
    if not cond:
        bad.append(msg)


def api(rid, as_of="2026-12-01", qs="ok", built="2026-12-01T13:26:27Z", data=({"ticker": "ZZQA", "date": "2026-12-09"},)):
    return json.dumps({"meta": {"as_of": as_of, "data_built_at": built, "request_id": rid, "quota_state": qs,
                                "total": 1},
                       "data": list(data)}).encode()


E = "/api/v1/events?limit=5"
base = V.stable_digest(E, api("req_aaaa"))
check(V.stable_digest(E, api("req_bbbb")) == base, "a new request_id alone counted as a body change")
check(V.stable_digest(E, api("req_bbbb", qs="unmetered")) == base, "a per-request quota_state counted as a change")
check(V.stable_digest(E, api("req_bbbb", as_of="2026-12-02")) != base, "a changed as_of was ignored")
check(V.stable_digest(E, api("req_bbbb", built="2026-12-01T15:00:00Z")) != base, "a changed data_built_at was ignored")
check(V.stable_digest(E, api("req_bbbb", data=({"ticker": "ZZQA", "date": "2026-12-10"},))) != base,
      "a changed data row was ignored")
bi = lambda served, commit="abc123": json.dumps({"built": "x", "commit": commit, "served_at": served}).encode()
check(V.stable_digest("/build-info.json", bi("t1")) == V.stable_digest("/build-info.json", bi("t2")),
      "build-info served_at counted as a change")
check(V.stable_digest("/build-info.json", bi("t1")) != V.stable_digest("/build-info.json", bi("t1", "def456")),
      "a changed build-info commit was ignored")
page = b"<html><p>request_id</p></html>"
check(V.stable_digest("/calendar", page) != V.stable_digest("/calendar", page + b" "), "a static page change was ignored")
check(V.stable_digest(E, b"ticker,date\nZZQA,2026-12-09\n") != V.stable_digest(E, b"ticker,date\nZZQA,2026-12-10\n"),
      "a non-JSON api body change was ignored")
if os.environ.get("PLANT") == "1":   # a digest that ignores everything must be caught
    V.stable_digest = lambda p, b: "same"
    check(V.stable_digest(E, api("r", as_of="x")) != V.stable_digest(E, api("r")), "planted: a blind digest passed")

if bad:
    print("FAIL test_verify_stable_digest:\n  - " + "\n  - ".join(bad))
    sys.exit(1)
print("ok test_verify_stable_digest")

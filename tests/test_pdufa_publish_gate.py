# -*- coding: utf-8 -*-
"""CI guard: no open PDUFA row publishes without primary-source evidence for what it claims.

WHY (2026-12-06, David: "can we do it and remain factual?")
pdufa.bio is about to show, on every open PDUFA row, an application-type pill (NDA, BLA, sNDA, sBLA) and
the indication the sponsor actually filed for. Both are easy to get subtly wrong: a pipeline label or a
ClinicalTrials.gov condition is not the filed indication, and "NDA" is wrong for a supplement. The
existing guards already require a source URL and a quote stating the date (test_quote_states_date.py) and
ban aggregator sources (test_no_aggregator_sources.py). This gate adds what they do not check. Every open
PDUFA row (Upcoming / Under review / Awaiting) must carry:

  1. `_d.source_url` over https on a primary host: sec.gov, fda.gov, federalregister.gov or regulations.gov
     (not clinicaltrials.gov or any other .gov), a newswire carrying the sponsor's own release, or the
     sponsor's own domain (SPONSOR_HOSTS). If `_d.evidence_source_url` is set (the page the two quotes below
     come from), the same rule applies to it, reported under its own key so a source_url ack can't excuse it;
     so it does to `_d.app_type_source_url` / `_d.indication_source_url`, the record one quote was read on.
  2. `_d.source_quote`, the sponsor's words for the date (its wording is checked by the date guard).
  3. `_d.app_type` in NDA / BLA / sNDA / sBLA, and `_d.app_type_quote`, the source's own words naming that
     application. A supplement must be called a supplement (sNDA, "supplemental NDA", "supplemental New
     Drug Application"); an original NDA/BLA quote must not say "supplemental".
  4. `_d.filed_indication`, a short label (at most 120 characters), and `_d.indication_quote`, the source's
     own words for the indication, sharing at least one content word with the label. The label is kept
     apart from `_d.indication` (the pipeline / trial description used elsewhere on the site).
  5. `_d.verified_at`, the ISO day the quotes were read from the page, not in the future and not more than
     365 days old.

That the quotes are really on the page, word for word, is checked over the network by
`python pdufa_evidence.py --verify` (advisory in the daily rebuild; a blocked site confirms nothing).

Gaps live in _publish_gate_ack.json: {"acks": {row_id: {"missing": [...], "reason": ..., "until": day}}}.
An ack excuses only the fields it lists, for at most 30 days; an expired ack fails, and an ack for a row
that no longer needs it fails too, so the ledger only shrinks.

    python tests/test_pdufa_publish_gate.py
"""
import datetime as dt
import io
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from date_quote_match import norm  # noqa: E402

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_publish_gate_ack.json")
OPEN = ("Upcoming", "Under review", "Awaiting")
OPEN_LC = tuple(x.lower() for x in OPEN)
MAX_ACK_DAYS = 30
APP_TYPES = ("NDA", "BLA", "sNDA", "sBLA")
FIELDS = ("source_url", "source_quote", "app_type", "app_type_quote", "filed_indication", "indication_quote",
          "verified_at")

NEWSWIRES = ("businesswire.com", "globenewswire.com", "prnewswire.com", "accessnewswire.com", "accesswire.com")
# Sponsor domains by ticker, for rows cited to the company's own site. Add the domain when a row cites a
# sponsor page; an unknown host fails, so a look-alike or a blog cannot slip in.
SPONSOR_HOSTS = {
    "UNCY": ("unicycive.com",),
    "VRTX": ("vrtx.com",),
    "GILD": ("gilead.com",),
    "RHHBY": ("gene.com", "roche.com"),
    # 2026-12-24 (OMW): Regeneron states target action dates in its own results releases
    "REGN": ("regeneron.com",),
    "HNSBF": ("hansabiopharma.com",),
    "CAMRF": ("camurus.com",),
    "NVO": ("novonordisk.com",),
    # 2026-12-11 (OMW sweep): rows cited to these sponsors' own release pages
    "GOSS": ("gossamerbio.com",),
    "TGTX": ("tgtherapeutics.com",),
    "MRK": ("merck.com",),
    "OTSKY": ("otsuka-us.com",),
    "UTHR": ("unither.com",),
    "ORGO": ("organogenesis.com",),
    "SGIOY": ("shionogi.com",),
    # 2026-12-11: relacorilant goal-date extension cited to Corcept's own investor site
    "CORT": ("corcept.com",),
    # 2026-12-13 (OMW sweep): Orpathys + Tagrisso NDA cited to AstraZeneca's own release
    "AZN": ("astrazeneca.com",),
    # 2026-12-26 (OMW 2027 mining): zasocitinib NDA cited to Takeda's own release
    "TAK": ("takeda.com",),
    # 2027-01-01 (OMW 2027 mining): MIUDELLA sNDA (PDUFA Q2 2027) cited to Organon's own release
    "OGN": ("organon.com",),
}

SUPP = re.compile(r"\bs(?:nda|bla)s?\b|\bsupplemental\s+(?:nda|bla|new drug application|biologics? license application)", re.I)
NDA = re.compile(r"\bs?ndas?\b|\bnew drug applications?\b", re.I)
BLA = re.compile(r"\bs?blas?\b|\bbiologics? license applications?\b", re.I)
STOP = {"and", "the", "for", "with", "from", "after", "adults", "adult", "patients", "children", "aged", "older",
        "years", "lower", "doses", "full", "approval", "accelerated", "line", "in", "or", "of", "to", "a", "an",
        # generic medical words: a shared "disease" or "cancer" says nothing about whether the label matches
        "disease", "diseases", "cancer", "cancers", "syndrome", "treatment", "treat", "treating", "tumor", "tumors",
        "disorder", "disorders", "infection", "infections", "chronic", "acute", "advanced", "metastatic",
        "relapsed", "refractory", "therapy", "people", "certain", "use", "who", "have", "has", "been", "not",
        "previously", "received", "patient", "first", "second", "third", "fourth", "adding", "ages"}
GOV_HOSTS = ("sec.gov", "fda.gov", "federalregister.gov", "regulations.gov")
MAX_VERIFIED_AGE_DAYS = 365


def eastern_today():
    try:
        from site_dates import eastern_today as et
        return et()
    except Exception:  # noqa: BLE001
        return (dt.datetime.utcnow() - dt.timedelta(hours=5)).date()


def load_rows(path=DATASET):
    src = io.open(path, encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def host_ok(url, ticker):
    u = urlparse(str(url or ""))
    if u.scheme != "https" or not u.hostname:
        return False
    h = u.hostname.lower()
    doms = GOV_HOSTS + NEWSWIRES + SPONSOR_HOSTS.get(str(ticker or "").upper(), ())
    return any(h == d or h.endswith("." + d) for d in doms)


def type_matches(app_type, quote):
    q = quote or ""
    if app_type in ("sNDA", "sBLA"):
        base = NDA if app_type == "sNDA" else BLA
        return bool(SUPP.search(q)) and bool(base.search(q))
    base = NDA if app_type == "NDA" else BLA
    if not base.search(q):
        return False
    # an original application's quote must not call it a supplement
    return not SUPP.search(q)


def words(s):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-]{2,}", norm(s)) if w not in STOP}


def problems(r, today):
    """Missing-or-wrong field name -> message, for one open PDUFA row."""
    d = r.get("_d") or {}
    out = {}
    if not host_ok(d.get("source_url"), r.get("t")):
        out["source_url"] = "source_url is not an https primary source (sec.gov/fda.gov, a newswire, or the sponsor's own domain): %r" % d.get("source_url")
    for k in ("evidence_source_url", "app_type_source_url", "indication_source_url"):
        # 2026-12-31: pdufa_evidence.py --verify re-reads a quote on its own record when the row names one
        # (app_type_source_url / indication_source_url), so those pages meet the same primary-source rule.
        ev = d.get(k)
        if ev and not host_ok(ev, r.get("t")):
            out[k] = "%s is not an https primary source: %r" % (k, ev)
    if not str(d.get("source_quote") or "").strip():
        out["source_quote"] = "no source_quote"
    at, atq = d.get("app_type"), str(d.get("app_type_quote") or "").strip()
    if at not in APP_TYPES:
        out["app_type"] = "app_type %r is not one of %s" % (at, "/".join(APP_TYPES))
    if not atq:
        out["app_type_quote"] = "no app_type_quote"
    elif at in APP_TYPES and not type_matches(at, atq):
        out["app_type_quote"] = "app_type_quote does not name a %s: %r" % (at, atq[:120])
    fi, iq = str(d.get("filed_indication") or "").strip(), str(d.get("indication_quote") or "").strip()
    if not fi:
        out["filed_indication"] = "no filed_indication"
    elif len(fi) > 120:
        out["filed_indication"] = "filed_indication longer than 120 characters"
    if not iq:
        out["indication_quote"] = "no indication_quote"
    elif fi and not (words(fi) & words(iq)):
        out["indication_quote"] = "indication_quote shares no word with filed_indication %r" % fi
    va = str(d.get("verified_at") or "").strip()
    try:
        vd = dt.date.fromisoformat(va)
        if vd > today:
            out["verified_at"] = "verified_at %s is in the future" % va
        elif (today - vd).days > MAX_VERIFIED_AGE_DAYS:
            out["verified_at"] = "verified_at %s is more than %d days old; re-read the source" % (va, MAX_VERIFIED_AGE_DAYS)
    except ValueError:
        out["verified_at"] = "no verified_at (ISO day YYYY-MM-DD): %r" % va
    return out


def run(rows=None, acks=None, today=None):
    today = today or eastern_today()
    rows = load_rows() if rows is None else rows
    if acks is None:
        acks = json.load(io.open(ACK, encoding="utf-8")).get("acks", {}) if os.path.exists(ACK) else {}
    fails, acked, passing = [], [], 0
    open_ids = set()
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st") or "").strip().lower() not in OPEN_LC:
            continue
        open_ids.add(r["id"])
        p = problems(r, today)
        a = acks.get(r["id"])
        if a:
            try:
                until = dt.date.fromisoformat(str(a.get("until", ""))[:10])
            except ValueError:
                until = None
            if not str(a.get("reason") or "").strip() or until is None:
                fails.append("%s: ack needs a reason and an until day" % r["id"])
                continue
            if until < today:
                fails.append("%s: ack expired %s (%s)" % (r["id"], until, a.get("reason")))
                continue
            if (until - today).days > MAX_ACK_DAYS:
                fails.append("%s: ack until %s is more than %d days out" % (r["id"], until, MAX_ACK_DAYS))
                continue
            missing = set(a.get("missing") or [])
            if not p:
                fails.append("%s: passes the gate now; remove its ack from _publish_gate_ack.json" % r["id"])
                continue
            left = {k: v for k, v in p.items() if k not in missing}
            if left:
                fails.extend("%s: %s" % (r["id"], v) for v in left.values())
            else:
                acked.append(r["id"])
            continue
        if p:
            fails.extend("%s: %s" % (r["id"], v) for v in p.values())
        else:
            passing += 1
    for k in acks:
        if k not in open_ids:
            fails.append("%s: acked but not an open PDUFA row; remove it from _publish_gate_ack.json" % k)
    return fails, acked, passing


def test_publish_gate():
    fails, acked, passing = run()
    assert not fails, "PDUFA publish gate:\n  " + "\n  ".join(fails)


def test_gate_logic():
    today = dt.date(2026, 12, 6)
    good = {"id": "x", "t": "ABC", "type": "PDUFA", "st": "Upcoming", "_d": {
        "source_url": "https://www.sec.gov/Archives/x.htm", "source_quote": "PDUFA date of March 1, 2027",
        "app_type": "sNDA", "app_type_quote": "accepted its supplemental New Drug Application (sNDA)",
        "filed_indication": "Atopic dermatitis in infants", "indication_quote": "for infants with atopic dermatitis",
        "verified_at": "2026-12-06"}}
    assert run([good], {}, today)[0] == []
    bad = json.loads(json.dumps(good))
    bad["_d"]["app_type"] = "NDA"  # a supplement called an original NDA
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["source_url"] = "https://clinicaltrials.gov/study/NCT1"
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["source_url"] = "https://www.stocktitan.net/news/x"
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["indication_quote"] = "for the treatment of plaque psoriasis"
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    del bad["_d"]["filed_indication"]
    ack = {"x": {"missing": ["filed_indication"], "reason": "r", "until": "2026-12-20"}}
    assert run([bad], ack, today)[0] == []
    assert run([bad], {"x": dict(ack["x"], until="2026-12-01")}, today)[0]  # expired
    assert run([bad], {"x": dict(ack["x"], until="2027-02-01")}, today)[0]  # too far out
    assert run([good], ack, today)[0]  # stale ack
    bad = json.loads(json.dumps(good))
    bad["_d"]["source_url"] = "http://www.sec.gov/Archives/x.htm"  # not https
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["source_url"] = "https://www.example.gov/x"  # a .gov outside the list
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["verified_at"] = "2025-11-01"  # stale
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["verified_at"] = "2026-12-06garbage"
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["filed_indication"] = "Chronic kidney disease"
    bad["_d"]["indication_quote"] = "for patients with chronic liver disease"  # only generic words shared
    assert run([bad], {}, today)[0]
    bad = json.loads(json.dumps(good))
    bad["_d"]["evidence_source_url"] = "https://www.stocktitan.net/x"
    ack = {"x": {"missing": ["source_url"], "reason": "r", "until": "2026-12-20"}}
    assert run([bad], ack, today)[0]  # a source_url ack does not excuse evidence_source_url
    bad = json.loads(json.dumps(good))
    bad["_d"]["app_type_source_url"] = "https://www.stocktitan.net/y"
    assert run([bad], {}, today)[0]  # a quote's own record meets the same rule
    bad = json.loads(json.dumps(good))
    bad["_d"]["indication_source_url"] = "http://www.fda.gov/z"
    assert run([bad], {}, today)[0]  # https only
    lower = dict(good, st="upcoming")
    lower["_d"] = {}
    assert run([lower], {}, today)[0]  # status case does not hide a row
    closed = dict(good, st="Approved")
    closed["_d"] = {}
    assert run([closed], {}, today)[0] == []


if __name__ == "__main__":
    test_gate_logic()
    f, a, p = run()
    print("PDUFA publish gate: %d open rows pass, %d acked (gaps listed in _publish_gate_ack.json), %d failures"
          % (p, len(a), len(f)))
    for x in f:
        print("  FAIL " + x)
    sys.exit(1 if f else 0)

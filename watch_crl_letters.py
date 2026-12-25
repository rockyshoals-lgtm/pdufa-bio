# -*- coding: utf-8 -*-
"""watch_crl_letters.py -- hear when the FDA posts the letter behind a complete response the site dated from a release.

2026-12-25 (OMW, coordinator): Vanda (Dec 11), Camurus (Dec 18) and Hansa (Dec 18) announced complete response letters
before the FDA released them, so each decision page carries the company's announcement day (`decision_date_unsourced`).
The FDA's own letters arrive later in its CRL release (openFDA transparency/crl), which build_crl_dataset.py commits to
pdufa_site_src/crl/data/crl-letters.json on each rebuild. Until now a hand recheck found them.

This reads that committed file (no network). For every decided CRL row whose day came from the company
(`decision_date_unsourced`) within --lookback days, it looks for an FDA letter dated from 30 days before the page's day to
3 days after it, from the same applicant (a name word of 4+ letters shared by the row's company and the letter's
company) or for the same application number. Each match is a LEAD: the letter's date, number and PDF, so the page can be
re-dated to the FDA's day, cite the letter and drop the unsourced flag. A lead is never published: it goes to
quarantine_leads.py (one HELD issue to verify by hand); its row id is "crlletter:{row id}", which no dataset row
carries, so nothing on the site is held. Non-events are acked in _crl_letter_watch_ack.json with a reason.
Times: openFDA letter dates are the FDA's calendar dates (Eastern, RULE 1).

    python watch_crl_letters.py [--lookback 180] [--list]
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
LETTERS = os.path.join(SITE, "crl", "data", "crl-letters.json")
APPROVALS = os.path.join(HERE, "_fda_approvals_months.json")
ACK = os.path.join(HERE, "_crl_letter_watch_ack.json")
GENERIC = {"inc", "ltd", "plc", "corp", "corporation", "company", "pharma", "pharmaceuticals", "pharmaceutical",
           "therapeutics", "biopharma", "biosciences", "bioscience", "biotherapeutics", "holdings", "group",
           "limited", "international", "medical", "health", "healthcare", "sciences", "life", "the", "and", "labs",
           "laboratories", "global", "america", "usa", "biologics", "biotech", "oncology"}

try:
    from quarantine_leads import emit as _emit_lead
except Exception:  # noqa: BLE001
    def _emit_lead(*_a, **_k):
        return None


def eastern_today():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date()
    except Exception:
        return (dt.datetime.utcnow() - dt.timedelta(hours=4)).date()


def words(s):
    return {w for w in re.findall(r"[a-z]{4,}", str(s or "").lower()) if w not in GENERIC}


def appnums(s):
    return {re.sub(r"\D", "", x).lstrip("0") for x in re.findall(r"\b(?:NDA|BLA|ANDA)\s*0*\d{5,6}\b", str(s or ""), re.I)}


def watch_list(rows, today, lookback):
    out = []
    for r in rows:
        d = r.get("_d") or {}
        if (r.get("type") == "PDUFA" and r.get("st") == "Decided" and str(r.get("oc") or "").upper() == "CRL"
                and d.get("decision_date_unsourced") in (True, "True")):
            try:
                day = dt.date.fromisoformat(str(r.get("d")))
            except ValueError:
                continue
            if (today - day).days <= lookback:
                out.append((r, day))
    return out


def matches(r, day, letters):
    d = r.get("_d") or {}
    co = words(r.get("company"))
    an = appnums(" ".join(str(d.get(k) or "") for k in ("app_number", "application", "app_type_quote")))
    out = []
    for L in letters:
        try:
            ld = dt.date.fromisoformat(str(L.get("letter_date")))
        except ValueError:
            continue
        if not (day - dt.timedelta(days=30) <= ld <= day + dt.timedelta(days=3)):
            continue
        same_app = bool(an & appnums(L.get("application_numbers")))
        same_co = bool(co & (words(L.get("company_name_as_printed")) | words(L.get("company_group"))))
        if same_app or same_co:
            out.append((L, "application number" if same_app else "applicant name"))
    return out


def approval_watch_list(rows, today, lookback=120):
    """Decided approvals of the last `lookback` days whose day came from a company release or an FDA notice rather than
    the FDA's approval letter: they are re-checked against Drugs@FDA's letters as they arrive."""
    out = []
    for r in rows:
        d = r.get("_d") or {}
        if r.get("type") != "PDUFA" or r.get("st") != "Decided" or str(r.get("oc") or "") != "Approved":
            continue
        src = str(d.get("decision_source_url") or "")
        if not (d.get("decision_date_unsourced") in (True, "True") or re.match(r"https://(www\.)?fda\.gov/", src)):
            continue
        day = str(d.get("fda_action_date") or r.get("dcd") or "")[:10]
        try:
            dd = dt.date.fromisoformat(day)
        except ValueError:
            continue
        if (today - dd).days <= lookback:
            out.append((r, dd))
    return out


def name_terms(r):
    d = r.get("_d") or {}
    words_ = re.findall(r"[A-Za-z][A-Za-z\-]{5,}", " ".join(str(x or "") for x in (r.get("name"), d.get("brand"),
                                                                                   d.get("inn"), d.get("generic"))))
    stop = {"approval", "approved", "injection", "tablets", "capsules", "phase", "pediatric", "patients", "indication",
            "supplement", "treatment", "disease", "cancer", "adjuvant", "therapy", "subcutaneous", "intravenous"}
    return {w.lower() for w in words_ if w.lower() not in stop}


def approval_matches(r, day, items):
    d = r.get("_d") or {}
    an = appnums(d.get("app_number"))
    terms = name_terms(r)
    out = []
    for it in items:
        try:
            ld = dt.date.fromisoformat(str(it.get("date")))
        except ValueError:
            continue
        if not (day - dt.timedelta(days=10) <= ld <= day + dt.timedelta(days=10)):
            continue
        same_app = bool(an & appnums(str(it.get("app") or "").replace("NDA", "NDA ").replace("BLA", "BLA ")))
        names = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-]{5,}", f"{it.get('brand')} {it.get('generic')}")}
        if same_app or (terms & names):
            out.append((it, "application number" if same_app else "drug name"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lookback", type=int, default=180)
    ap.add_argument("--list", action="store_true", help="print the watch list and match nothing")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1].replace("\x00", ""))
    today = eastern_today()
    wl = watch_list(rows, today, a.lookback)
    meta_rows = json.load(io.open(LETTERS, encoding="utf-8"))
    letters = meta_rows.get("rows", [])
    newest = max((str(L.get("letter_date") or "") for L in letters), default="")
    print(f"CRL letter watch: {len(wl)} decided CRL(s) dated from a company release in the last {a.lookback} days; "
          f"FDA release holds {len(letters)} letters, newest dated {newest}")
    if a.list:
        for r, day in wl:
            print(f"   {r['id']}  {day}  {r.get('company')}")
        return 0
    ack = set(json.load(io.open(ACK, encoding="utf-8")).get("acked", [])) if os.path.exists(ACK) else set()
    leads = 0
    for r, day in wl:
        found = [(L, why) for L, why in matches(r, day, letters)
                 if f"crl:{r['id']}|{L.get('letter_pdf')}" not in ack]
        if not found:
            print(f"   waiting: {r['id']} ({r.get('company')}, page day {day}): no FDA letter in the release yet")
            continue
        for L, why in found:
            key = f"crl:{r['id']}|{L.get('letter_pdf')}"
            text = (f"FDA letter dated {L.get('letter_date')} ({L.get('application_numbers')}, "
                    f"{L.get('company_name_as_printed')}; matched on {why}) for {r['id']}, page day {day}. "
                    f"{L.get('letter_pdf')}")
            print(f"   LEAD {text}\n      ack key: {key}")
            _emit_lead("crl_letter_watch", f"crlletter:{r['id']}", key, text)
            leads += 1
    # approvals: Drugs@FDA letters (openFDA drugsfda, committed by the rebuild in _fda_approvals_months.json)
    items = []
    if os.path.exists(APPROVALS):
        for v in json.load(io.open(APPROVALS, encoding="utf-8")).values():
            items += (v or {}).get("items", []) if isinstance(v, dict) else []
    aw = approval_watch_list(rows, today)
    print(f"approval letter watch: {len(aw)} approval(s) dated from a release or an FDA notice in the last 120 days; "
          f"Drugs@FDA holds {len(items)} approval records")
    for r, day in aw:
        found = approval_matches(r, day, items)
        same = [it for it, _w in found if str(it.get("date")) == day.isoformat()]
        if same:
            print(f"   matches Drugs@FDA: {r['id']} ({day}) {same[0].get('app')} {same[0].get('sub') or ''}")
            continue
        new = [(it, w) for it, w in found if f"appr:{r['id']}|{it.get('app')}|{it.get('sub')}|{it.get('date')}" not in ack]
        if not new:
            print(f"   waiting: {r['id']} ({r.get('company')}, page day {day}): no Drugs@FDA approval record yet")
            continue
        for it, why in new:
            key = f"appr:{r['id']}|{it.get('app')}|{it.get('sub')}|{it.get('date')}"
            text = (f"Drugs@FDA approval {it.get('app')} {it.get('sub') or ''} dated {it.get('date')} ({it.get('brand')}; "
                    f"matched on {why}) for {r['id']}, page day {day}. {it.get('letter') or ''}")
            print(f"   LEAD {text}\n      ack key: {key}")
            _emit_lead("crl_letter_watch", f"crlletter:{r['id']}", key, text)
            leads += 1
    print("not covered: device decisions (the FDA publishes PMA approvals, not not-approvable letters; NovoCure's "
          "Optune Mya letter of Nov 2026 is not public), and CBER products, which Drugs@FDA does not list")
    return 1 if leads else 0


if __name__ == "__main__":
    sys.exit(main())

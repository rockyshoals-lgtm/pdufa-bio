# -*- coding: utf-8 -*-
"""CI guard: a conference page's "Key dates" are the organiser's own, as read, and nothing else.

WHY (2026-11-28): "asco 2027" sat at Bing position 7.5 with 0 clicks while Copilot cited asco.org for the
same question. People searching a meeting months ahead want its calendar: when abstracts are due, when the
titles post, when the embargo lifts. conferences.json now carries that calendar (key_dates) for the editions
where the organiser's key dates page ("Dates to Know" at ASCO, "Key Dates" at AACR; key_dates_page, plus an
optional per-entry source/source_page when the calendar spans two organiser pages) was read, and build_conference_pages.py / build_conference_faq.py
render it. A wrong date here is worse than none, so this holds:

  1. every key_dates list names its source on the organiser's own host and the day it was read;
  2. every entry with an exact date (iso) says that same day in its own words; an entry the organiser gave
     only as part of a month ("Late May 2027") carries no iso and no day number, and one given only as a
     week ("Week of March 22, 2027") carries no iso and names a real day before the meeting ends;
  3. no key date falls after the meeting ends, and the "meeting" entry is the meeting's own start;
  4. the live page shows every entry, and its FAQ answers the release question where there is one;
  5. a conference without key_dates shows no Key dates section.

Plants (each must FAIL): PLANT=iso (one exact date moved a day), PLANT=render (the section dropped from a page).

    python tests/test_conference_key_dates.py
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402
MONF = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December"]
KINDS = {"submission_open", "submission_deadline", "lba_deadline", "notify", "titles", "embargo", "release",
         "lba_release", "preview", "meeting"}


def slug(code):
    return code.replace(" ", "-")


def host(u):
    h = urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def shown_edition(confs, today):
    """{code: the edition /conference/{CODE} shows}: build_conference_pages.py's rule, the first edition whose end is
    today or later. A code with no such edition is absent, and its past editions are held to the page as before.
    2026-12-07: ESMO Asia 2026 ended Dec 6 (ET); the page rolled to the 2027 edition, which has no key dates yet,
    and this guard still held the page to the 2026 calendar, blocking the 11:04 UTC rebuild."""
    out = {}
    for c in sorted(confs, key=lambda x: x["start"]):
        if c["end"] >= today and c["code"] not in out:
            out[c["code"]] = c
    return out


def test_conference_key_dates():
    plant = os.environ.get("PLANT", "")
    confs = json.load(io.open(os.path.join(HERE, "conferences.json"), encoding="utf-8"))["conferences"]
    with_kd = [c for c in confs if c.get("key_dates")]
    assert with_kd, "no conference carries key_dates; the guard has nothing to hold"
    if plant == "iso":
        k = next(k for k in with_kd[0]["key_dates"] if k.get("iso") and k["kind"] != "meeting")
        k["iso"] = (dt.date.fromisoformat(k["iso"]) + dt.timedelta(days=1)).isoformat()
    shown = shown_edition(confs, eastern_today().isoformat())
    bad = []
    for c in with_kd:
        tag = f'{c["code"]} {c["start"][:4]}'
        src = c.get("key_dates_source") or ""
        # 2026-12-27: a row whose organiser link moved to a second organiser-owned page (DDW to AASLD's DDW 2027 page,
        # ACC to its acc.org ACC.27 PDF) names the host its key dates were read on in organiser_hosts: bare host names.
        extra = c.get("organiser_hosts") or []
        if not isinstance(extra, list) or any(not isinstance(h, str) or "/" in h or ":" in h or "." not in h
                                              for h in extra):
            bad.append(f"{tag}: organiser_hosts {extra!r} is not a list of bare host names")
            extra = []
        hosts = {host(c.get("source") or "")} | {h.lower()[4:] if h.lower().startswith("www.") else h.lower()
                                                 for h in extra}
        if not src or host(src) not in hosts:
            bad.append(f"{tag}: key_dates_source {src!r} is not on the organiser's host ({c.get('source')})")
        try:
            dt.date.fromisoformat(c.get("key_dates_read") or "")
        except ValueError:
            bad.append(f"{tag}: key_dates_read {c.get('key_dates_read')!r} is not a date")
        pname = c.get("key_dates_page", "Dates to Know")
        if not isinstance(pname, str) or not (3 <= len(pname) <= 40) or "<" in pname:
            bad.append(f"{tag}: key_dates_page {pname!r} is not the organiser's page title")
        for k in c["key_dates"]:
            when, what, iso, kind = k.get("when") or "", k.get("what") or "", k.get("iso"), k.get("kind")
            if not when or not what or kind not in KINDS:
                bad.append(f"{tag}: incomplete entry {k}")
                continue
            if k.get("source"):                          # an entry read from a second organiser page
                sp = k.get("source_page")
                if host(k["source"]) not in hosts:
                    bad.append(f"{tag}: {what!r} source {k['source']!r} is not on the organiser's host")
                if not isinstance(sp, str) or not (3 <= len(sp) <= 40) or "<" in sp:
                    bad.append(f"{tag}: {what!r} source_page {sp!r} is not the organiser's page title")
            if iso:
                d = dt.date.fromisoformat(iso)
                said = re.match(rf"^{MONF[d.month - 1]} {d.day}\b(?:-\d+)?, {d.year}\b", when)
                if not said:
                    bad.append(f"{tag}: {what!r} says {when!r} but carries {iso}")
                if iso > c["end"]:
                    bad.append(f"{tag}: {what!r} ({iso}) falls after the meeting ends ({c['end']})")
                if kind == "meeting" and iso != c["start"]:
                    bad.append(f"{tag}: the meeting entry ({iso}) is not the meeting's start ({c['start']})")
            elif re.match(r"^Week of ", when):           # the organiser names a week, not a day (EULAR)
                wk = re.match(rf"^Week of ({'|'.join(MONF)}) (\d{{1,2}}), (20\d\d)$", when)
                try:
                    wd = dt.date(int(wk.group(3)), MONF.index(wk.group(1)) + 1, int(wk.group(2))) if wk else None
                except ValueError:
                    wd = None
                if wd is None:
                    bad.append(f"{tag}: {when!r} is not 'Week of Month D, YYYY'")
                elif wd.isoformat() > c["end"]:
                    bad.append(f"{tag}: {what!r} ({when}) falls after the meeting ends ({c['end']})")
            elif re.search(r"\b\d{1,2},? 20\d\d\b", when):
                bad.append(f"{tag}: {when!r} names a day but carries no iso")

        page = os.path.join(SITE, "conference", slug(c["code"]), "index.html")
        if not os.path.exists(page):
            continue                                     # a past edition with no page of its own
        if shown.get(c["code"], c) is not c:
            continue                                     # a past edition: its code's page now shows the next one
        doc = html.unescape(io.open(page, encoding="utf-8", errors="replace").read())
        if plant == "render" and c is next(x for x in with_kd if shown.get(x["code"], x) is x):
            doc = doc.replace(f"Key dates for {tag}", "")
        if f"Key dates for {tag}" not in doc:
            bad.append(f"/conference/{slug(c['code'])}: no Key dates section")
        else:
            for nm in [pname] + [k.get("source_page") for k in c["key_dates"] if k.get("source")]:
                if not re.search(rf">{re.escape(str(nm))}</a>(?: page|, | and )", doc):
                    bad.append(f"/conference/{slug(c['code'])}: the source note does not name the organiser's {nm!r} page")
            for k in c["key_dates"]:
                if k["when"] not in doc:
                    bad.append(f"/conference/{slug(c['code'])}: key date {k['when']!r} not shown")
        if any(k["kind"] == "release" for k in c["key_dates"]) and f"When are {tag} abstracts released?" not in doc:
            bad.append(f"/conference/{slug(c['code'])}: FAQ does not answer when abstracts are released")
        if any(k["kind"] == "lba_release" for k in c["key_dates"]) and \
                f"When are {tag} late-breaking abstracts released?" not in doc:
            bad.append(f"/conference/{slug(c['code'])}: FAQ does not answer when late-breaking abstracts are released")

    for c in confs:
        if c.get("key_dates"):
            continue
        page = os.path.join(SITE, "conference", slug(c["code"]), "index.html")
        if os.path.exists(page) and "Key dates for " in io.open(page, encoding="utf-8", errors="replace").read():
            if not any(x.get("key_dates") and x["code"] == c["code"] for x in confs):
                bad.append(f"/conference/{slug(c['code'])}: shows Key dates with none in conferences.json")
    assert not bad, "conference key dates:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_conference_key_dates()
    print("OK")

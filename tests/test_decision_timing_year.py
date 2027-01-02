# -*- coding: utf-8 -*-
"""CI guard: the running count of early, on-time and late decisions is what the dataset says, and reads honestly small.

2027-01-01. /research/fda-decision-timing/<year> and the one-line copies of it on the decision pages are recounted here
from api/v1/dataset.mjs with code that shares nothing with the builder except the site's paths. Fails if:

  1. the page's three numbers, its lede or its CSV differ from the recount, or a counted row has no FDA record;
  2. a decision the dataset holds for the year is on the page neither as counted, nor waiting, nor unmeasurable;
  3. the count prints a percentage below MIN_SHARE decisions, or zero decisions read as anything but zero;
  4. /decisions, today, this week or this month carry a different count;
  5. a decision is put in a year by its announcement day when the FDA's own day falls in another year;
  6. the size-by-size table of a finished year does not add up, or its newest line is not the current count.

    python tests/test_decision_timing_year.py      (PLANT=1 adds a made-up early decision to the recount; must FAIL)
"""
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
HUB = os.path.join(SITE, "research", "fda-decision-timing")
FDA = re.compile(r"^https://(www\.)?(fda\.gov|accessdata\.fda\.gov|download\.open\.fda\.gov)/")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FIX = "python build_decision_timing_year.py && python build_decision_timing_year.py --links"


def text(path):
    d = io.open(path, encoding="utf-8", errors="replace").read()
    d = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", d)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", d)))


def years():
    return sorted(int(y) for y in os.listdir(HUB) if re.match(r"^20\d\d$", y)
                  and os.path.exists(os.path.join(HUB, y, "index.html")))


def recount(year):
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    counted, other = {}, []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st")).lower() != "decided":
            continue
        d = r.get("_d") or {}
        fda = d.get("fda_action_date") or ""
        if (fda if ISO.match(fda) else str(r.get("dcd") or ""))[:4] != str(year):
            continue
        slug = f'{r["t"].upper()}-{r["dcd"]}'
        page = os.path.join(SITE, "fda-decision", slug, "index.html")
        ok = (r.get("dp", "day") == "day" and ISO.match(fda) and ISO.match(str(r.get("d")))
              and not d.get("goal_unsourced") and not d.get("decision_date_unsourced")
              and FDA.match(d.get("fda_action_source_url") or "") and os.path.exists(page))
        if ok:
            delta = (dt.date.fromisoformat(fda) - dt.date.fromisoformat(r["d"])).days
            counted.setdefault((d.get("fda_action_record") or slug, fda), []).append((slug, delta))
        else:
            other.append(r)
    deltas = [v[0][1] for v in counted.values()]
    if os.environ.get("PLANT"):
        deltas.append(-5)
    return deltas, counted, other


def check_year(year, newest):
    bad = []
    p = os.path.join(HUB, str(year), "index.html")
    raw, t = io.open(p, encoding="utf-8").read(), text(p)
    deltas, counted, other = recount(year)
    n, e = len(deltas), sum(1 for x in deltas if x < 0)
    o, l_ = sum(1 for x in deltas if x == 0), sum(1 for x in deltas if x > 0)
    for k, v in (("early", e), ("on", o), ("late", l_)):
        m = re.search(rf'data-run="{k}"><b>(\d+)</b>', raw)
        if not m or int(m.group(1)) != v:
            bad.append(f"{year}: the page's {k} tile reads {m.group(1) if m else 'nothing'}, the dataset gives {v}")
    want = (f"no {year} FDA decision has been counted yet: 0 early, 0 on the goal date, 0 late" if not n else
            f"{e} came before the PDUFA goal date, {o} on it and {l_} after it")
    if want not in t:
        bad.append(f"{year}: the lede does not say {want!r}")
    shown = set(re.findall(r'<tr data-slug="([^"]+)"', raw))
    slugs = {v[0][0] for v in counted.values()}
    if shown != slugs:
        bad.append(f"{year}: rows differ from the dataset: {sorted(shown ^ slugs)}")
    for r in other:
        if f'<b>{r["t"]}</b>' not in raw:
            bad.append(f'{year}: {r["t"]} {r.get("dcd")} was decided and is neither counted nor listed as left out')
    lede = re.search(r'data-run="lede">(.*?)</div>', raw, re.S).group(1)
    from build_decision_timing_year import MIN_SHARE
    if n < MIN_SHARE and "%" in lede:
        bad.append(f"{year}: a percentage from {n} decisions in the lede")
    with io.open(os.path.join(HUB, f"fda-decision-timing-{year}.csv"), encoding="utf-8") as fh:
        cs = list(csv.DictReader(fh))
    if sorted(int(c["margin_days"]) for c in cs) != sorted(deltas):
        bad.append(f"{year}: the CSV's margins differ from the dataset's")
    for c in cs:
        if not FDA.match(c["fda_record_url"]):
            bad.append(f'{year}: {c["ticker"]} is counted without an FDA record')
    if year == newest:
        said = f"{e} came before the PDUFA goal date, {o} on it and {l_} after it" if n else \
            f"No {year} decision has been counted against its goal date yet."
        for rel in ("decisions", "fda-decisions-today", "fda-approval-decisions-this-week", "fda-this-month"):
            q = os.path.join(SITE, rel, "index.html")
            if not os.path.exists(q):
                continue
            m = re.search(r"<!--TIMINGRUN:BEGIN-->(.*?)<!--TIMINGRUN:END-->", io.open(q, encoding="utf-8").read(), re.S)
            got = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
            if said not in got:
                bad.append(f"/{rel} says {got[:120]!r}, the count is {said!r}")
    return bad


def check_words():
    """The sentence at zero, at two and above the threshold, and the year an action belongs to."""
    import build_decision_timing_year as Y
    from build_early_decisions import act_day
    bad = []

    def D(deltas, waiting=0):
        c = [{"delta": x, "drug": f"Drug{i}", "ticker": "AAA"} for i, x in enumerate(deltas)]
        return {"counted": c, "n": len(c), "early": sum(x < 0 for x in deltas), "on": sum(x == 0 for x in deltas),
                "late": sum(x > 0 for x in deltas), "waiting": [{}] * waiting}
    zero, two = Y.headline(D([]), 2027, "2027-01-05"), Y.headline(D([-3, -1], 1), 2027, "2027-01-20")
    many = Y.headline(D([-2] * Y.MIN_SHARE), 2027, "2027-06-01")
    if "0 early, 0 on the goal date, 0 late" not in zero or "%" in zero:
        bad.append(f"zero decisions read: {zero}")
    if "%" in two or "2 came before" not in two or "1 more decision has been announced" not in two:
        bad.append(f"two decisions read: {two}")
    if "100%" not in many:
        bad.append(f"{Y.MIN_SHARE} decisions read: {many}")
    if act_day({"dcd": "2027-01-04", "_d": {"fda_action_date": "2026-12-31"}}) != "2026-12-31":
        bad.append("a December 31 action announced in January is not dated by the FDA's day")
    return bad


def check_versions():
    bad = []
    f = os.path.join(HUB, "versions.json")
    for y, rows in json.load(io.open(f, encoding="utf-8"))["years"].items():
        for r in rows:
            if r["early"] + r["on"] + r["late"] != r["n"]:
                bad.append(f"versions.json {y} {r['date']}: {r} does not add up")
        if [r["date"] for r in rows] != sorted(r["date"] for r in rows):
            bad.append(f"versions.json {y}: dates out of order")
        p = os.path.join(HUB, f"fda-decision-timing-{y}.csv")
        with io.open(p, encoding="utf-8") as fh:
            m = [int(c["margin_days"]) for c in csv.DictReader(fh)]
        if rows and (rows[-1]["n"], rows[-1]["early"]) != (len(m), sum(1 for x in m if x < 0)):
            bad.append(f"versions.json {y}: newest line {rows[-1]} is not the current count ({len(m)})")
    t = text(os.path.join(HUB, "index.html"))
    if "2026 is a finished year" not in t or "/research/fda-decision-timing/2027" not in io.open(
            os.path.join(HUB, "index.html"), encoding="utf-8").read():
        bad.append("the 2026 page does not say the year is finished, or does not link the running count")
    return bad


def main():
    ys = years()
    if not ys:
        print("FAIL test_decision_timing_year: no running-count page is built; fix: " + FIX)
        return 1
    bad = check_words() + check_versions()
    for y in ys:
        bad += check_year(y, ys[-1])
    if bad:
        print(f"FAIL test_decision_timing_year: {len(bad)} problem(s); fix: {FIX}")
        for b in bad[:20]:
            print("   " + b)
        return 1
    print(f"OK -- running count for {ys} matches the dataset on the page, in the CSV and on the decision pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())

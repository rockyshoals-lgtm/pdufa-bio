# -*- coding: utf-8 -*-
"""CI guard: the facts other sites quote most are on their pages in quotable form, and each is still true.

2027-01-01, inject_quotable.py, build_date_changes.py, build_runup_by_year.py. Fails if:
  1. a quote in quotable_letters.json is not, word for word, in the FDA's released letter, or its page lacks it;
  2. a disease-area row's approval figure is not the product of its four stage rates (a mistyped number), or the page
     or its CSV carries a different figure;
  3. /pdufa-date-changes states its counts without the day they are as of, or without its citation box;
  4. /runup-by-year's newest size is not the study's current size;
  5. a /decisions page still says hundreds of its records are unverified while every record links a source.

    python tests/test_quotable.py      (PLANT=quote | rate | size | decided must each FAIL)
"""
import csv
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import inject_quotable as Q  # noqa: E402

PLANT = os.environ.get("PLANT", "")


def read(rel):
    p = os.path.join(SITE, *rel.split("/"))
    return io.open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def text(d):
    d = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", d)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", d)))


def main():
    bad = []
    texts = Q.corpus()
    for L in json.load(io.open(Q.LETTERS, encoding="utf-8"))["letters"]:
        q = L["quote"] + (" and more" if PLANT == "quote" else "")
        if q not in texts.get(L["file"], ""):
            bad.append(f'{L["page"]}: the FDA letter {L["file"]} does not contain the quote word for word')
        for n in re.findall(r"\d[\d.,]*", L["plain"]):
            if n.rstrip(".,") not in L["quote"]:
                bad.append(f'{L["page"]}: our sentence gives {n}, which the quote does not')
        doc = read(f'fda-decision/{L["page"]}/index.html')
        if "<!--CRLSRC:END-->" in doc and L["quote"] not in text(doc):
            bad.append(f'/fda-decision/{L["page"]} does not show the quote')

    rows = Q.AREAS + [Q.ALL]
    for r in rows:
        loa = r[1] * r[2] * r[3] * r[4] / 1e6 + (1 if PLANT == "rate" else 0)
        if abs(loa - r[5]) > 0.1:
            bad.append(f"{r[0]}: {r[5]}% is not the product of its stage rates ({loa:.2f}%)")
    page = read("clinical-trial-success-rates/index.html")
    t = text(page)
    if page:
        for r in rows:
            if f"{r[0]} {r[5]:.1f}% {r[2]:.1f}%" not in t:
                bad.append(f"/clinical-trial-success-rates: {r[0]} row missing or different")
        with io.open(os.path.join(SITE, *Q.RATES_CSV.strip("/").split("/")), encoding="utf-8") as fh:
            got = [(c["disease_area"], float(c["phase1_to_approval_pct"])) for c in csv.DictReader(fh)]
        if got != [(r[0], r[5]) for r in rows]:
            bad.append("the success-rate CSV differs from the page's table")

    d = read("pdufa-date-changes/index.html")
    if d and not re.search(r"As of [A-Z][a-z]+ \d{1,2}, \d{4}: \d+ sourced extensions?\.", text(d)):
        bad.append("/pdufa-date-changes: the extension counts carry no as-of date")
    if d and "data-cite" not in d:
        bad.append("/pdufa-date-changes: no citation box")

    st = json.load(io.open(os.path.join(HERE, "runup_study_stats.json"), encoding="utf-8"))
    sizes = json.load(io.open(os.path.join(SITE, "runup-by-year", "versions.json"), encoding="utf-8"))["sizes"]
    cur = st["n_events"] + (1 if PLANT == "size" else 0)
    if sizes[-1]["n"] != cur:
        bad.append(f'/runup-by-year: newest size listed is {sizes[-1]["n"]}, the study holds {cur}')
    page = io.open(os.path.join(SITE, "runup-by-year", "index.html"), encoding="utf-8").read()
    if 'id="sizes"' not in page or f"{cur:,}</td>" not in page:  # hold_size_figures.py once cut the section with its neighbours
        bad.append("/runup-by-year: the list of earlier study sizes is not on the page")
    if [s["date"] for s in sizes] != sorted({s["date"] for s in sizes}):
        bad.append("/runup-by-year: sizes out of order or a day listed twice")

    # goal dates of a running year that the FDA decided in an earlier one: recounted here from the dataset
    src = read("api/v1/dataset.mjs")
    rows = [r for r in json.loads(src[src.index("["):src.rindex("]") + 1]) if r.get("type") == "PDUFA"]
    for path in glob.glob(os.path.join(SITE, "research", "fda-decision-timing", "20[2-9][0-9]", "index.html")):
        y = os.path.basename(os.path.dirname(path))
        raw = io.open(path, encoding="utf-8").read()
        want = {}
        for r in rows:
            x = r.get("_d") or {}
            act = str(x.get("fda_action_date") or r.get("dcd") or "")[:10]
            if (str(r.get("st")).lower() == "decided" and str(r.get("d"))[:4] == y and act[:4] < y and not x.get("goal_unsourced")
                    and re.match(r"https://(www\.)?(accessdata\.|download\.open\.)?fda\.gov/", str(x.get("fda_action_source_url")))):
                want[r["t"]] = ((dt.date.fromisoformat(r["d"]) - dt.date.fromisoformat(act)).days if r.get("dp") == "day" else None)
        if PLANT == "decided" and want:
            want.pop(sorted(want)[0])
        tab = re.search(r'<table data-run="before">(.*?)</table>', raw, re.S)
        got = {}
        for tr in re.findall(r"<tr><td>.*?</tr>", tab.group(1) if tab else "", re.S):
            n = re.search(r"<b>(\d+) days?</b>", tr)
            got[re.search(r"<b>([A-Z.]+)</b>", tr).group(1)] = int(n.group(1)) if n else None
        if got != want:
            bad.append(f"/research/fda-decision-timing/{y}: goal dates already decided read {got}, the dataset gives {want}")
        for t in want:
            if f'data-slug="{t}-' in raw and any(f'data-slug="{t}-{q}' in raw for q in range(2020, int(y))):
                bad.append(f"/research/fda-decision-timing/{y}: {t} is listed as decided earlier and counted too")

    for rel in ("decisions", "decisions/2025", "decisions/2026"):
        if re.search(r"The \d+ unverified records have their outcome", read(rel + "/index.html")):
            bad.append(f"/{rel} still says hundreds of its records are unverified")

    if bad:
        print(f"FAIL test_quotable: {len(bad)} problem(s); fix: python inject_quotable.py (or the page's builder)")
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("OK -- letter quotes match the FDA's text, area rates multiply out, counts carry their date")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""/research/fda-decision-timing/since-2024 recounted from its sources with independent code.

The 2024-2025 rows come from decision_timing_2024_2025.json; the 2026 rows must be exactly the rows the 2026 page
counts (build_early_decisions.collect). The page's headline, year table and late-CRL sentence are recomputed here.
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
PAGE = os.path.join(HERE, "pdufa_site_src", "research", "fda-decision-timing", "since-2024", "index.html")
DATA = os.path.join(HERE, "decision_timing_2024_2025.json")


def _text():
    d = io.open(PAGE, encoding="utf-8").read()
    d = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", d)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", d)))


def _rows():
    from build_early_decisions import collect
    doc = json.load(io.open(DATA, encoding="utf-8"))
    out = []
    for a in doc["actions"]:
        if a.get("excluded"):
            continue
        g, ad = dt.date.fromisoformat(a["goal_in_effect"]), dt.date.fromisoformat(a["action_date"])
        out.append(((ad - g).days, a["outcome"], a["origin"], ad.year, a.get("goal_source_type") or "sponsor"))
    for r in collect(2026):
        out.append((r["delta"], r["outcome"], "calendar_2026", 2026, "sponsor"))
    return doc, out


def test_every_counted_row_has_two_dated_sources():
    doc = json.load(io.open(DATA, encoding="utf-8"))
    for a in doc["actions"]:
        if a.get("excluded"):
            continue
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", a["goal_in_effect"]), a["cid"]
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", a["action_date"]), a["cid"]
        assert a["action_date"][:4] in ("2024", "2025"), a["cid"]
        gu = a.get("goal_extended_url") if a.get("extended") else a.get("goal_original_url")
        assert (gu or "").startswith("http"), f"{a['cid']}: no goal source"
        assert (a.get("action_url") or "").startswith("http"), f"{a['cid']}: no action source"
        assert a.get("action_basis") in ("fda_record", "sponsor_states_day"), \
            f"{a['cid']}: an announcement day is not an action day"
        assert a["outcome"] in ("Approved", "CRL", "Split"), a["cid"]


def test_one_fda_action_one_row():
    doc = json.load(io.open(DATA, encoding="utf-8"))
    seen = set()
    for a in doc["actions"]:
        m = re.findall(r"\d{6}", str(a.get("application") or ""))
        key = (m[0] if m else a["cid"], a["action_date"])
        assert key not in seen, f"duplicate FDA action {key}"
        seen.add(key)


def test_candidates_reconcile():
    doc = json.load(io.open(DATA, encoding="utf-8"))
    cand = doc["candidates"]["tracked"] + doc["candidates"]["crl_letter"]
    members = sum(len(a["members"]) for a in doc["actions"])
    assert members + len(doc["excluded_rows"]) == cand


def test_headline_and_years_match_recount():
    doc, rows = _rows()
    t = _text()
    n = len(rows)
    e = sum(1 for d, *_ in rows if d < 0)
    o = sum(1 for d, *_ in rows if d == 0)
    l_ = sum(1 for d, *_ in rows if d > 0)
    assert re.search(rf"Of {n} FDA decisions dated January 1, 2024 through .*?, {e} came before the PDUFA goal date, "
                     rf"{o} on it and {l_} after it", t)
    for y in (2024, 2025):
        ys = [r for r in rows if r[3] == y]
        ye = sum(1 for d, *_ in ys if d < 0)
        yo = sum(1 for d, *_ in ys if d == 0)
        yl = sum(1 for d, *_ in ys if d > 0)
        assert re.search(rf"\b{y} {len(ys)} {ye} \(\d+%\) {yo} \(\d+%\) {yl} \(\d+%\)", t), y


def test_late_crl_sentence_uses_outcome_blind_rows_only():
    _, rows = _rows()
    t = _text()
    # a goal read only from an FDA review is available only for approvals, so those rows stay out of the CRL table
    blind = [r for r in rows if r[2] in ("tracked", "calendar_2026") and r[4] not in ("fda_review", "fda_letter")]
    late = [r for r in blind if r[0] > 0]
    late_crl = sum(1 for r in late if r[1] == "CRL")
    assert f"({len(blind)} decisions), {late_crl} of the {len(late)} late decisions ended in a complete response" in t


def test_no_advice_or_causal_language():
    d = io.open(PAGE, encoding="utf-8").read()
    d = d[d.index("<h1"):d.index("<footer")]             # the study text, not the site's legal footer
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>", " ", d)))).lower()
    for bad in ("will be approved", "likely to", "probability of approval", "we expect", "buy ", "sell "):
        assert bad not in t, bad
    assert "does not claim that timing causes an outcome" in t


def test_goal_source_published_before_action():
    """A goal date is only a goal date if a document stated it before the FDA acted."""
    doc = json.load(io.open(DATA, encoding="utf-8"))
    for a in doc["actions"]:
        if a.get("excluded") or a.get("goal_source_type") in ("fda_review", "fda_letter"):
            continue                                   # the FDA's own record of the goal is not a forecast
        for k in ("goal_original_doc_date", "goal_extended_doc_date"):
            v = a.get(k) or ""
            if re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                assert v <= a["action_date"], f"{a['cid']}: {k} {v} is after the action {a['action_date']}"


def test_no_candidate_counted_twice():
    doc = json.load(io.open(DATA, encoding="utf-8"))
    members = [m for a in doc["actions"] for m in a["members"]]
    assert len(members) == len(set(members)), "a candidate sits in two actions"
    left_out = {r["cid"] for r in doc["excluded_rows"]}
    both = left_out & set(members)
    assert not both, f"in an action and in excluded_rows: {sorted(both)}"


def test_linked_csv_exists_and_is_not_gitignored():
    d = io.open(PAGE, encoding="utf-8").read()
    links = set(re.findall(r'href="(/research/fda-decision-timing/since-2024/[^"]+\.csv)"', d))
    assert links, "the page links no CSV"
    for l_ in links:
        f = os.path.join(HERE, "pdufa_site_src", l_.lstrip("/"))
        assert os.path.exists(f), f"linked CSV missing: {l_}"
        gi = io.open(os.path.join(HERE, ".gitignore"), encoding="utf-8").read()
        assert "!pdufa_site_src/research/fda-decision-timing/since-2024/*.csv" in gi, \
            "*.csv in .gitignore would keep the download out of git (404 live)"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = []
    for t in tests:
        try:
            t()
        except AssertionError as e:
            fails.append(f"{t.__name__}: {str(e)[:300]}")
    if fails:
        print(f"FAIL test_decision_timing_since_2024: {len(fails)} problem(s); fix: "
              f"python build_decision_timing_since_2024.py")
        for f in fails:
            print("  " + f)
        return 1
    print(f"PASS test_decision_timing_since_2024: {len(tests)} checks, page recounted from its sources")
    return 0


def test_fda_goal_sources_are_fda_documents():
    """Pass 4: a goal taken from the FDA's review or letter must link the FDA's own document."""
    doc = json.load(io.open(DATA, encoding="utf-8"))
    n = 0
    for a in doc["actions"]:
        if a.get("excluded") or a.get("goal_source_type") not in ("fda_review", "fda_letter"):
            continue
        n += 1
        gu = (a.get("goal_extended_url") if a.get("extended") else a.get("goal_original_url")) or ""
        assert re.match(r"^https://(www\.|download\.open\.)?(accessdata\.)?fda\.gov/", gu), f"{a['cid']}: {gu}"
        assert a.get("red_team"), f"{a['cid']}: an FDA-review goal must be re-read at source before it counts"
    assert n >= 30


def test_goal_ledger_pages_belong_to_their_row():
    """Pass 5: one FDA action with several tickers lends its goal to each ticker's page for that day, and to no
    other page: the page's ticker is one of the row's tickers and its date is within 4 days of the FDA action."""
    doc = json.load(io.open(DATA, encoding="utf-8"))
    rows = {a["cid"]: a for a in doc["actions"]}
    led = json.load(io.open(os.path.join(HERE, "_decision_goal_dates.json"), encoding="utf-8"))
    for page, e in led.items():
        if not e.get("cid") or e["cid"] not in rows:
            continue
        a = rows[e["cid"]]
        tk, day = page[:-11], page[-10:]
        assert tk in [t.upper() for t in a.get("tickers") or []], f"{page}: not a ticker of {e['cid']}"
        gap = abs((dt.date.fromisoformat(day) - dt.date.fromisoformat(a["action_date"])).days)
        assert gap <= 4, f"{page}: {gap} days from the FDA action"


# ---- 2026-12-28: by application type and by therapeutic area ---------------------------------------------------
CSV = os.path.join(HERE, "pdufa_site_src", "research", "fda-decision-timing", "since-2024",
                   "pdufa-decision-timing-2024-present.csv")
AREAS = os.path.join(HERE, "decision_timing_areas.json")
AREA_NAMES = {"Oncology", "Hematology", "Infectious disease", "Gastroenterology and hepatology", "Ophthalmology",
              "Dermatology", "Respiratory", "Cardiovascular", "Nephrology", "Metabolic and endocrine",
              "Immunology and inflammation", "Neurology and psychiatry", "Women's health", "Musculoskeletal"}


def _csv_rows():
    import csv
    with io.open(CSV, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _split(rs):
    e = sum(1 for r in rs if r["timing"] == "early")
    o = sum(1 for r in rs if r["timing"] == "on goal date")
    l_ = sum(1 for r in rs if r["timing"] == "late")
    return len(rs), e, o, l_


def test_app_type_normaliser():
    from build_decision_timing_since_2024 import app_type
    cases = {"NDA 217424": "NDA", "BLA 761365": "BLA", "NDA 207793 S-016": "sNDA", "BLA 761055 S-70": "sBLA",
             "BLA 125514 (supplement)": "sBLA", "BLA supplement (CBER)": "sBLA", "sNDA (number not verified)": "sNDA",
             "BLA STN 125856/0 (CBER)": "BLA", "BLA STN 125105/2184 (CBER efficacy supplement)": "sBLA",
             "BLA 761363 SUPPL-7": "sBLA", "NDA 217225/S-001": "sNDA", "BLA 761427/Original 2": "BLA",
             "NDA 219008 (reviewed with BLA 761210 S-005)": "NDA",
             "NDA 218710 (letter shared with NDA 215151 S-006)": "NDA",
             "BLA 761359 (ORIG-1; the same approval letter also covers BLA 761133 S-005/S-006)": "BLA",
             "NDA 214665 S-009 / BLA 125147 S-213": "sNDA", "CRL letter CRL_NDA221226_20261214": "NDA",
             "CRL letter CRL_BLA761524_20261113": "BLA", "NDA 220641 ORIG-1": "NDA",
             "BLA (CBER) resubmission - number not confirmed": "BLA", "NDA 215192 (class 2 resubmission)": "NDA",
             "FDA oncology approval notification, November 16, 2026": None, "": None, None: None}
    for s, want in cases.items():
        assert app_type(s) == want, f"{s!r}: {app_type(s)!r}, want {want!r}"


def test_csv_has_app_type_and_area_for_every_row():
    rows = _csv_rows()
    _, counted = _rows()
    assert len(rows) == len(counted)
    for r in rows:
        assert r["app_type"] in ("NDA", "BLA", "sNDA", "sBLA", "Other or not stated"), r["app_type"]
        assert r["ta"] in AREA_NAMES or r["ta"] == "Not classified", r["ta"]
        assert (r["ta"] == "Not classified") == (not r["ta_basis"]), (r["drug"], r["ta"], r["ta_basis"])


def test_app_type_table_matches_csv():
    rows = _csv_rows()
    t = _text()
    for key, lab in (("NDA", "NDA (new drug application)"), ("BLA", "BLA (biologics license application)"),
                     ("sNDA", "sNDA (supplement to an approved NDA)"), ("sBLA", "sBLA (supplement to an approved BLA)")):
        n, e, o, l_ = _split([r for r in rows if r["app_type"] == key])
        assert re.search(rf"{re.escape(lab)} {n} {e} \(\d+%\) {o} \(\d+%\) {l_} \(\d+%\)", t), (lab, n, e, o, l_)
    for a, b in (("BLA", "original BLA"), ("NDA", "original NDA")):
        n, e, _, _ = _split([r for r in rows if r["app_type"] == a])
        assert f"{e} of {n} {b} decisions" in t, b


def test_area_table_matches_csv_with_small_areas_folded():
    rows = _csv_rows()
    t = _text()
    m = re.search(r"Other areas \(each under (\d+)\)", t)
    assert m, "the area table must state its minimum n"
    k = int(m.group(1))
    by = {}
    for r in rows:
        by.setdefault(r["ta"], []).append(r)
    small = []
    for area, rs in by.items():
        if area == "Not classified":
            continue
        if len(rs) >= k:
            n, e, o, l_ = _split(rs)
            assert re.search(rf"{re.escape(area)} {n} {e} \(\d+%\) {o} \(\d+%\) {l_} \(\d+%\)", t), area
        else:
            small += rs
    if small:
        n, e, o, l_ = _split(small)
        assert re.search(rf"Other areas \(each under {k}\) {n} {e} \(\d+%\) {o} \(\d+%\) {l_} ", t), "Other areas"
    unc = by.get("Not classified", [])
    if unc:
        n, e, o, l_ = _split(unc)
        assert re.search(rf"Not classified \(no indication named in our record\) {n} {e} \(", t)
    onc = by.get("Oncology", [])
    rest = [r for a, rs in by.items() if a not in ("Oncology", "Not classified") for r in rs]
    assert f"{_split(onc)[1]} of the {len(onc)} oncology decisions" in t
    assert f"against {_split(rest)[1]} of {len(rest)} decisions in the other classified areas" in t
    assert "not a forecast for any pending application" in t


def test_area_file_rows_are_counted_and_named():
    doc = json.load(io.open(AREAS, encoding="utf-8"))
    data = json.load(io.open(DATA, encoding="utf-8"))
    cids = {a["cid"] for a in data["actions"] if not a.get("excluded")}
    from build_early_decisions import collect
    slugs = {r["slug"] for r in collect(2026)}
    for key, e in doc["areas"].items():
        assert key in cids or re.match(r"^[A-Z0-9.]+-\d{4}-\d{2}-\d{2}$", key), key
        assert e["area"] in AREA_NAMES, (key, e["area"])
        assert e.get("text", "").strip(), f"{key}: no indication text recorded for its area"
    # a 2026 decision added later shows as not classified until its area is read; that never blocks the build
    assert any(k in doc["areas"] for k in slugs), "no 2026 decision has an area"


if __name__ == "__main__":
    sys.exit(main())

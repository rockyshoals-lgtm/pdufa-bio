# -*- coding: utf-8 -*-
"""CI guard: auto_fda_outcomes.py posts an FDA approval only on an exact, unambiguous match (2026-12-18).

auto_fda_outcomes.py marks a pending PDUFA row Approved from the FDA's own Novel Drug Approvals list. A wrong post
is "fake news", which David ranks worse than no news, so every rule that keeps a post out is pinned here on synthetic
rows (offline, no file is written): a match on two goal dates, a supplement, a coarse goal date, an approval outside
the review cycle, a future date, a goal disclosed after the approval, an existing page, and a second approval day
already on record all go to a person; co-listed partners both post; a decided row only gains a missing FDA day.

    python tests/test_auto_fda_outcomes.py
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import auto_fda_outcomes as M  # noqa: E402

TODAY = dt.date(2026, 12, 18)


def row(rid, t="ABC", d="2026-12-20", dp="day", st="Upcoming", inn="zorbitinib", app="NDA", cap="Small", **kw):
    r = {"id": rid, "t": t, "company": "Abc Inc.", "d": d, "dp": dp, "type": "PDUFA", "st": st, "cap": cap,
         "name": f"Zorbitinib ({inn})" if inn else "Zorbitinib",
         "_d": {"inn": inn, "app_type": app, "source": "Abc press release 2026-06-01"}}
    r["_d"].update(kw.pop("_d", {}))
    r.update(kw)
    return r


def entry(n=60, date="2026-12-16", ing="zorbitinib", brand="Zorbix"):
    return {"n": n, "brand": brand, "ingredient": ing, "date": date, "use": "To treat something"}


def run(rows, entries, exists=lambda s: False):
    return M.plan(rows, entries, TODAY, exists)


def posted(res):
    return sorted(r["id"] for _, rs in res[0] for r in rs)


def test_unique_match_posts():
    res = run([row("a")], [entry()])
    assert posted(res) == ["a"] and not res[2], res


def test_biologic_suffix_and_salt_match():
    res = run([row("a", inn="zorbitamab")], [entry(ing="zorbitamab-xyzq")])
    assert posted(res) == ["a"], res
    res = run([row("a", inn="zorbitinib mesylate")], [entry(ing="zorbitinib")])
    assert posted(res) == ["a"], res
    res = run([row("a", inn="zorbitinib")], [entry(ing="zorbitinib and cefepime")])   # a combination is not it
    assert posted(res) == [] and not res[2], res


def test_two_goal_dates_go_to_a_person():
    res = run([row("a", d="2026-12-20"), row("b", d="2027-01-30")], [entry()])
    assert posted(res) == [] and any("could be any of" in x for x in res[2]), res


def test_co_listed_partners_both_post():
    res = run([row("a", t="ABC"), row("b", t="XYZ")], [entry()])
    assert posted(res) == ["a", "b"], res


def test_partner_already_posted_same_day():
    done = row("a", t="ABC", st="Decided", oc="Approved", dcd="2026-12-16",
               _d={"fda_action_date": "2026-12-16", "fda_action_source_url": "https://x"})
    res = run([done, row("b", t="XYZ")], [entry()])
    assert posted(res) == ["b"] and not res[1] and not res[2], res
    res = run([done], [entry()])
    assert res == ([], [], []), res


def test_outside_review_cycle_is_silent():
    assert run([row("a", d="2027-09-01")], [entry()]) == ([], [], [])     # approval > 180 days before goal
    assert run([row("a", d="2026-10-01")], [entry()]) == ([], [], [])     # approval > 45 days after goal


def test_supplement_or_unstated_type_goes_to_a_person():
    for app in ("sNDA", "sBLA", None):
        res = run([row("a", app=app)], [entry()])
        assert posted(res) == [] and res[2], (app, res)


def test_month_goal_posts_without_a_margin():
    r = row("a", d="2026-12-31", dp="month")
    res = run([r], [entry(date="2026-12-02")])
    assert posted(res) == ["a"], res
    assert M.margin(r, dt.date(2026, 12, 2)) is None


def test_coarse_goal_goes_to_a_person():
    res = run([row("a", d="2026-12-31", dp="quarter")], [entry()])
    assert posted(res) == [] and res[2], res
    assert run([row("a", d="2027-06-30", dp="quarter")], [entry()]) == ([], [], [])   # far outside: no noise


def test_month_goal_early_states_its_margin():
    r = row("a", d="2026-12-31", dp="month")
    assert M.margin(r, dt.date(2026, 11, 20)) == "11 days before the start of its December 2026 PDUFA goal month"
    res = run([r], [entry(date="2026-09-25")])                          # JUVMO-like: 67 days before the month
    assert posted(res) == [] and any("earlier than an automatic post" in x for x in res[2]), res


def test_long_before_the_goal_goes_to_a_person():
    res = run([row("a", d="2027-01-29")], [entry(date="2026-08-05")])  # an untracked earlier application
    assert posted(res) == [] and res[2], res


def test_same_ticker_twice_is_not_a_co_listing():
    res = run([row("a", t="ABC"), row("b", t="ABC")], [entry()])
    assert posted(res) == [] and any("same ticker" in x for x in res[2]), res


def test_crl_in_the_same_cycle_blocks_the_post():
    crl = row("c", t="ABC", st="Decided", oc="CRL", dcd="2026-12-16")
    res = run([crl, row("b", t="XYZ")], [entry()])
    assert posted(res) == [] and any("recorded as CRL" in x for x in res[2]), res


def test_combination_row_matches_only_its_own_ingredient():
    r = row("a", inn=None, name="Brandy (otherinib) + Zorbix (zorbitinib)")
    assert run([r], [entry()]) == ([], [], [])
    r = row("a", inn="zorbitinib", name="Brandy (otherinib) + Zorbix (zorbitinib)")
    assert posted(run([r], [entry()])) == ["a"]
    r = row("a", inn=None, name="Zorbix (zorbitinib) with Brandy")
    assert run([r], [entry()]) == ([], [], [])


def test_incomplete_fda_row_goes_to_a_person():
    for bad in ({"brand": ""}, {"brand": None}, {"use": ""}, {"n": None}, {"n": "x"}):
        e = dict(entry(), **bad)
        res = run([row("a")], [e])
        assert posted(res) == [] and res[2], (bad, res)


def test_disclosure_day_skips_the_goal_date_itself():
    r = row("a", _d={"source": "PDUFA 2026-12-20 per 10-Q filed 2026-08-01"})
    assert M.disclosed_on(r) == dt.date(2026, 8, 1)
    assert posted(run([r], [entry()])) == ["a"]


def test_future_date_is_ignored():
    assert run([row("a")], [entry(date="2026-12-19")]) == ([], [], [])


def test_goal_disclosed_after_the_approval():
    res = run([row("a", _d={"source": "Abc 8-K 2026-12-17"})], [entry()])
    assert posted(res) == [] and any("after this approval" in x for x in res[2]), res


def test_bad_cap_or_existing_page_goes_to_a_person():
    res = run([row("a", cap="?")], [entry()])
    assert posted(res) == [] and res[2], res
    res = run([row("a")], [entry()], exists=lambda s: s == "ABC-2026-12-16")
    assert posted(res) == [] and any("already exists" in x for x in res[2]), res


def test_other_approval_day_on_record_blocks_the_post():
    other = row("o", d="2026-11-30", st="Decided", oc="Approved", dcd="2026-11-23",
                _d={"fda_action_date": "2026-11-23", "fda_action_source_url": "https://x",
                    "fda_action_record": "NDA 123456"})
    res = run([other, row("a")], [entry()])
    assert posted(res) == [] and any("different approval day" in x for x in res[2]), res


def test_fill_missing_fda_day():
    r = row("k", st="Decided", oc="Approved", dcd="2026-12-17", _d={"decision_date_unsourced": True})
    res = run([r], [entry()])
    assert res[0] == [] and [x[1]["id"] for x in res[1]] == ["k"] and not res[2], res
    far = row("k", st="Decided", oc="Approved", dcd="2026-12-30", _d={"decision_date_unsourced": True})
    assert run([far], [entry()])[1] == []                                 # more than 10 days apart


def test_conflict_listed_not_changed():
    r = row("p", st="Decided", oc="Approved", dcd="2026-12-13",
            _d={"fda_action_date": "2026-12-13", "fda_action_source_url": "https://x"})
    res = run([r], [entry()])
    assert res[0] == [] and res[1] == [] and len(res[2]) == 1, res
    sup = row("p", st="Decided", oc="Approved", dcd="2026-12-13",
              _d={"fda_action_date": "2026-12-13", "fda_action_source_url": "https://x",
                  "fda_action_record": "NDA 123456/S-004"})
    assert run([sup], [entry()]) == ([], [], [])                          # a supplement's day is not this one
    seen = row("p", st="Decided", oc="Approved", dcd="2026-12-13",
               _d={"fda_action_date": "2026-12-13", "fda_action_source_url": "https://x",
                   "fda_list_date_reviewed": "2026-12-16"})
    assert run([seen], [entry()]) == ([], [], [])                         # a person kept the row's day
    seen["_d"]["fda_list_date_reviewed"] = "2026-12-15"
    assert len(run([seen], [entry()])[2]) == 1                            # a different list date is listed again


def test_post_row_text_is_the_fda_table():
    r = row("a")
    slug, spec = M.post_row(r, entry(), "2026-12-18T00:00:00Z")
    assert slug == "ABC-2026-12-16" and r["st"] == "Decided" and r["oc"] == "Approved" and r["dcd"] == "2026-12-16"
    assert r["_d"]["fda_action_date"] == "2026-12-16" and r["_d"]["decision_quote"].startswith("60. Zorbix | ")
    assert "4 days before its December 20, 2026 PDUFA goal date" in r["_d"]["decision_note"], r["_d"]["decision_note"]
    assert spec["no_prices"] is True and spec["cap"] == "Small"
    assert "FDA-approved use: to treat something." in r["_d"]["seo_desc"], r["_d"]["seo_desc"]
    r2 = row("b")
    M.post_row(r2, dict(entry(), use="HER2-positive breast cancer"), "2026-12-18T00:00:00Z")
    assert "use: HER2-positive" in r2["_d"]["seo_desc"], r2["_d"]["seo_desc"]


def test_combination_confirms_no_single_ingredient_page():
    assert M.drug_slug(row("a", inn="cagrilintide"), entry(ing="semaglutide and cagrilintide")) is None


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
    print(f"OK -- {n} checks: auto FDA outcomes post exact matches only")

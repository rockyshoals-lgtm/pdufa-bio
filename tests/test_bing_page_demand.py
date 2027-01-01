# -*- coding: utf-8 -*-
"""CI guard: pages Bing shows searchers feed the Google request list, and a moved goal date asks for a recrawl (2026-12-31).

  1. bing_page_demand.summarise adds a page's weeks inside 90 days, drops older weeks and addresses that are not ours;
  2. the request list offers pages with 50+ Bing impressions, most first, and none from a file over 45 days old;
  3. an open event page Google crawled before its goal date moved is offered as a recrawl; one crawled since is not.
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bing_page_demand as P  # noqa: E402
import build_google_request_list as g  # noqa: E402


def wcf(day):
    return f"/Date({int(dt.datetime.fromisoformat(day + 'T00:00:00+00:00').timestamp() * 1000)})/"


def test_bing_page_demand():
    today = dt.date(2027, 1, 1)
    u = "https://www.pdufa.bio"
    rows = [{"Query": u + "/crl", "Impressions": 40, "Clicks": 1, "Date": wcf("2026-12-25")},
            {"Query": u + "/crl", "Impressions": 30, "Clicks": 0, "Date": wcf("2026-12-18")},
            {"Query": u + "/crl", "Impressions": 999, "Clicks": 0, "Date": wcf("2026-08-01")},
            {"Query": "https://example.com/crl", "Impressions": 500, "Clicks": 0, "Date": wcf("2026-12-25")},
            {"Query": u + "/", "Impressions": 90, "Clicks": 2, "Date": wcf("2026-12-25")}]
    assert P.summarise(rows, today) == [{"path": "/", "impressions": 90, "clicks": 2}, {"path": "/crl", "impressions": 70, "clicks": 1}]
    doc = {"as_of": "2026-12-31", "pages": [{"path": "/a", "impressions": 49}, {"path": "/b", "impressions": 60}, {"path": "/c", "impressions": 300}]}
    assert [p for p, _ in g.bing_demand_pages(today, doc)] == ["/c", "/b"]
    assert g.bing_demand_pages(dt.date(2027, 3, 1), doc) == [] and g.bing_demand_pages(today, {"pages": doc["pages"]}) == []


def test_moved_since_crawl():
    row = {"type": "PDUFA", "st": "Upcoming", "url": "/pdufa/X", "d": "2027-03-17",
           "_d": {"date_history": [{"date": "2026-12-17", "changed": "2026-07-29"}, {"date": "2027-03-17", "changed": "2026-12-11"}]}}
    st = lambda day: {"/pdufa/X": {"crawled": day, "verdict": "PASS"}}
    assert [p for p, _ in g.moved_since_crawl([row], st("2026-11-27"))] == ["/pdufa/X"]
    assert g.moved_since_crawl([row], st("2026-12-12")) == [] and g.moved_since_crawl([row], {}) == []
    assert g.moved_since_crawl([dict(row, st="Decided")], st("2026-11-27")) == []


if __name__ == "__main__":
    test_bing_page_demand()
    test_moved_since_crawl()
    print("PASS")

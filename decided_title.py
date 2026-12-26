# -*- coding: utf-8 -*-
"""Is a /pdufa/ page's <title> in decided form? One answer for every reader of it.

2026-12-25 (SEO thread): decided titles read "GILD FDA decision: ZENDDMYA (Anito-cel), Approved December 21, 2026",
ticker first. answer_first_decided_titles.py now writes them drug first, the way readers ask after a decision
("ZENDDMYA (Anito-cel) FDA Approval: Approved Dec 21, 2026 (GILD)"). Both forms count as decided here, so the readers
that used to look for " FDA decision: " (build_ticker_hubs.py and three tests) keep working whichever form a page has.
"""
import re

DECIDED_TITLE = re.compile(
    r" FDA decision: "
    r"| FDA Approval: Approved [A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}"
    r"| FDA Approval Announced [A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}"
    r"| FDA Decision: (?:Complete Response Letter|CRL Announced) [A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}")


def is_decided_title(title):
    return bool(title) and bool(DECIDED_TITLE.search(title))

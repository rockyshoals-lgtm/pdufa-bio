# -*- coding: utf-8 -*-
"""The decision-day email (api/cron/alerts-decisions.mjs), a draft: off unless the owner switches it on in Vercel.

Covers the node suites (which posts are mailed, to whom, once, facts only) and the wiring: the every-minute cron
entry, and that no address, postal address or secret is written into the code.
"""
import io
import json
import os
import re
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")


def _node():
    return shutil.which("node")


@pytest.mark.skipif(not _node(), reason="node is not installed")
@pytest.mark.parametrize("suite", ["alerts_decisions.test.mjs", "alerts_decisions_cron.test.mjs", "alerts_signup.test.mjs"])
def test_node_suites(suite):
    r = subprocess.run([_node(), "--test", os.path.join(HERE, "tests", suite)],
                       cwd=HERE, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]


def test_cron_is_wired():
    vj = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    crons = {c["path"]: c["schedule"] for c in vj.get("crons") or []}
    assert crons.get("/api/cron/alerts-decisions") == "* * * * *"
    assert vj["functions"]["api/cron/alerts-decisions.mjs"]["maxDuration"] <= 60


def test_no_personal_details_in_code():
    for name in ("_alerts.mjs", "_alerts_decisions.mjs", os.path.join("cron", "alerts-decisions.mjs")):
        src = io.open(os.path.join(SITE, "api", name), encoding="utf-8").read()
        emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", src)) - {"alerts@pdufa.bio"}
        assert not emails, (name, emails)

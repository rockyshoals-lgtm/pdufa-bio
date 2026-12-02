# -*- coding: utf-8 -*-
"""CI guard: the ULTRA plan stays off pdufa.bio while it is retired.

WHY (2026-12-02): David, asked whether ULTRA's options feed should come off: "Remove Ultra entirely for now". ULTRA
(the API's `quant` tier, $149/mo, never on sale) was a pricing card and compare column, a developers-page section, two
feeds (/api/v1/history, /api/v1/implied, built by build_history_api.py from the study CSV and implied_moves.json), a
checkout price entry and a line in llms.txt. All of it is removed; Free and Pro stay. This fails if any comes back:

  1. the feed files, their builder, implied_moves.json or its builder exist; the rebuild workflow runs the builder;
  2. /pricing, /developers, /account or llms.txt (and build_llms_txt.py) name ULTRA, a $149 price or the two feeds;
  3. the API's TIERS or its env key lookup still define `quant`, or the checkout price list still offers it;
  4. Free and Pro are still there: /pricing shows both cards, TIERS has free and pro, checkout keeps the Pro prices.

Plant (must FAIL): PLANT=card (an ULTRA card back on /pricing).

    python tests/test_no_ultra.py
"""
import io
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")


def rd(*p):
    return io.open(os.path.join(*p), encoding="utf-8", errors="replace").read()


def test_no_ultra():
    bad = []
    for rel in ("pdufa_site_src/api/v1/history.mjs", "pdufa_site_src/api/v1/history_data.mjs",
                "pdufa_site_src/api/v1/implied.mjs", "pdufa_site_src/api/v1/implied_data.mjs",
                "build_history_api.py", "implied_moves.json", "build_implied_moves.py"):
        if os.path.exists(os.path.join(HERE, rel)):
            bad.append(f"{rel} exists again")
    wf = rd(HERE, ".github", "workflows", "pdufa-rebuild.yml")
    if re.search(r"^\s+(run: )?python build_history_api\.py", wf, re.M):
        bad.append("the rebuild workflow runs build_history_api.py")

    pricing = rd(SITE, "pricing.html")
    if os.environ.get("PLANT") == "card":
        pricing += '<div class="tier ultra"><div class="tn">ULTRA</div><b>$149</b></div>'
    pages = {"pricing.html": pricing, "developers/index.html": rd(SITE, "developers", "index.html"),
             "account/index.html": rd(SITE, "account", "index.html"), "llms.txt": rd(SITE, "llms.txt"),
             "build_llms_txt.py": rd(HERE, "build_llms_txt.py")}
    for name, t in pages.items():
        m = re.search(r"\bULTRA\b|\$149|/api/v1/history\b|/api/v1/implied\b|class=\"tier ultra\"|quant:'ULTRA'", t)
        if m:
            bad.append(f"{name} still names ULTRA: {t[max(0, m.start() - 60):m.end() + 40]!r}")

    lib = rd(SITE, "api", "v1", "_lib.mjs")
    tiers = re.search(r"export const TIERS = \{(.*?)\n\};", lib, re.S)
    if not tiers or re.search(r"^\s*quant\s*:", tiers.group(1), re.M):
        bad.append("api/v1/_lib.mjs TIERS still defines quant")
    if "API_KEYS_QUANT" in lib:
        bad.append("api/v1/_lib.mjs still reads API_KEYS_QUANT")
    stripe = rd(SITE, "api", "_stripe.mjs")
    if re.search(r"^\s*quant_monthly\s*:", stripe, re.M):
        bad.append("api/_stripe.mjs still offers quant_monthly")

    if not tiers or not all(re.search(rf"^\s*{k}\s*:", tiers.group(1), re.M) for k in ("free", "pro")):
        bad.append("TIERS lost free or pro")
    if not all(re.search(rf"^\s*{k}\s*:", stripe, re.M) for k in ("pro_monthly", "pro_annual")):
        bad.append("checkout lost the Pro prices")
    if '<div class="tier pro">' not in pricing or '<div class="tn">Free</div>' not in pricing:
        bad.append("/pricing lost the Free or Pro card")
    assert not bad, "ULTRA retired:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_no_ultra()
    print("OK ULTRA stays off the site")

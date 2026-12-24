# -*- coding: utf-8 -*-
"""test_board_no_double_listing.py -- a catalyst cannot be both pending and decided.

Replimune appeared twice on the homepage at once: under "Next FDA decisions" reading "0 due", and
under "Recently decided" reading "Approved". Same screen, same company, contradicting itself.

The cause is worth naming because it keeps recurring in different code. The board excluded decided
catalysts by matching (ticker, date), where the slate holds the PDUFA GOAL date and the archive
holds the ACTUAL decision date. Those coincide only when the FDA acts exactly on its goal day.
REPL's goal was 2026-08-02 and the approval landed 2026-08-06, so the keys never matched. Moderna
was excluded correctly the same week purely because the FDA happened to act on its goal date, which
is what made the bug look like it worked.

Goal date is not decision date. Any code that assumes it is will be right most of the time and
wrong exactly when something interesting has happened.

    python tests/test_board_no_double_listing.py
"""
import os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.join(HERE, "pdufa_site_src", "index.html")


def tickers_in(segment):
    """Tickers named in a board section, read from the links each tile carries.

    The two sections link differently: upcoming tiles point at /pdufa/<T> or /ticker/<T>, decided
    tiles at /fda-decision/<T>-<date>. The first version of this only knew the former, so it read
    the decided section as empty and passed happily while REPL was sitting in both. A guard that
    cannot see one side of the comparison is worse than no guard, because it reports safety.
    """
    out = {m.group(1) for m in re.finditer(r'href="/(?:pdufa|ticker)/([A-Z.]{1,6})(?:-[a-z0-9-]+)?"', segment)}
    out |= {m.group(1) for m in re.finditer(r'href="/fda-decision/([A-Z]{1,6})-\d{4}-\d{2}-\d{2}"',
                                            segment)}
    return out


STOPW = {"approved", "combination", "injection", "tablets", "therapy", "priority", "review",
         "solution", "capsules", "cream", "gene", "decision", "pdufa", "readout",
         # inline-SVG attribute words leak into the tile text and are not drug names
         "points", "polyline", "stroke", "width", "fill", "viewbox", "class", "style",
         "height", "circle", "svgcolor", "middot", "color", "https"}


def catalysts_in(segment):
    """[(ticker, drug tokens)] per tile.

    2026-08-22: comparing TICKERS alone is too coarse for a multi-catalyst sponsor. Ultragenyx
    is legitimately decided on GENGLYCOS (Aug 19) and pending on UX111 (Sep 19) at the same
    moment -- one company, two applications, both statements true. The invariant is per
    CATALYST: the same DRUG must not be both pending and decided.
    """
    out = []
    # 2026-11-18 (change 8): upcoming tiles now link the goal's own event page (/pdufa/RHHBY-giredestrant).
    for m in re.finditer(r'href="/(?:pdufa|ticker)/([A-Z.]{1,6})(?:-[a-z0-9-]+)?"|'
                         r'href="/fda-decision/([A-Z]{1,6})-\d{4}-\d{2}-\d{2}"', segment):
        tk = m.group(1) or m.group(2)
        tail = re.sub(r"<[^>]+>", " ", segment[m.end():m.end() + 220]).lower()
        # the ticker itself is not a drug token: "rhhby" made Gazyva (decided) and Tecentriq (pending)
        # look like one catalyst on 2026-10-03
        out.append((tk, {w for w in re.findall(r"[a-z]{5,}", tail) if w not in STOPW and w != tk.lower()}))
    return out


def title_tokens(slug):
    p = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
    if not os.path.exists(p):
        return set()
    t = re.search(r"<title>(.*?)(?: Approved| CRL| Complete Response| Not Approved| Withdrawn|\|)",
                  open(p, encoding="utf-8", errors="replace").read()[:4000], re.S)
    return {w for w in re.findall(r"[a-z]{5,}", (t.group(1) if t else "").lower()) if w not in STOPW} - {slug.split("-")[0].lower()}


def main():
    if not os.path.exists(HOME):
        print("FAIL: homepage not found")
        sys.exit(1)

    html = open(HOME, encoding="utf-8", errors="replace").read()
    # 2026-12-24: the Latest additions box (build_changes_box.py) sits between the two lists in the side column; it is a
    # log of what was added, not part of the board, so it is read out of both sections.
    html = re.sub(r"<!--CHG:B-->.*?<!--CHG:E-->", " ", html, flags=re.S)

    i_up = html.find('<div class="list">')
    i_dec = html.find('<div class="decs">')
    if i_up == -1 or i_dec == -1:
        print("SKIP: homepage board markers not present")
        sys.exit(0)

    upcoming = html[i_up:i_dec] if i_up < i_dec else html[i_up:]
    decided = html[i_dec:i_up] if i_dec < i_up else html[i_dec:i_dec + 20000]

    up, dec = catalysts_in(upcoming), catalysts_in(decided)
    # 2026-11-18 (change 8 red team): decided tiles carry no drug text, so every decided token set was empty and the
    # drug-level comparison could never fire. Read each decided tile's drug from its decision page's <title>.
    dec = [(tk, toks | title_tokens(href)) for (tk, toks), href in
           zip(dec, re.findall(r'href="/fda-decision/([A-Z.]+-\d{4}-\d{2}-\d{2})"', decided))] \
        if len(dec) == len(re.findall(r'href="/fda-decision/', decided)) else dec
    # Same ticker AND an overlapping drug name = the same application in both sections, unless each side names
    # something the other does not (Roche: giredestrant (lidERA) still pending beside Wilserdly (giredestrant),
    # the separate evERA application, approved Nov 16). A pending tile that adds nothing to the decided title is the
    # same application.
    both = sorted({f"{tk} ({', '.join(sorted(ut & dt_)[:2])})"
                   for tk, ut in up for tk2, dt_ in dec
                   if tk == tk2 and (ut & dt_) and not ((ut - dt_) and (dt_ - ut))})
    n_dec_tokens = sum(1 for _tk, t in dec if t)
    if dec and not n_dec_tokens:
        both.append("(no decided tile has a drug name to compare; the check cannot see that side)")

    print(f"homepage board: {len(up)} upcoming, {len(dec)} recently decided")

    ok = True
    if both:
        ok = False
        print(f"\nFAIL: {len(both)} catalyst(s) listed as BOTH pending and decided: "
              f"{', '.join(both)}")
        print("   The board excludes decided catalysts by matching the slate's goal date against "
              "the archive's decision date. They differ whenever the FDA acts early or late, which "
              "is exactly when the row matters. Match by ticker over a window instead.")
    else:
        print("  PASS: no catalyst appears in both sections "
              "(a sponsor may be pending on one drug and decided on another)")

    # A countdown that has gone negative means a past-dated catalyst is still being presented as
    # forthcoming, which is the same failure one step earlier.
    neg = re.findall(r"<b>(-\d+)</b>", upcoming)
    if neg:
        ok = False
        print(f"\nFAIL: {len(neg)} upcoming tile(s) show a negative countdown: {neg[:6]}")
        print("   A PDUFA whose date has passed is awaiting an outcome, not upcoming.")
    else:
        print("  PASS: no negative countdown in the upcoming board")

    print("\n  PASS: the board is internally consistent" if ok else "\n  see failures above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

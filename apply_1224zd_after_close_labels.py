# -*- coding: utf-8 -*-
"""apply_1224zd_after_close_labels.py -- seven decision pages say the news came after that day's close.

OMW 2026-12-24 (Eastern). Each page below sits on the day of an announcement made after the 4:00 PM ET close, and its
"Decision-day move" was the close of that same day: a move before the news, shown as the decision-day move. The
release times are the ones pdufa.bio already records (_source_times.json or the page's own primary-source line),
each re-read at its source on 2026-12-24 (ET):

  BAYRY-2026-11-09  Sunharbo: the FDA's press release, Nov 9, 2026, 5:15 PM ET; Bayer's own release came after it.
  REGN-2026-11-18   Livsayis: Regeneron's release on GlobeNewswire, Nov 18, 2026, 18:03 ET.
  RARE-2026-08-19   GENGLYCOS: Ultragenyx's release on GlobeNewswire, Aug 19, 2026, 5:21 PM, after the close.
  NVO-2026-12-17    Glemway: Novo Nordisk's release, Dec 17, 2026, 5:15 PM ET.
  CAMRF-2026-12-18  CAM2029 CRL: Camurus release, Dec 18, 2026, 6:20 PM ET.
  HNSBF-2026-12-18  Imlifidase CRL: Hansa Biopharma release, Dec 18, 2026, 5:40 PM ET.
  VTRS-2026-12-22   KLADGLO: Viatris release, Dec 22, 2026, 5:00 PM ET.

The site already handles this case on INO-2026-10-30, CAPR-2026-11-20 and NVO-2026-03-26: the Announced key fact says
"after the close", and the move row says the move does not include the reaction (sync_decision_runup_chip.py,
announced_day.py). These pages get the same. Moving them to the next session, as apply_1224b_closed_day_pages.py
does, needs their PDUFA rows' dcd split from the announcement day first (six of the seven have such a row), so they
keep their addresses here. Idempotent. Facts only, not investment advice. RULE 1: times as printed, Eastern.
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DAY = "2026-12-24"
TAIL = "; the news came after this close, so the move does not include the reaction to it"
PAGES = {
    "BAYRY-2026-11-09": ("5:15 PM ET (the FDA's press release), after the close",
                         "the FDA's press release on the approval, posted at 5:15 PM ET"),
    "REGN-2026-11-18": ("6:03 PM ET, after the close", "Regeneron's release, posted on GlobeNewswire at 6:03 PM ET"),
    "RARE-2026-08-19": ("5:21 PM ET, after the close", "Ultragenyx's release, posted on GlobeNewswire at 5:21 PM ET"),
    "NVO-2026-12-17": ("5:15 PM ET, after the close", "Novo Nordisk's release, posted at 5:15 PM ET"),
    "CAMRF-2026-12-18": ("6:20 PM ET, after the close", "Camurus's release, posted at 6:20 PM ET"),
    "HNSBF-2026-12-18": ("5:40 PM ET, after the close", "Hansa Biopharma's release, posted at 5:40 PM ET"),
    "VTRS-2026-12-22": ("5:00 PM ET, after the close", "Viatris's release, posted at 5:00 PM ET"),
}
MON = "January February March April May June July August September October November December".split()


def h(iso):
    y, m, d = iso.split("-")
    return f"{MON[int(m) - 1]} {int(d)}, {y}"


def main():
    corr_p = os.path.join(HERE, "_corrections.json")
    corr = json.load(io.open(corr_p, encoding="utf-8"))
    have = {(e.get("page"), e.get("date")) for e in corr["entries"]}
    np_ = nc = 0
    for slug, (when, who) in PAGES.items():
        day = slug.split("-", 1)[1]
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        ann = f'<div class="kv"><span>Announced</span><b>{day}, {when}</b></div>'
        if ann not in new:
            m = re.search(r'<div class="kv"><span>Announced</span><b>[^<]*</b></div>', new)
            if m:
                new = new[:m.start()] + ann + new[m.end():]
            else:
                m = re.search(r'<div class="kv"><span>FDA decision date</span><b>[^<]*</b></div>', new)
                assert m, slug
                new = new[:m.end()] + ann + new[m.end():]
        m = re.search(r'(<div class="kv"><span>Move measured on</span><b>)([^<]*)(</b></div>)', new)
        if m and TAIL not in m.group(2) and m.group(2).startswith(day):
            new = new[:m.start(2)] + m.group(2) + TAIL + new[m.end(2):]
        if new != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            np_ += 1
        page = f"/fda-decision/{slug}"
        if (page, DAY) not in have:
            corr["entries"].append({
                "date": DAY, "page": page,
                "was": (f"Its decision-day move was the {h(day)} close, shown as the move on the news, and it did not say "
                        f"that the news came after that close."),
                "now": (f"The page says the news came after the {h(day)} close ({who}), and that the move it shows "
                        f"was measured before the news, so it does not include the reaction."),
                "source": who[0].upper() + who[1:]})
            nc += 1
    if nc:
        io.open(corr_p, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {np_} page(s), {nc} correction(s)")


if __name__ == "__main__":
    sys.exit(main())

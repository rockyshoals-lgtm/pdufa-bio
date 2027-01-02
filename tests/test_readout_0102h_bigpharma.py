"""Guard (2027-01-02 ET): thirteen Phase 3 results that large US-listed drugmakers (LLY, PFE, MRK, JNJ, ABBV, BMY)
announced from Oct 1 to Dec 31, 2026 on their own newsrooms, for trials pdufa.bio never listed, went up as rows
already Reported (apply_0102h_bigpharma.py), plus one AbbVie 2027 window from the same releases. Each result stays
Reported on its release day with the company's own release as its source, keeps its outcome words and NCT, and has
its entry in readout_reported_manual.json; no trial appears twice."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS = ("https://www.prnewswire.com/news-releases/", "https://www.pfizer.com/news/press-release/",
         "https://www.merck.com/news/", "https://www.jnj.com/media-center/press-releases/",
         "https://news.abbvie.com/", "https://news.bms.com/news/details/2026/")
EXPECT = {  # id -> (reported day, ticker, outcome words, NCT stated or None)
    "readout_lly_2026-10-19-shine2": ("2026-10-19", "LLY", "Met primary endpoint", None),
    "readout_lly_2026-10-28-transcendt2d2": ("2026-10-28", "LLY", "Met primary endpoint", "NCT06260722"),
    "readout_lly_2026-11-09-attainosa": ("2026-11-09", "LLY", "Met primary endpoint", "NCT06649045"),
    "readout_pfe_2026-10-27-magnetismm32": ("2026-10-27", "PFE", "Met primary endpoint", "NCT06152575"),
    "readout_mrk_2026-11-20-trofuse015": ("2026-11-20", "MRK", "Met primary endpoint", "NCT06356311"),
    "readout_mrk_2026-12-15-atlasuc": ("2026-12-15", "MRK", "Met primary endpoint", "NCT06052059"),
    "readout_mrk_2026-12-16-coralreefcombo": ("2026-12-16", "MRK", "Met primary endpoint", "NCT07216482"),
    "readout_jnj_2026-11-07-iconicpsa1": ("2026-11-07", "JNJ", "Met primary endpoint with the 200 mg dose; the 400 mg dose missed it", "NCT06878404"),
    "readout_abbv_2026-10-22-intrepid": ("2026-10-22", "ABBV", "Met primary endpoint", "NCT06468228"),
    "readout_abbv_2026-12-14-stepuphs": ("2026-12-14", "ABBV", "Met primary endpoint", "NCT05889182"),
    "readout_bmy_2026-10-12-aloftipf": ("2026-10-12", "BMY", "Met primary endpoint (60 mg dose)", "NCT06003426"),
    "readout_bmy_2026-11-25-poetyksle1": ("2026-11-25", "BMY", "Met primary endpoint", "NCT05617677"),
    "readout_bmy_2026-11-25-poetyksle2": ("2026-11-25", "BMY", "Did not meet primary endpoint", "NCT05620407"),
}
GUIDED = {"readout_abbv_2027-12-31-stepuphs": ("2027-12-31", "ABBV", "expected in 2027")}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    allrows = json.loads(s[s.index('['):s.rindex(']') + 1])
    rows = {r['id']: r for r in allrows}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk, oc, nct) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('t') != tk or r.get('oc') != oc:
            bad.append(f'{rid} is no longer {tk} Reported {day} ({oc})')
        dd = r.get('_d') or {}
        src = dd.get('reported_source_url')
        if not src or r.get('url') != src or not src.startswith(HOSTS):
            bad.append(f'{rid} lost its company release link')
        if dd.get('nct_stated') != nct:
            bad.append(f'{rid} NCT changed ({dd.get("nct_stated")} != {nct})')
        if not m or m.get('reported_date') != day or m.get('source_url') != src or m.get('t') != tk:
            bad.append(f'{rid} lost or changed its reported entry')
        if nct:
            twins = [x['id'] for x in allrows if x['id'] != rid and x.get('type') == 'Readout'
                     and nct in ((x.get('_d') or {}).get('nct_stated'), (x.get('_d') or {}).get('nct_id'))
                     and x['id'] not in GUIDED]
            if twins:
                bad.append(f'{rid} trial {nct} also on {twins}')
    for rid, (day, tk, label) in GUIDED.items():
        r = rows.get(rid)
        if not r or r.get('st') != 'Guided' or r.get('d') != day or r.get('t') != tk \
                or (r.get('_d') or {}).get('guided_label') != label or day[:4] not in r['_d'].get('guidance_text', ''):
            bad.append(f'{rid} is no longer {tk} Guided {day} ({label})')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print(f'OK -- {len(EXPECT)} Oct-Dec 2026 big-pharma results stay Reported with their company releases, '
          f'and {len(GUIDED)} stated 2027 window stays Guided.')


if __name__ == '__main__':
    main()

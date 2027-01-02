"""Guard (2027-01-02 ET): thirteen Phase 2/3 and pivotal results that US-listed companies announced from Oct 1 to
Dec 31, 2026 for trials pdufa.bio never listed went up as rows already Reported (apply_0102g_results.py). Each stays
Reported on its release day with the company's SEC exhibit as its source, keeps its outcome words, and has its entry
in readout_reported_manual.json."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECT = {  # id -> (reported day, ticker, outcome words)
    "readout_alks_2026-12-16-vibrance3": ("2026-12-16", "ALKS", "Met primary endpoint"),
    "readout_bntx_2026-10-13-aheadmerit": ("2026-10-13", "BNTX",
                                           "Did not meet first dual primary endpoint (progression-free survival)"),
    "readout_bntx_2026-10-26-dynastybreast02": ("2026-10-26", "BNTX", "Met primary endpoint"),
    "readout_mane_2026-10-19-study304": ("2026-10-19", "MANE", "Met primary endpoint"),
    "readout_iron_2026-10-19-apollo": ("2026-10-19", "IRON", "Met primary endpoint"),
    "readout_guts_2026-10-16-remain1": ("2026-10-16", "GUTS", "Met six-month co-primary endpoint"),
    "readout_argx_2026-10-08-fb102": ("2026-10-08", "ARGX", "Met primary endpoint"),
    "readout_tlsa_2026-11-02-informms": ("2026-11-02", "TLSA", "Met dual primary endpoints"),
    "readout_gmab_2026-10-23-rainfol02": ("2026-10-23", "GMAB", "Met primary endpoint"),
    "readout_gsk_2026-11-25-ocean": ("2026-11-25", "GSK", "Met primary endpoint"),
    "readout_gsk_2026-10-26-artemis011": ("2026-10-26", "GSK", "Met primary endpoint"),
    "readout_valn_2026-11-09-s4v03": ("2026-11-09", "VALN", "Met primary endpoint"),
    "readout_avbp_2026-10-06-furvent": ("2026-10-06", "AVBP", "Did not meet primary endpoint"),
}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = {r['id']: r for r in json.loads(s[s.index('['):s.rindex(']') + 1])}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk, oc) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('t') != tk or r.get('oc') != oc:
            bad.append(f'{rid} is no longer {tk} Reported {day} ({oc})')
        src = (r.get('_d') or {}).get('reported_source_url')
        if not src or r.get('url') != src or not src.startswith('https://www.sec.gov/Archives/edgar/data/'):
            bad.append(f'{rid} lost its SEC release link')
        if not m or m.get('reported_date') != day or m.get('source_url') != src or m.get('t') != tk:
            bad.append(f'{rid} lost or changed its reported entry')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print(f'OK -- {len(EXPECT)} Oct-Dec 2026 results stay Reported with their SEC releases and outcome words.')


if __name__ == '__main__':
    main()

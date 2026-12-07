"""Guard (2026-12-02 ET): ten results (plus batch u, below) companies reported for readouts the site never listed (Nov 30-Dec 1, 2026,
and Can-Fite's Oct 26, 2026 release) went up as rows already Reported (apply_1126_readout_mine.py, status
new_reported, odin_cowork_dropbox/2026-12-02_readout_mine_n.json). Each stays Reported on its release day with the
company's release as its source, and each has its entry in readout_reported_manual.json. A dataset row and a
reported-list entry never share an id with another drug (the review of 2026-12-02 found ids could collide)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECT = {  # id -> (reported day, ticker)
    "readout_abbv_2026-12-01": ("2026-12-01", "ABBV"), "readout_abbv_2026-12-01-bretisiloc": ("2026-12-01", "ABBV"),
    "readout_tpst_2026-12-01": ("2026-12-01", "TPST"), "readout_urgn_2026-12-01": ("2026-12-01", "URGN"),
    "readout_jnj_2026-12-01": ("2026-12-01", "JNJ"), "readout_jnj_2026-11-30": ("2026-11-30", "JNJ"),
    "readout_pcvx_2026-12-01": ("2026-12-01", "PCVX"), "readout_tara_2026-11-30": ("2026-11-30", "TARA"),
    "readout_tara_2026-11-30-tara002": ("2026-11-30", "TARA"), "readout_canf_2026-10-26": ("2026-10-26", "CANF"),
    # batch u: Summit's HARMONi-3 squamous-cohort PFS result (Nov 30, 8-K Exhibit 99.1) had no row; argenx's
    # EMPASSION topline (Dec 2, 01:00 ET) marked its guided row reported
    "readout_smmt_2026-11-30": ("2026-11-30", "SMMT"), "readout_argx_2026-12-31": ("2026-12-02", "ARGX"),
    "readout_biib_2026-10-15": ("2026-12-03", "BIIB"), "readout_biib_2026-12-15-litifilima": ("2026-12-03", "BIIB"),
    "readout_incy_2026-10-15": ("2026-12-03", "INCY"), "readout_arwr_2026-12-04": ("2026-12-03", "ARWR"),
    "readout_jnj_2026-12-03": ("2026-12-03", "JNJ"), "readout_jnj_2026-12-02": ("2026-12-02", "JNJ"),
    "readout_mbrx_2026-12-03": ("2026-12-03", "MBRX"),
    "readout_cgon_2026-12-04": ("2026-12-04", "CGON"), "readout_jazz_2026-12-31": ("2026-12-04", "JAZZ"),
    "readout_jazz_2026-12-04": ("2026-12-04", "JAZZ"), "readout_stok_2026-12-07-zorevuners": ("2026-12-04", "STOK"),
    "readout_stok_2026-12-07": ("2026-12-04", "STOK"), "readout_xene_2026-12-05": ("2026-12-04", "XENE"),
    "readout_xene_2026-12-05-azetukalne": ("2026-12-04", "XENE"), "readout_xene_2026-12-07": ("2026-12-04", "XENE"),
    "readout_moln_2026-12-05": ("2026-12-04", "MOLN"),
    "readout_vstm_2026-12-05": ("2026-12-05", "VSTM"),
    "readout_hrmy_2026-12-31": ("2026-12-07", "HRMY"),
    "readout_lly_2026-12-07": ("2026-12-07", "LLY"),
    "readout_dnli_2026-12-07": ("2026-12-07", "DNLI"),
    "readout_eprx_2026-12-07": ("2026-12-07", "EPRX"),
}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = {r['id']: r for r in json.loads(s[s.index('['):s.rindex(']') + 1])}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('t') != tk:
            bad.append(f'{rid} is no longer {tk} Reported {day}')
        src = (r.get('_d') or {}).get('reported_source_url')
        if not src or r.get('url') != src or not src.startswith('https://'):
            bad.append(f'{rid} lost its release link')
        if not m or m.get('reported_date') != day or m.get('source_url') != src or m.get('t') != tk:
            bad.append(f'{rid} lost or changed its reported entry')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- the results reported before the site listed them stay Reported with their releases.')


if __name__ == '__main__':
    main()

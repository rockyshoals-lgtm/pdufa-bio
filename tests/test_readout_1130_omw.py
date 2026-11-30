"""Guard (2026-11-29 ET): the discontinued NUV-1511 registry estimate stays off the site and its page keeps a 301, and
BioStem's VLU readout stays on the meeting window the organizer publishes (apply_1130_omw_readouts.py has the
sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1130_omw_readouts import NUVB_ID, NUVB_NCT, BSEM_ID, BSEM, RETIRED_PAGES
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    bad = []
    for r in rows:
        blk = (r.get('_d') or {}).get('nct_id') or {}
        if r['id'] == NUVB_ID or (r.get('type') == 'Readout' and isinstance(blk, dict)
                                  and str(blk.get('nct') or '').upper() == NUVB_NCT):
            bad.append(f"{r['id']} (NUV-1511, discontinued Nov 26, 2025) is back")
    ret = json.load(open(os.path.join(ROOT, '_drug_pages_retired.json'), encoding='utf-8')).get('pages', {})
    for slug, to in RETIRED_PAGES.items():
        if ret.get(slug) != to:
            bad.append(f'/drug/{slug} lost its redirect to {to}')
    b = [r for r in rows if r['id'] == BSEM_ID]
    if b and b[0].get('st') == 'Guided':
        d = b[0].get('_d') or {}
        if d.get('guided_window') == BSEM['win'] and b[0].get('d') != BSEM['d']:
            bad.append(f"{BSEM_ID}: d {b[0].get('d')} is not the meeting's last day {BSEM['d']}")
        if d.get('guided_window') == '2026-12':
            bad.append(f'{BSEM_ID} fell back to "December 2026"; the meeting is Dec 6-9')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- NUV-1511 estimate stays off with its 301; BioStem VLU keeps the Dec 6-9 meeting window.')


if __name__ == '__main__':
    main()

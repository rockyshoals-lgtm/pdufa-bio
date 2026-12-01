"""Guard (2026-11-30 ET): seven company-guided readouts reported on Nov 30, 2026 stay Reported with their primary
release, keep the companies' own outcome words, and Pharming's summary never claims an endpoint it did not name
(apply_1201_dec_reported.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1201_dec_reported import FIX, REPORTED, CRSP_ID, CRSP_BAD
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = {r['id']: r for r in json.loads(s[s.index('['):s.rindex(']') + 1])}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for f in FIX:
        r, m = rows.get(f['id']), man.get(f['id'])
        if not r or r.get('st') != 'Reported' or r.get('d') != REPORTED or r.get('url') != f['url']:
            bad.append(f"{f['id']} is no longer Reported {REPORTED} with its release")
        if not m or m.get('outcome') != f['outcome'] or m.get('source_url') != f['url']:
            bad.append(f"{f['id']} lost its reported entry or outcome '{f['outcome']}'")
    p = man.get('readout_phar_2026-11-30') or {}
    if 'met' in (p.get('summary') or '').lower().replace('immune', '').split() or 'names no primary endpoint' not in p.get('summary', ''):
        bad.append('Pharming summary must say the release names no primary endpoint')
    c = rows.get(CRSP_ID)
    if c and CRSP_BAD in json.dumps(c):
        bad.append(f'{CRSP_ID} link fell back to the 2026/11/2 path')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- seven Nov 30 readouts stay Reported with their releases and the companies\' own outcome words.')


if __name__ == '__main__':
    main()

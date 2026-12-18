"""Guard (2026-12-09): Inventiva said on Dec 8, 2026 it cannot report NATiV3 topline in Q4 2026 and gave no new date,
so the Q4 row stays off until a sourced timeline exists; the two company-posted posters keep their resolution
(apply_1209_sweep.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1209_sweep import RETIRE, POSTERS
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    bad = []
    for r in rows:
        if r['id'] in RETIRE:
            bad.append(f"{r['id']} is back")
        if r.get('t') == 'IVA' and r.get('type') == 'Readout' and str(r.get('d', ''))[:7] in ('2026-10', '2026-11', '2026-12') \
                and r.get('st') in ('Guided', 'Estimated'):
            bad.append(f"{r['id']}: a Q4 2026 NATiV3 date contradicts Inventiva's Dec 8, 2026 release")
    by = {r['id']: r for r in rows}
    for rid, f in POSTERS.items():
        res = ((by.get(rid) or {}).get('_d') or {}).get('resolution') or {}
        if res.get('kind') != 'presentation' or res.get('date') != f['date']:
            bad.append(f'{rid} lost its company-posted presentation resolution')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- no Q4 2026 NATiV3 row; ARWR and PRAX posters keep their resolution.')


if __name__ == '__main__':
    main()

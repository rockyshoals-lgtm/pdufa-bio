"""Guard (2026-12-25): Biohaven's taldefgrobep alfa obesity trial (NCT07281495) is listed once, with the company's 2H
2027 timing; the registry estimate it replaced stays off (apply_1225ze_bhvn_duplicate.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1225ze_bhvn_duplicate import OLD, KEEP
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    bad = []
    for r in rows:
        blk = (r.get('_d') or {}).get('nct_id') or {}
        if r['id'] == OLD or (r.get('st') == 'Estimated' and isinstance(blk, dict)
                              and str(blk.get('nct') or '').upper() == 'NCT07281495'):
            bad.append(f"{r['id']} is back")
    keep = [r for r in rows if r['id'] == KEEP]
    if not keep or (keep[0].get('_d') or {}).get('nct_stated') != 'NCT07281495':
        bad.append(f'{KEEP} lost its NCT07281495')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- the taldefgrobep obesity trial is listed once, with Biohaven\'s 2H 2027 timing.')


if __name__ == '__main__':
    main()

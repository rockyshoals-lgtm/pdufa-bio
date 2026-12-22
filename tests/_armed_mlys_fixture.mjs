// Frozen fixture (2026-12-21): the Mineralys lorundrostat row as it was armed before its decision.
// The Dec 21 rebuild read Lohypto (lorundrostat) on the FDA's Novel Drug Approvals list (no. 61, dated Dec 18, 2026)
// and posted the decision before the Dec 22 goal date, so build_watch_armed.py no longer arms the row and the tests
// written around it (the Mineralys wordings and indication words) lost their subject. Importing this module puts the row back into the armed list, with its
// pre-decision status, for the test run only. It changes no site file.
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';

export const MLYS_ROW = {
  aliases: [], avoid: [], cik: 1933414, cls: ['aldosterone', 'synthase', 'inhibitor'], company: 'Mineralys Therapeutics, Inc.',
  d: '2026-12-22', feeds: [], forms: [], id: 'pdufa_mlys_2026-12-22', ind: ['Hypertension'], name: 'Lorundrostat',
  need: ['hypertension', 'blood pressure'], paren: ['MLS-101'], partners: [],
  phrases: ['hypertension', 'uncontrolled hypertension', 'resistant hypertension', 'high blood pressure', 'blood pressure'],
  shared: [], siblings: [], t: 'MLYS', terms: ['lorundrostat'], tok: ['lower', 'lowering', 'high'],
  url: '/pdufa/MLYS-lorundrostat',
};

if (!REAL.rows.some(r => r.id === MLYS_ROW.id)) REAL.rows.push({ ...MLYS_ROW });
REAL.status = REAL.status || {};
REAL.status[MLYS_ROW.id] = { dcd: '', oc: '', st: 'Upcoming', url: MLYS_ROW.url };

export default REAL;

// Frozen fixture (2026-12-16): the Praxis relutrigine (EMBOLD) row as it was armed before its decision.
// Praxis announced a complete response letter on Dec 15, 2026, so build_watch_armed.py no longer arms the row and
// tests written around the Dec 27 goal date (real-world wordings of a Praxis release or 8-K) lost their subject.
// Importing this module puts the row back into the armed list, with its pre-decision status, for the test run
// only. It changes no site file.
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';

export const PRAX_ROW = {
  aliases: [], avoid: [], cik: 1689548, cls: [], company: 'Praxis Precision Medicines Inc.', d: '2026-12-27',
  feeds: [], forms: [], id: 'pdufa_prax_2026-12-27', ind: ['DEEs', 'Developmental', 'encephalopathies', 'epileptic'],
  name: 'Relutrigine (PRAX-562) - (EMBOLD)',
  need: ['DEE', 'DEEs', 'epileptic', 'encephalopathy', 'encephalopathies', 'seizures', 'SCN2A', 'SCN8A'], paren: [],
  partners: [], phrases: ['developmental and epileptic encephalopathy', 'developmental and epileptic encephalopathies', 'DEE', 'DEEs'],
  shared: [], siblings: [], t: 'PRAX', terms: ['relutrigine', 'PRAX-562'],
  tok: ['seizures', 'associated', 'SCN2A', 'SCN8A', 'or', 'mutations', 'variants'], url: '/pdufa/PRAX-relutrigine',
};

if (!REAL.rows.some(r => r.id === PRAX_ROW.id)) REAL.rows.push({ ...PRAX_ROW });
REAL.status = REAL.status || {};
REAL.status[PRAX_ROW.id] = { dcd: '', oc: '', st: 'Upcoming', url: PRAX_ROW.url };

export default REAL;

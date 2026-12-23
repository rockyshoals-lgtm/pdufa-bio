// Frozen fixture (2026-12-23): the Gilead anito-cel row as it was armed before its decision.
// The FDA granted accelerated approval to anitocabtagene autoleucel (ZENDDMYA) on Dec 21, 2026 (FDA Cancer Approvals
// notice), two days before the Dec 23 goal date, so build_watch_armed.py no longer arms the row and the recall tests
// written around it (real-world wordings of a Gilead, Kite or Arcellx release) lost their subject. Importing this
// module puts the row back into the armed list, with its pre-decision status, for the test run only. It changes no
// site file.
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';

export const GILD_ROW = {
  aliases: ['Gilead Sciences', 'Gilead', 'Kite', 'Kite Pharma', 'Arcellx'], avoid: [], cik: 882095,
  cls: ['CAR', 'T-cell', 'cell', 'therapy', 'BCMA', 'BCMA-directed'], company: 'Gilead Sciences, Inc.', d: '2026-12-23',
  feeds: ['https://investors.gilead.com/rss/pressrelease.aspx'], forms: [], id: 'pdufa_gild_2026-12-23',
  ind: ['CAR-T', 'lines', 'multiple', 'myeloma', 'refractory', 'Relapsed', 'three'],
  name: 'Anito-cel (anitocabtagene autoleucel)', need: ['myeloma'], paren: [], partners: [],
  phrases: ['multiple myeloma', 'relapsed or refractory multiple myeloma', 'RRMM', 'myeloma'], shared: [], siblings: [],
  t: 'GILD', terms: ['anito-cel', 'anitocabtagene autoleucel'], tok: [], url: '/pdufa/GILD-anito-cel',
};

if (!REAL.rows.some(r => r.id === GILD_ROW.id)) REAL.rows.push({ ...GILD_ROW });
REAL.status = REAL.status || {};
REAL.status[GILD_ROW.id] = { dcd: '', oc: '', st: 'Upcoming', url: GILD_ROW.url };

export default REAL;

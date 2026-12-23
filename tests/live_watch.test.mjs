// node --test tests/live_watch.test.mjs   (run by tests/test_live_watch.py)
// The news watch must post only what its primary source says, and say nothing it cannot check.
// Headlines under a "red team" line are ones a red team (2026-11-27) got through an earlier version.
import test from 'node:test';
import assert from 'node:assert/strict';
import { headlineKind, check, bound, reconcile, etWallToMs, etIso, parseFeed, sentence, timeOk, clean, norm,
         exhibitHeadline, exhibitDate, pickRow, readControl, readState, isRetracted, pageDay, corrections, correctionHeadline, itemText, compareSource, sourcePrint, RECHECK_AT, sameNewsDay, newsDay, etDayStart, taglineSplit, taglineWhy, decisionKind } from '../pdufa_site_src/api/_live_check.mjs';
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';
import './_armed_vnda_fixture.mjs';   // the Vanda row stays armed for these tests after its Dec 11 CRL
import './_armed_prax_fixture.mjs';   // the Praxis relutrigine row stays armed for these tests after its Dec 15 CRL
import './_armed_mlys_fixture.mjs';   // the Mineralys lorundrostat row stays armed for these tests after its approval (FDA list, Dec 2026)
import './_armed_gild_fixture.mjs';   // the Gilead anito-cel row stays armed for these tests after its Dec 21 approval

const NOW = Date.parse('2026-12-01T21:10:00Z');           // Dec 1, 2026, 4:10 PM ET
const ago = min => NOW - min * 60000;
const TODAY = '2026-12-01';                                // the Eastern day of NOW

// Each test row carries the reviewed indication words of the real armed row for the same drug (_fast_lane.json).
const REVIEWED = ['phrases', 'tok', 'partners', 'forms', 'aliases', 'cls', 'paren'];
const realOf = o => REAL.rows.find(r => r.t === o.t && (r.terms || []).some(x => (o.terms || []).includes(x)));
const row = (o) => {
  const r = realOf(o) || {};
  return { terms: [], need: [], avoid: [], shared: [], ind: [], siblings: [], feeds: [], cik: null, company: '', name: '', url: '/pdufa/X',
           ...Object.fromEntries(REVIEWED.map(k => [k, r[k] || []])), ...o };
};
const ARMED = {
  publish: true, retract: {},
  rows: [
    row({ id: 'pdufa_mlys_2026-12-22', t: 'MLYS', company: 'Mineralys Therapeutics, Inc.', name: 'Lorundrostat', d: '2026-12-22',
          terms: ['lorundrostat'], need: ['hypertension', 'blood pressure'], cik: 1933414, url: '/pdufa/MLYS-lorundrostat',
          feeds: ['https://ir.mineralys.com/rss'] }),
    row({ id: 'pdufa_cort_2026-12-30', t: 'CORT', company: 'Corcept Therapeutics Incorporated', name: 'Relacorilant - (GRACE resubmission)',
          d: '2026-12-30', terms: ['relacorilant'], need: ['Cushing', 'hypercortisolism'], avoid: ['ovarian'], cik: 1088856 }),
    row({ id: 'pdufa_mrk_2027-02-15', t: 'MRK', company: 'Merck & Co., Inc.', name: 'Sacituzumab tirumotecan (sac-TMT) - endometrial cancer',
          d: '2027-02-15', terms: ['sacituzumab tirumotecan', 'sac-TMT', 'MK-2870'], need: ['endometrial'],
          avoid: ['breast', 'lung', 'NSCLC', 'gastric', 'cervical'], cik: 310158 }),
    row({ id: 'pdufa_bbio_2027-01-10', t: 'BBIO', company: 'BridgeBio Pharma, Inc.', name: 'Oral infigratinib - achondroplasia in children',
          d: '2027-01-10', terms: ['infigratinib'], need: ['achondroplasia'], avoid: ['hypochondroplasia', 'cholangiocarcinoma'], cik: 1743881 }),
    row({ id: 'pdufa_bbio_2027-02-01', t: 'BBIO', company: 'BridgeBio Pharma, Inc.', name: 'Encaleret - ADH1',
          d: '2027-02-01', terms: ['encaleret'], need: ['ADH1', 'autosomal dominant hypocalcemia', 'hypocalcemia'], cik: 1743881 }),
    row({ id: 'pdufa_bmy_2027-01-20', t: 'BMY', company: 'Bristol-Myers Squibb Company', name: 'Mezigdomide - myeloma',
          d: '2027-01-20', terms: ['mezigdomide'], need: ['carfilzomib', 'Kyprolis'], avoid: ['bortezomib', 'pomalidomide', 'daratumumab'], cik: 14272 }),
  ],
  status: { 'pdufa_mlys_2026-12-22': { st: 'Upcoming' }, 'pdufa_cort_2026-12-30': { st: 'Upcoming' } },
};
const edgar = (cik, title, o = {}) => check({ channel: 'edgar', cik, title, exDay: TODAY, atMs: ago(3), url: 'https://www.sec.gov/x', ...o }, ARMED, {}, NOW);
const mlys = (title, o = {}) => edgar(1933414, title, o);
// The real armed row for a drug, checked on an SEC filing by its sponsor dated the goal day, 3 minutes old.
const onRow = (t, title, match) => {
  const r = REAL.rows.find(x => x.t === t && (!match || x.terms.some(y => y.toLowerCase() === match.toLowerCase())));
  const now = Date.parse(r.d + 'T21:10:00Z');
  return check({ channel: 'edgar', cik: r.cik, title, exDay: r.d, atMs: now - 3 * 60000, url: 'https://www.sec.gov/rt4' },
               { ...REAL, status: {}, retract: {} }, {}, now);
};

test('approval and letter headlines read as decisions', () => {
  for (const t of [
    'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Uncontrolled Hypertension',
    'U.S. FDA Approves BioMarin\'s VOXZOGO (vosoritide) for Children with Hypochondroplasia',
    'FDA Approves Genentech\'s Enspryng, a First Treatment for MOGAD',
    'Hibsago (bepirovirsen) approved in the US for the treatment of chronic hepatitis B',
    'Inovio Announces FDA Accelerated Approval of VOCERYQ',
    'U.S. Food and Drug Administration Approves Lorundrostat',
  ]) assert.equal(headlineKind(t).kind, 'approval', t);
  for (const t of [
    'Achieve Life Sciences Receives Complete Response Letter from FDA for Cytisinicline NDA',
    'Unicycive Therapeutics Receives Complete Response Letter',
  ]) assert.equal(headlineKind(t).kind, 'crl', t);
});

test('a real decision on an armed drug posts, in each known shape, on each primary channel', () => {
  for (const t of [
    'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Uncontrolled Hypertension',
    'FDA Approves Mineralys\' Lorundrostat for Adults With Uncontrolled Hypertension',
    'U.S. Food and Drug Administration Approves Mineralys Therapeutics\' Lorundrostat for Hypertension',
    'Lorundrostat Receives U.S. FDA Approval for Hypertension',
    'Lorundrostat Approved by the FDA for High Blood Pressure',
    'Mineralys Announces the U.S. Food and Drug Administration Has Approved Lorundrostat for Hypertension',
    'FDA Approves Lorundrostat, First Aldosterone Synthase Inhibitor, for Uncontrolled Hypertension',
    'FDA Approves Lorundrostat for Hypertension in Adults Aged 18 Years and Older',
    'FDA Approves Lorundrostat, the First Aldosterone Synthase Inhibitor, for Uncontrolled Hypertension',
    'Mineralys Therapeutics Receives U.S. FDA Approval of LORVENZA (lorundrostat) Tablets for the Treatment of Hypertension',
    'FDA Grants Accelerated Approval to LORVENZA (lorundrostat) for Hypertension',
    'Mineralys announces FDA approval of lorundrostat for hypertension',
    'Mineralys Announces FDA Approval of Lorundrostat for the Treatment of Hypertension',
    'Mineralys Announce FDA Approval of Lorundrostat for Hypertension',
    'FDA Grants Full Approval to Lorundrostat for Hypertension',
    'Mineralys Receives Complete Response Letter from the FDA for Lorundrostat in Hypertension',
    'Mineralys Announces Receipt of Complete Response Letter for Lorundrostat for Hypertension',
    'FDA Issues Complete Response Letter for Lorundrostat in Hypertension',
    'Lorundrostat Receives Complete Response Letter in Hypertension',
    'FDA Approves Lorundrostat&#160;for&#160;Hypertension',
  ]) {
    const c = mlys(t);
    assert.equal(c.ok, true, `${t}: ${c.why}`);
  }
  assert.equal(check({ channel: 'rss', feed: 'https://ir.mineralys.com/rss', title: 'FDA Approves Lorundrostat for Hypertension', atMs: ago(2), url: 'https://ir.mineralys.com/a', fresh: true, exDay: TODAY }, ARMED, {}, NOW).ok, true);
  assert.equal(edgar(1088856, 'Corcept Announces FDA Approval of Relacorilant for Hypercortisolism (Cushing\'s Syndrome)').ok, true);
  assert.equal(edgar(14272, 'U.S. FDA Approves Mezigdomide in Combination With Carfilzomib and Dexamethasone for Relapsed Multiple Myeloma').ok, true);
  assert.equal(edgar(1743881, 'BridgeBio Receives FDA Approval of Encaleret for Autosomal Dominant Hypocalcemia Type 1 (ADH1)').ok, true);
  assert.equal(edgar(14272, 'U.S. FDA Approves Bristol Myers Squibb\'s Mezigdomide in Combination With Carfilzomib for Myeloma').ok, true);
  assert.equal(edgar(14272, 'FDA Approves Mezigdomide Plus Carfilzomib and Dexamethasone for Relapsed or Refractory Multiple Myeloma').ok, true);
});

// Real-looking headlines, one or more for every armed row, in the ways sponsors word a decision: they post.
test('recall: each armed row posts its own decision in the usual wordings', () => {
  for (const [t, h, m] of [
 ['VRTX','Vertex Pharmaceuticals Announces FDA Approval of Povetacicept for IgA Nephropathy'],
 ['GILD','Kite and Arcellx Announce U.S. FDA Approval of Anitocabtagene Autoleucel for Relapsed or Refractory Multiple Myeloma'],
 ["GILD","U.S. FDA Approves Kite's Anito-cel for Relapsed or Refractory Multiple Myeloma"],
 ['MLYS','FDA Approves Lorundrostat, First Aldosterone Synthase Inhibitor, for Uncontrolled Hypertension'],
 ['MLYS','FDA Approves LORVENZA (lorundrostat), First-in-Class Treatment for Uncontrolled Hypertension'],
 ['MLYS','U.S. FDA Approves LORVENZA (lorundrostat) to Lower Blood Pressure in Adults With Hypertension'],
 ['MLYS','Mineralys Announces the U.S. Food and Drug Administration Has Approved Lorundrostat for Hypertension'],
 ["EXEL","U.S. FDA Approves Exelixis' Zanzalintinib Plus Atezolizumab for Metastatic Colorectal Cancer"],
 ['NTLA','Intellia Therapeutics Announces FDA Approval of Lonvoguran Ziclumeran (lonvo-z), a One-Time Treatment for Hereditary Angioedema'],
 ['APMD','FDA Approves Apnimed\'s AD109 for Obstructive Sleep Apnea (OSA)'],
 ['ZBIO','Zenas BioPharma Announces FDA Approval of Obexelimab for IgG4-Related Disease'],
 ['QURE',"uniQure Announces FDA Accelerated Approval of AMT-130 for Huntington's Disease"],
 ['UNCY','Unicycive Announces FDA Approval of Oxylanthanum Carbonate for Hyperphosphatemia in Patients With Chronic Kidney Disease on Dialysis'],
 ['SVRA','Savara Announces FDA Approval of MOLBREEVI for Autoimmune Pulmonary Alveolar Proteinosis (aPAP)'],
 ['CGEM','FDA Approves Zipalertinib for Locally Advanced or Metastatic NSCLC With EGFR Exon 20 Insertion Mutations'],
 ['PRAX','Praxis Precision Medicines Announces FDA Approval of Relutrigine for Developmental and Epileptic Encephalopathies','relutrigine'],
 ['AXSM','Axsome Therapeutics Announces FDA Approval of AXS-12 for Cataplexy in Narcolepsy'],
 ['BLTE','Belite Bio Announces FDA Approval of Tinlarebant for Stargardt Disease'],
 ['IMNM','Immunome Announces FDA Approval of Varegacestat for Desmoid Tumors'],
 ['INBX','FDA Approves Ozekibart for Conventional Chondrosarcoma'],
 ['VNDA','Vanda Pharmaceuticals Announces FDA Approval of Imsidolimab for Generalized Pustular Psoriasis'],
 ['PVLA','Palvella Therapeutics Announces FDA Approval of QTORIN Rapamycin for Microcystic Lymphatic Malformations'],
 ['AQST','Aquestive Therapeutics Announces FDA Approval of Anaphylm for Severe Allergic Reactions Including Anaphylaxis'],
 ['PHVS','Pharvaris Announces FDA Approval of Deucrictibant for Acute Attacks of Hereditary Angioedema'],
 ['MRK',"FDA Approves Merck's Sacituzumab Tirumotecan for Previously Treated Endometrial Cancer"],
 ['CORT','Corcept Receives Complete Response Letter for Relacorilant in Hypercortisolism'],
 ['PRAX','Praxis Announces FDA Approval of Ulixacaltamide for Essential Tremor','ulixacaltamide'],
 ['BBIO','BridgeBio Announces FDA Approval of Encaleret for Autosomal Dominant Hypocalcemia Type 1','encaleret'],
  ]) { const c = onRow(t, h, m); assert.equal(c.ok, true, `${h}: ${c.why}`); }
});

test('everything that is not a new U.S. decision on that drug is held', () => {
  for (const t of [
    'Unicycive Therapeutics Announces FDA Acceptance of Oxylanthanum Carbonate New Drug Application Resubmission and PDUFA Date of March 25, 2027',
    'Mineralys Announces FDA Acceptance of Lorundrostat NDA for Hypertension',
    'Vertex Announces Extension of PDUFA Target Action Date by up to Three Months',
    'Lilly\'s Jaypirca recommended by CHMP for approval in the European Union',
    'MYQORZO Approved by the European Commission for Adults with Obstructive HCM',
    'Company Presents New Data on FDA-Approved Drug at ASH',
    'FDA Grants Priority Review to Lorundrostat NDA for Hypertension',
    'Mineralys Expects FDA Decision on Lorundrostat by December 22',
    'Capricor Provides Regulatory Update on Deramiocel BLA',
    'FDA Advisory Committee Votes in Favor of Lorundrostat for Hypertension',
    'Lorundrostat Now Available in the U.S. Following FDA Approval for Hypertension',
    'Company Withdraws NDA for Lorundrostat',
    'FDA Approves Lorundrostat and Issues Complete Response Letter for Second Indication',
    // ---- red team 1 ----
    'Mineralys Says FDA Has Not Approved Lorundrostat for Hypertension',
    'Mineralys Denies Reports That FDA Approved Lorundrostat for Hypertension',
    'FDA Rescinds Approval of Lorundrostat for Hypertension',
    'FDA Revokes Lorundrostat Approval in Hypertension',
    'FDA Approves New Manufacturing Site for Lorundrostat',
    'FDA Approves Lorundrostat Pivotal Protocol Amendment in Hypertension',
    'FDA Approval of Lorundrostat for Hypertension Triggers $50 Million Milestone',
    'Shareholder Alert: Investigation After FDA Approval of Lorundrostat',
    'Mineralys shares rise after FDA approval of Lorundrostat rival',
    'Mineralys Statement on FDA Approval of Competing Drug; Lorundrostat',
    'FDA Approves Rival Baxdrostat; Mineralys Comments on Lorundrostat',
    'Partner Received FDA Complete Response Letter; Lorundrostat Unaffected',
    'Mineralys Resolves Complete Response Letter for Lorundrostat',
    'Mineralys Responds to FDA Complete Response Letter for Lorundrostat',
    'Mineralys Announces Taiwan FDA Approval of Lorundrostat for Hypertension',
    'Mineralys Announces Saudi FDA Approval of Lorundrostat for Hypertension',
    'Mineralys Announces Jordan FDA Approval of Lorundrostat for Hypertension',
    'Mineralys Announces JFDA Approval of Lorundrostat for Hypertension',
    'Approval of Lorundrostat by Israel Ministry of Health Following FDA Approval',
    'Mineralys Announces Canadian Approval of Lorundrostat, Following FDA approval',
    'Lorundrostat Receives Approval in Hong Kong Following FDA Approval',
    'FDA Approves Lorundrostat; Com­pany Ex­pects Launch in Q1',
    'FDA Approves Generic Version of Lorundrostat',
    'FDA Approves Label Update for Lorundrostat',
    // ---- red team 2: a timetable or a status, the drug only near the verb, the indication elsewhere ----
    'FDA Decision on Lorundrostat for Hypertension Remains on Track',
    'Lorundrostat Advances Toward FDA Approval in Hypertension',
    'FDA Approval of Lorundrostat for Hypertension Set for December',
    'Mineralys Reiterates Guidance: FDA Approval of Lorundrostat for Hypertension Due in Q4',
    'Mineralys Awaits FDA Approval of Lorundrostat for Hypertension',
    'FDA Approval of Lorundrostat in Hypertension Is Next Milestone',
    'FDA Approves Baxdrostat for Hypertension, Also Reviewing Lorundrostat',
    'FDA Approves AstraZeneca\'s Baxdrostat With Lorundrostat Data Pending; Hypertension',
    'FDA Approves Lorundrostat in Chronic Kidney Disease; Hypertension Study Continues',
    'FDA Approves Lorundrostat in CKD, Hypertension Filing Planned',
    'FDA Approves Lorundrostat Higher Dose for Hypertension',
    'FDA Approves First Drug for Hypertension Since Lorundrostat',
    'FDA Approves Drug Similar to Lorundrostat for Hypertension',
    'Alternative to Lorundrostat Receives FDA Approval for Hypertension',
    'Mineralys Receives Complete Response Letter for Lorundrostat Partner Program in Hypertension',
    'FDA Approves Mineralys\' Lorundrostat',                                      // no indication: held
    'FDA Approves Lorundrostat — the first in Hypertension',                 // the indication in another clause
    'FDA Approves Lorundrostat for Hypertension &#8211; Mineralys',                // a second clause after a dash
    'FDA Approves Lorundrostat for CKD - Hypertension Approval Open',
    // ---- red team 3: a denial, approval of something else, an access programme, a quoted or hypothetical clause ----
    "Lorundrostat Hasn't Received a Complete Response Letter in Hypertension, Mineralys Says",
    "Mineralys: Lorundrostat Hasn't Received Complete Response Letter in Hypertension",
    "Lorundrostat Hasn't Been Approved by the FDA for Hypertension",
    "Lorundrostat Isn't Approved by FDA for Hypertension Yet",
    "Lorundrostat Won't Be Approved by the FDA for Hypertension This Year",
    'Lorundrostat Cannot Be Approved by FDA for Hypertension Before 2027',
    'Lorundrostat (MLS-101) Unlikely Approved by FDA for Hypertension',
    'Lorundrostat Receives FDA Approval to Begin Pivotal Trial in Hypertension',
    'Lorundrostat Receives FDA Approval for Phase 3 Trial in Hypertension',
    'FDA Approves Phase 3 Lorundrostat Trial in Hypertension',
    'Mineralys Receives FDA Approval of Pivotal Lorundrostat Trial in Hypertension',
    'FDA Grants Approval to Lorundrostat Trial Design in Hypertension',
    'FDA Approves Lorundrostat Pediatric Waiver Request in Hypertension',
    'FDA Approves Lorundrostat REMS Modification for Hypertension',
    'Lorundrostat Receives FDA Approval Pathway Clarity in Hypertension',
    'Mineralys Announces FDA Approval of Lorundrostat Proprietary Name for Hypertension',
    'Lorundrostat Approved by FDA for Compassionate Use in Hypertension',
    'FDA Approves Lorundrostat for Early Access in Resistant Hypertension',
    'Mineralys Warns of Fake Release Claiming the FDA Approves Lorundrostat for Hypertension',
    'Mineralys Retracts Erroneous Release Stating That the FDA Approves Lorundrostat for Hypertension',
    'Mineralys Will Hire 200 Reps Once the FDA Approves Lorundrostat for Hypertension',
    'Mineralys Hopes the FDA Approves Lorundrostat for Hypertension by Year End',
    'Correction: Lorundrostat Receives FDA Approval for Hypertension Headline Was Issued in Error',
    'Erroneous Headline Lorundrostat Receives FDA Approval for Hypertension Retracted by Mineralys',
    'Lorundrostat Receives FDA Approval for Hypertension, Mineralys Mistakenly Said; Correction Issued',
    'FDA Approves Baxdrostat Beating Lorundrostat in Hypertension',
    'Lorundrostat Challenger Baxdrostat Receives FDA Approval for Hypertension',
    'Lorundrostat Receives FDA Approval in Ghana for Hypertension',
    'Ghana-FDA Approves Lorundrostat for Hypertension',
    'Lorundrostat Receives Complete Response Letter Rescission in Hypertension',
    'FDA Approves Lorundrostat for Hypertension?',
    'Acme Announces FDA Approval of Lorundrostat for Hypertension',               // not the sponsor's own name
    'FDA Approves Once-Daily Lorundrostat for Hypertension',
  ]) {
    const c = mlys(t);
    assert.equal(c.ok, false, `should hold: ${t}`);
  }
});

test('the decision must be tied to the drug and its indication in a known shape', () => {
  const M = ARMED.rows[0];
  assert.equal(bound('FDA Approves Mineralys\' Lorundrostat for Hypertension', 'approval', M), true);
  assert.equal(bound('FDA Approves Mineralys\' Lorundrostat', 'approval', M), false, 'no indication');
  assert.equal(bound('FDA Approves Acme\'s Lorundrostat for Hypertension', 'approval', M), false);
  assert.equal(bound('FDA Approves Baxdrostat; Lorundrostat Review Continues', 'approval', M), false);
  assert.equal(bound('FDA Approves a Treatment for Hypertension From a Company Whose Pipeline Includes the Investigational Lorundrostat', 'approval', M), false);
  assert.equal(bound('FDA Approves Keytruda Plus Lorundrostat for Hypertension', 'approval', M), false);
  assert.equal(bound('FDA Approves Keytruda, Lorundrostat for Hypertension', 'approval', M), false);
  assert.equal(bound('FDA approves higher-dose lorundrostat for hypertension', 'approval', M), false);
  assert.equal(bound('Mineralys Receives Complete Response Letter for Lorundrostat in Hypertension', 'crl', M), true);
  assert.equal(bound('Mineralys Receives Complete Response Letter for Lorundrostat NDA for Hypertension', 'crl', M), true);
  assert.equal(bound('Mineralys Receives Complete Response Letter for Lorundrostat', 'crl', M), false, 'a letter that names no indication is held');
  assert.equal(bound('Receives Complete Response Letter for Lorundrostat in Hypertension', 'crl', M), false);
  assert.equal(norm('U.S. Food and Drug Administration (FDA) Approves X'), 'U.S. FDA Approves X');
});

test('one application: its indication, none of its avoid words, no other armed drug', () => {
  const c = t => edgar(1088856, t);
  assert.equal(c('Corcept Announces FDA Approval of Relacorilant').ok, false);
  assert.equal(c('FDA Approves Corcept\'s Relacorilant for Platinum-Resistant Ovarian Cancer').ok, false);
  assert.equal(c('FDA Approves Relacorilant for Hypercortisolism; Ovarian Cancer Review Continues').ok, false);
  const b = t => edgar(1743881, t);
  assert.equal(b('FDA Approves BridgeBio\'s Infigratinib for Children With Achondroplasia').ok, true, b('FDA Approves BridgeBio\'s Infigratinib for Children With Achondroplasia').why);
  assert.equal(b('FDA Approves Infigratinib for Cholangiocarcinoma').ok, false);
  assert.equal(b('FDA Approves Infigratinib for Achondroplasia and Hypochondroplasia').ok, false);
  assert.equal(b('FDA Approves Infigratinib for Achondroplasia; Encaleret Review Continues').ok, false, 'names another armed drug');
  const bm = t => edgar(14272, t);
  assert.equal(bm('FDA Approves Mezigdomide With Bortezomib and Dexamethasone, After Carfilzomib').ok, false);
  const p = pickRow('FDA Approves Lorundrostat for Hypertension', 'approval', [ARMED.rows[0]], ARMED.rows);
  assert.equal(p.row.id, 'pdufa_mlys_2026-12-22');
});

test('a word cut from another drug\'s name never matches (sacituzumab govitecan vs sac-TMT)', () => {
  const m = t => edgar(310158, t);
  assert.equal(m('FDA Approves Merck\'s KEYTRUDA Plus Gilead\'s Sacituzumab Govitecan for Breast Cancer').ok, false);
  assert.equal(m('FDA Approves Merck\'s Sacituzumab Tirumotecan (sac-TMT) for Endometrial Cancer').ok, true);
  assert.equal(m('FDA Approves Merck\'s Sacituzumab Tirumotecan for Endometrial Cancer and Breast Cancer').ok, false);
});

test('an SEC filing is judged on its exhibit\'s own headline and its dateline day', () => {
  const ex = '<html><body><p>Exhibit 99.1</p><p><b>Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension</b></p>'
    + '<p>RADNOR, Pa., Dec. 1, 2026 (GLOBE NEWSWIRE) -- Mineralys today announced</p></body></html>';
  assert.equal(exhibitHeadline(ex), 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension');
  assert.equal(exhibitDate(ex), '2026-12-01');
  assert.equal(exhibitDate('<p>Headline of the release goes here</p><p>SAN DIEGO--(BUSINESS WIRE)--Dec. 1, 2026--Text</p>'), '2026-12-01');
  assert.equal(exhibitDate('<p>Headline of the release goes here</p><p>LEIDEN, the Netherlands, Dec. 1, 2026 (GLOBE NEWSWIRE) -- Text</p>'), '2026-12-01');
  assert.equal(exhibitHeadline('<p>Mineralys Receives Complete Response Letter for Lorundrostat in Hypertension</p><p>Reissued December 1, 2026</p><p>RADNOR, Pa., June 2, 2026 -- x</p>'), '', 'a date before the dateline');
  assert.equal(exhibitHeadline('<p><b>FDA Approves Lorundrostat<br>for Hypertension in Adults</b></p><p>RADNOR, Pa., Dec. 1, 2026 -- x</p>'), 'FDA Approves Lorundrostat for Hypertension in Adults');
  const noDate = '<p>Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension</p><p>Mineralys today announced</p>';
  assert.equal(exhibitHeadline(noDate), '');
  const inducement = '<p>Mineralys Therapeutics Announces Inducement Grants</p><p>RADNOR, Pa., Dec. 1, 2026 -- focused on lorundrostat, after the FDA approved its site</p>';
  assert.equal(mlys(exhibitHeadline(inducement)).ok, false);
  const t = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  assert.equal(mlys(t, { exDay: '' }).ok, false, 'no dateline');
  assert.equal(mlys(t, { exDay: '2026-06-02' }).ok, false, 'an old release re-filed');
  assert.equal(mlys(t, { exDay: '2026-11-30' }).ok, true, 'a day apart is the same news');
});

test('the source must be the sponsor\'s own', () => {
  const t = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  assert.equal(edgar(999, t).ok, false);
  assert.equal(check({ channel: 'rss', feed: 'https://evil.example/rss', title: t, atMs: ago(2), url: 'https://evil.example/a' }, ARMED, {}, NOW).ok, false);
  assert.equal(check({ channel: 'fda', title: t, atMs: ago(2), url: 'https://www.fda.gov/x' }, ARMED, {}, NOW).ok, false);
  // a newswire release alone never posts: a forger writes its headline, ticker and dateline
  const w = { channel: 'wire', ticker: 'MLYS', title: t, atMs: ago(2), url: 'https://www.globenewswire.com/news-release/x', wirePageTitle: t,
              wireLead: '(GLOBE NEWSWIRE) -- Mineralys Therapeutics, Inc. (Nasdaq: MLYS)' };
  assert.equal(check(w, ARMED, {}, NOW).ok, false);
  // a feed item must link to the sponsor's own site
  const f = { channel: 'rss', feed: 'https://ir.mineralys.com/rss', title: t, atMs: ago(2), fresh: true, exDay: TODAY };
  assert.equal(check({ ...f, url: 'https://ir.mineralys.com/news/1' }, ARMED, {}, NOW).ok, true);
  assert.equal(check({ ...f, url: 'https://www.mineralys.com/news/1' }, ARMED, {}, NOW).ok, true);
  assert.equal(check({ ...f, url: 'https://evil.example/news/1' }, ARMED, {}, NOW).ok, false);
  assert.equal(check({ ...f, url: 'http://ir.mineralys.com/news/1' }, ARMED, {}, NOW).ok, false);
  assert.equal(check({ ...f, url: 'https://careers.mineralys.com/news/1' }, ARMED, {}, NOW).ok, false, 'another subdomain');
  // a feed item must be new since the watch first read the feed, and its page must carry the same day's dateline
  assert.equal(check({ ...f, url: 'https://ir.mineralys.com/news/1', fresh: false }, ARMED, {}, NOW).ok, false);
  assert.equal(check({ ...f, url: 'https://ir.mineralys.com/news/1', exDay: '' }, ARMED, {}, NOW).ok, false);
  assert.equal(check({ ...f, url: 'https://ir.mineralys.com/news/1', exDay: '2025-02-04' }, ARMED, {}, NOW).ok, false);
  // the same source is never posted twice, even under another row id
  assert.equal(check({ ...f, url: 'https://ir.mineralys.com/news/1' }, ARMED, { old_id: { source: { url: 'https://ir.mineralys.com/news/1' } } }, NOW).ok, false);
});

test('stale, out-of-window, already posted, withdrawn by hand or already decided: no post', () => {
  const t = 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension';
  assert.equal(mlys(t, { atMs: ago(13 * 60) }).ok, false);
  assert.equal(mlys(t, { atMs: NaN }).ok, false);
  assert.equal(mlys(t, { atMs: NOW + 30 * 60000 }).ok, false);
  const it = { channel: 'edgar', cik: 1933414, title: t, exDay: TODAY, url: 'https://www.sec.gov/x', atMs: ago(2) };
  assert.equal(check(it, ARMED, { 'pdufa_mlys_2026-12-22': {} }, NOW).ok, false);
  assert.equal(check(it, { ...ARMED, status: { 'pdufa_mlys_2026-12-22': { st: 'Decided', oc: 'Approved' } } }, {}, NOW).ok, false);
  assert.equal(check(it, { ...ARMED, retract: { 'pdufa_mlys_2026-12-22': 'Posted in error.' } }, {}, NOW).ok, false);
  for (const v of ['', false, 0, null]) assert.equal(check(it, { ...ARMED, retract: { 'pdufa_mlys_2026-12-22': v } }, {}, NOW).ok, false, `retract reason ${JSON.stringify(v)}`);
  assert.equal(check(it, { ...ARMED, stopped: { 'https://www.sec.gov/x': ago(30) } }, {}, NOW).ok, false, 'first seen while stopped');
  assert.equal(check(it, { ...ARMED, stopAt: ago(1) }, {}, NOW).ok, false, 'published before the last stopped minute');
  assert.equal(check({ ...it, atMs: NaN }, { ...ARMED, stopAt: ago(60) }, {}, NOW).ok, false, 'no source time after a stop');
  assert.equal(check(it, { ...ARMED, stopAt: ago(3) }, {}, NOW).ok, true, 'published after posting resumed');
  assert.equal(isRetracted(['pdufa_mlys_2026-12-22'], 'pdufa_mlys_2026-12-22'), false, 'only a plain object is a retract list (readControl stops on any other)');
  assert.notEqual(timeOk(NOW, NOW, '2027-09-01'), '');            // more than 120 days before the goal
  assert.equal(timeOk(NOW, NOW, '2026-12-22'), '');
});

test('self-heal: confirm the same outcome on the same day; retract another outcome or by hand', () => {
  const src = { published_at: '2026-12-01T16:05:00-05:00' };
  const pub = { a: { id: 'a', kind: 'approval', status: 'posted', source: src }, b: { id: 'b', kind: 'approval', status: 'posted', source: src },
                c: { id: 'c', kind: 'crl', status: 'posted', source: src }, d: { id: 'd', kind: 'approval', status: 'posted', source: src },
                e: { id: 'e', kind: 'approval', status: 'posted', source: src, page: '/pdufa/E' },
                f: { id: 'f', kind: 'approval', status: 'posted', source: src, page: '/pdufa/F' } };
  const out = reconcile(pub, { retract: { d: 'Posted on the wrong application.' },
    status: { a: { st: 'Decided', oc: 'Approved', dcd: '2026-12-01', url: '/fda-decision/A' }, b: { st: 'Decided', oc: 'CRL', dcd: '2026-12-01' },
              c: { st: 'Upcoming' }, e: { st: 'Decided', oc: 'Approved', dcd: '2027-02-10', url: '/fda-decision/E' },
              f: { st: 'Decided', oc: 'Approved', dcd: '2026-11-30', url: '//evil.example/x' } } }, NOW);
  // not confirmed three days after the source (by the clock): withdrawn, a blank outcome too; a bare true gets a reason
  const late = reconcile({ g: { id: 'g', kind: 'approval', status: 'posted', source: src }, h: { id: 'h', kind: 'approval', status: 'posted', source: src },
                           i: { id: 'i', kind: 'approval', status: 'posted', source: src }, j: { id: 'j', kind: 'approval', status: 'posted', source: src } },
    { as_of: '2026-12-04', retract: { j: true }, status: { g: { st: 'Upcoming' }, h: { st: 'Decided', oc: '', dcd: '2026-12-01' } } }, NOW + 3 * 86400000);
  assert.equal(late.g.status, 'retracted');
  assert.equal(late.h.status, 'retracted', 'decided with no outcome three days on');
  assert.equal(late.i.status, 'retracted', 'no reviewed record at all');
  assert.equal(late.j.retract_reason, 'Withdrawn by pdufa.bio.');
  assert.equal(reconcile({ g: { id: 'g', kind: 'approval', status: 'posted', source: src } }, { as_of: '2026-12-02', status: { g: { st: 'Upcoming' } } }, NOW + 86400000).g.status, 'posted');
  assert.equal(out.a.status, 'confirmed'); assert.equal(out.a.page, '/fda-decision/A');
  assert.equal(out.b.status, 'retracted'); assert.match(out.b.retract_reason, /CRL/);
  assert.equal(out.c.status, 'posted');
  assert.equal(out.d.status, 'retracted'); assert.equal(out.d.retract_reason, 'Posted on the wrong application.');
  assert.equal(out.e.status, 'posted', 'approved, but on another day: left posted for now');
  assert.equal(reconcile({ e: pub.e }, { status: { e: { st: 'Decided', oc: 'Approved', dcd: '2027-02-10' } } }, NOW + 3 * 86400000).e.status, 'retracted', '... and withdrawn three days on');
  // a confirmed post is withdrawn when the record later says otherwise; "Complete Response Letter" is a letter
  const conf = { id: 'k', kind: 'approval', status: 'confirmed', source: src };
  assert.equal(reconcile({ k: conf }, { status: { k: { st: 'Decided', oc: 'CRL', dcd: '2026-12-01' } } }, NOW).k.status, 'retracted');
  const crl = { id: 'l', kind: 'crl', status: 'posted', source: src };
  assert.equal(reconcile({ l: crl }, { status: { l: { st: 'Decided', oc: 'Complete Response Letter', dcd: '2026-12-01' } } }, NOW).l.status, 'confirmed');
  // a stalled build cannot keep a post up: the three days run on the clock
  assert.equal(reconcile({ g: { id: 'g', kind: 'approval', status: 'posted', source: src } }, { as_of: '2026-11-20', status: { g: { st: 'Upcoming' } } }, NOW + 3 * 86400000).g.status, 'retracted');
  assert.deepEqual(Object.keys(reconcile({ x: null, y: pub.a }, { status: {} }, NOW)), ['y'], 'a null post is dropped');
  assert.equal(out.f.status, 'confirmed'); assert.equal(out.f.page, '/pdufa/F', 'a page link stays on pdufa.bio');
});

test('text is cleaned before it is read', () => {
  assert.equal(clean('OXNIMBI™ approved'), 'OXNIMBI approved');
  assert.equal(clean('OXNIMBI&#8482; approved'), 'OXNIMBI approved');
  assert.equal(clean('Com­pany ex​pects'), 'Company expects');
  assert.equal(clean('Merck&#x2019;s'), "Merck's");
  assert.equal(clean('Merck&#8217;s &ndash; A&amp;B'), "Merck's - A&B");
  assert.equal(clean('a &#60;img onerror=x&#62; b'), 'a img onerror=x b');
});

test('times: Eastern with the zone, never guessed', () => {
  assert.equal(new Date(etWallToMs('2026-11-20 19:55:00')).toISOString(), '2026-11-21T00:55:00.000Z');   // EST
  assert.equal(new Date(etWallToMs('2026-07-01 09:30:00')).toISOString(), '2026-07-01T13:30:00.000Z');   // EDT
  assert.ok(Number.isNaN(etWallToMs('2026-11-01 01:30:00')), 'the fall-back hour happens twice: unknown');
  assert.ok(Number.isNaN(etWallToMs('2026-03-08 02:30:00')), 'the spring-forward hour never happens');
  assert.equal(etIso(Date.parse('2026-11-21T00:55:00Z')), '2026-11-20T19:55:00-05:00');
  const feed = d => parseFeed(`<rss><item><title>A</title><link>https://x/a</link><pubDate>${d}</pubDate></item></rss>`)[0].atMs;
  assert.equal(new Date(feed('Mon, 30 Nov 2026 16:05:00 -0500')).toISOString(), '2026-11-30T21:05:00.000Z');
  for (const d of ['Mon, 30 Nov 2026 16:05:00', 'Thu, 27 Nov 2026 GMT', 'Nov 27, 2026 EST', '2026-11-27Z',
                   'Thu, 27 Nov 2026 00:00:00 GMT', '2026-11-27T00:00:00-05:00', 'Nov 27, 2026 12:00 AM EST'])
    assert.ok(Number.isNaN(feed(d)), `not a time: ${d}`);
  // the first publication time, not a later edit
  const atom = parseFeed('<feed><entry><title>A</title><link href="https://x/a"/><published>2026-11-30T16:05:00-05:00</published><updated>2026-12-01T09:00:00-05:00</updated></entry></feed>')[0];
  assert.equal(new Date(atom.atMs).toISOString(), '2026-11-30T21:05:00.000Z');
});

test('the posted sentence quotes the source headline and attributes it', () => {
  const r = ARMED.rows[0];
  const h = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  assert.equal(sentence({ channel: 'edgar', form: '8-K', title: h }, r), `Mineralys Therapeutics' SEC filing (8-K) says: "${h}"`);
  assert.equal(sentence({ channel: 'edgar', form: '8-K', title: h }, { ...r, company: 'Merck & Co., Inc.' }).startsWith("Merck's SEC filing"), true);
  assert.match(sentence({ channel: 'wire', url: 'https://www.businesswire.com/x', title: h }, r), /release on Business Wire says: "/);
  assert.equal(sentence({ channel: 'rss', title: h }, { ...r, company: 'Harmony Biosciences Holdings, Inc.' }).startsWith("Harmony Biosciences' news release says"), true);
});

// ---- red team 4: every input below posted on an earlier version. Each is checked on the real armed row, with an
// SEC filing by the sponsor dated the goal day, 3 minutes old. ----
test('red team 4: another disease, line, regimen or population is held', () => {
  for (const [t, title, m] of [
    ['MLYS', 'FDA Approves Lorundrostat for Pulmonary Arterial Hypertension'],
    ['APMD', 'FDA Approves AD109 for Central Sleep Apnea'],
    ['BMY', 'U.S. FDA Approves Mezigdomide for Patients With Carfilzomib-Refractory Multiple Myeloma'],
    ['BMY', 'FDA Approves Mezigdomide for Relapsed Multiple Myeloma Previously Treated With Carfilzomib'],
    ['CGEM', 'FDA Approves Zipalertinib for NSCLC With EGFR PACC Mutations'],
    ['CGEM', 'Cullinan Therapeutics Announces FDA Approval of Zipalertinib for EGFR-Mutant NSCLC in Combination With Amivantamab'],
    ['BBIO', 'BridgeBio Announces FDA Approval of Encaleret for Chronic Hypoparathyroidism', 'encaleret'],
    ['PRAX', 'FDA Approves Relutrigine for Seizures in Dravet Syndrome', 'relutrigine'],
    ['PRAX', 'FDA Approves Relutrigine for Focal Onset Seizures in Adults', 'relutrigine'],
    ['PHVS', 'FDA Approves Deucrictibant for Acquired Angioedema Attacks'],
    ['PHVS', 'FDA Approves Deucrictibant Oral Solution for HAE Attacks in Children'],
    ['PHVS', 'FDA Approves Deucrictibant for HAE Attacks in Children'],
    ['CORT', 'FDA Approves Relacorilant for Pancreatic Cancer Patients With Cushing Features'],
    ['MRK', 'FDA Approves Sac-TMT for Endometrial Cancer in Combination With Lenvatinib'],
    ['EXEL', 'FDA Approves Zanzalintinib for Colorectal Cancer in Combination With Bevacizumab'],
    ['MLYS', 'FDA Approves Lorundrostat for CKD Patients Without Hypertension'],
    ['MLYS', 'FDA Approves Lorundrostat for Primary Aldosteronism Instead of Hypertension'],
    ['MLYS', 'FDA Approves Lorundrostat for Kidney Disease Other Than Hypertension'],
    ['MLYS', 'FDA Approves Lorundrostat, the First Drug Studied Beyond Hypertension, for Primary Aldosteronism'],
    ['MLYS', 'FDA Approves Lorundrostat, the First Treatment for Hypertension, for Primary Aldosteronism'],
    // a combination, a competitor, a supplement or another form in the drug's place
    ['MLYS', 'FDA Approves Lorundrostat (With Amlodipine) for Hypertension'],
    ['MLYS', 'FDA Approves Lorvenza Duo (lorundrostat and amlodipine) for Hypertension'],
    ['MLYS', 'FDA Approves Baxdrostat (Unlike Lorundrostat) for Hypertension'],
    ['MLYS', 'FDA Approves Baxdrostat (Lorundrostat Comparator) for Hypertension'],
    ['MLYS', 'FDA Approves Teva ANDA (Lorundrostat) for Hypertension'],
    ['MLYS', 'FDA Approves ANDA (Lorundrostat) for Hypertension'],
    ['MLYS', 'FDA Approves Lorundrostat (sNDA) for Hypertension'],
    ['MLYS', 'FDA Approves Lorundrostat Injection for Hypertension'],
    ['BMY', 'FDA Approves Mezigdomide (With Elotuzumab) for Kyprolis-Refractory Myeloma'],
    // a second meaning after the indication: a denial, a timetable, a past event, a hypothetical
    ...['Is Untrue', 'Headline Incorrect', 'Is Inaccurate', 'Hoax Debunked', 'According to Unverified Social Media Posts',
        'Soon', 'by Year-End', 'in Q1 2027', 'Will Follow', 'Must Wait', 'Hinges on Inspection', 'Unless Mineralys Misses Deadline',
        'in 2024', 'in Dogs', 'Then Pulls It Days Later', 'in June', 'in Adults in Europe']
      .map(x => ['MLYS', `FDA Approves Lorundrostat for Hypertension ${x}`]),
    ['MLYS', 'Lorundrostat Approved by the FDA for Hypertension Soon'],
    ['MLYS', 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension by Year-End'],
    ['MLYS', 'Mineralys Receives Complete Response Letter for Lorundrostat in Hypertension Last Year'],
    ['MLYS', 'Mineralys Receives Complete Response Letter for Lorundrostat in Hypertension in 2025'],
    ['MLYS', 'Lorundrostat Receives Complete Response Letter in Hypertension in June'],
    ['MLYS', 'FDA Issues Complete Response Letter for Lorundrostat in Hypertension Nine Months Ago'],
    ['MLYS', 'Lorundrostat Receives Complete Response Letter in Hypertension Overturned on Appeal'],
    ['MLYS', 'Lorundrostat Receives Complete Response Letter in Hypertension Lifted'],
    // separators, quote marks and look-alike or invisible characters
    ...['–Mineralys Denial', ' -Satire', ' ⸺ Satire', ' / Satire', ' ~ Satire Piece', ' ¦ Spoof', ' · Spoof', ' ･ Spoof',
        ' ؛ Spoof', ' ︰ Spoof', ' ꞉ Spoof', ' ⁏ Spoof', ' «Satire»', ' (Satire)', ' Is Fаke', ' N⁡ot', ' N͏ot', ' Fake️',
        ' \u{E0046}\u{E0041}\u{E004B}\u{E0045}', '᠎ Fake']
      .map(x => ['MLYS', `FDA Approves Lorundrostat for Hypertension${x}`]),
  ]) {
    const c = onRow(t, title, m);
    assert.equal(c.ok, false, `should hold: ${title}`);
  }
});

test('red team 4: an exhibit is read whole, never in part', () => {
  const D = '<p>RADNOR, Pa., Dec. 22, 2026 -- Mineralys today announced</p>';
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const post = html => onRow('MLYS', exhibitHeadline(html, ['Mineralys Therapeutics, Inc.'])).ok;
  assert.equal(post(`<p>Exhibit 99.1</p><p>Mineralys Therapeutics, Inc.</p><p>${H}</p>${D}`), true, 'labels and the letterhead name are skipped');
  for (const html of [
    `<p>RETRACTION</p><p>${H}</p>${D}`,
    `<p>CORRECTION</p><p>${H}</p>${D}`,
    `<p>Fake release notice</p><p>${H}</p>${D}`,
    `<!-- <p>FDA Approves Lorundrostat for Hypertension</p> --><p>Mineralys Announces FDA Extension</p>${D}`,
    `<div style="display:none"><p>${H}</p></div><p>Mineralys Announces FDA Extension</p>${D}`,
    `<div style="display: none"><p>${H}</p></div>${D}`,
    `<p hidden>${H}</p>${D}`,
    `<p><s>${H}</s></p><p>Mineralys Withdraws Erroneous Release</p>${D}`,
    `<p><strike>${H}</strike></p>${D}`,
    `<p><del>${H}</del></p>${D}`,
    `<p style="text-decoration: line-through">${H}</p>${D}`,
    `<head><title>Lorundrostat Receives Complete Response Letter in Hypertension</title></head><body>${D}`,
    `<p>Lorundrostat Receives Complete Response Letter in Hypertension</p><p>(Originally issued 06/02/2026)</p>${D}`,
    `<p>FDA Approves Lorundrostat for Hypertension</p><p>Rumor Denied by Company; FDA Review Continues</p>${D}`,
  ]) assert.equal(post(html), false, html);
  assert.equal(exhibitHeadline(`<p>FDA Approves Lorundrostat</p><p>for Hypertension</p>${D}`), 'FDA Approves Lorundrostat for Hypertension', 'a headline over two blocks');
  assert.equal(exhibitDate(`<p>${H}</p><p>(Originally issued 2026-06-02)</p>${D}`), '');
});

test('red team 4: the owner\'s control and a damaged store fail safe', () => {
  assert.deepEqual(readControl(null), {});
  assert.deepEqual(readControl('{"publish":true}'), { publish: true });
  assert.deepEqual(readControl('{"retract":{"pdufa_mlys_2026-12-22":""}}'), { retract: { 'pdufa_mlys_2026-12-22': '' } });
  for (const bad of ['{"retract":["pdufa_mlys_2026-12-22"]}', '{"retract":"pdufa_mlys_2026-12-22"}', '{"retract":null}',
                     '{"publish":"false"}', '{"publish":"true"}', '{"hide":"yes"}', '{"Publish":false}', 'false', 'off', '[]', '{bad'])
    assert.deepEqual(readControl(bad), { publish: false, bad: true }, bad);
  for (const v of [null, undefined]) assert.deepEqual(readState(v), {}, 'no key: empty');
  for (const v of ['null', '[]', '"x"', '{bad', '5', '{"pub":{"a":1}']) assert.equal(readState(v), null, `damaged: ${v}`);
});

// ---- red team 5 ----
test('red team 5: hidden marks and long headlines are held on every channel, not only as raw titles', () => {
  const D = '<p>RADNOR, Pa., Dec. 22, 2026 -- Mineralys today announced</p>';
  const strike = [...'FDA Approves Lorundrostat for Hypertension'].map(c => c + '̶').join('');
  const tagged = 'FDA Approves Lorundrostat for Hypertension\u{E0046}\u{E0041}\u{E004B}\u{E0045}';
  for (const h of [strike, tagged]) {
    assert.equal(onRow('MLYS', exhibitHeadline(`<p>${h}</p>${D}`)).ok, false, 'exhibit');
    const it = parseFeed(`<rss><item><title>${h}</title><link>https://ir.mineralys.com/a</link><pubDate>Tue, 22 Dec 2026 21:07:00 GMT</pubDate></item></rss>`)[0];
    assert.equal(it.title, '', 'feed title');
    assert.equal(pageDay(`<p>${h}</p>${D}`, 'FDA Approves Lorundrostat for Hypertension'), '', 'page');
  }
  const long = 'Mineralys Therapeutics, Inc. Announces U.S. Food and Drug Administration Approval of LORVENZA (lorundrostat) Tablets, the First and Only Oral Aldosterone Synthase Inhibitor, for the Treatment of Adults and Patients With Uncontrolled or Resistant High Blood Pressure (Hypertension) in Combination Without Diuretics; FDA Issues Complete Response Letter for the Fixed-Dose Combination';
  assert.equal(exhibitHeadline(`<p>${long}</p>${D}`), '');
  assert.equal(onRow('MLYS', long).ok, false);
});

test('red team 5: a past-tense letter or approval is an old one, and a brand is never another INN', () => {
  for (const [t, h] of [
    ['UNCY', 'Unicycive Received Complete Response Letter for Oxylanthanum Carbonate for Hyperphosphatemia'],
    ['AQST', 'Aquestive Therapeutics Announced Receipt of Complete Response Letter for Anaphylm for Anaphylaxis'],
    ['MLYS', 'FDA Issued Complete Response Letter for Lorundrostat in Hypertension'],
    ['MLYS', 'Lorundrostat Received Complete Response Letter in Hypertension'],
    ['MLYS', 'Mineralys Announced FDA Approval of Lorundrostat for Hypertension'],
    ['MLYS', 'FDA Granted Approval to Lorundrostat for Hypertension'],
    ['MLYS', 'FDA Approves Baxdrostat (lorundrostat) for Hypertension'],
    ['MLYS', 'FDA Approves Keytrudamab (lorundrostat) for Hypertension'],
  ]) assert.equal(onRow(t, h).ok, false, h);
});

test('red team 5: a confirmed post is not withdrawn by a record that only went quiet', () => {
  const src = { published_at: '2026-12-01T16:05:00-05:00' };
  const conf = { k: { id: 'k', kind: 'approval', status: 'confirmed', source: src } };
  assert.equal(reconcile(conf, { status: {} }, NOW + 9 * 86400000).k.status, 'confirmed', 'row gone');
  assert.equal(reconcile(conf, { status: { k: { st: 'Upcoming' } } }, NOW + 9 * 86400000).k.status, 'confirmed', 'under review for a build');
  const post = { a: { id: 'a', kind: 'approval', status: 'posted', source: src } };
  assert.equal(reconcile(post, { status: { a: { st: 'Decided', oc: 'Accelerated approval', dcd: '2026-12-01' } } }, NOW).a.status, 'confirmed');
  assert.equal(reconcile(post, { status: { a: { st: 'Decided', oc: 'Not approved', dcd: '2026-12-01' } } }, NOW).a.status, 'posted', 'an unclear outcome waits');
});

test('red team 5: a feed item\'s page must carry its title above a same-day dateline', () => {
  const T = 'FDA Approves Lorundrostat for Hypertension';
  const D = '<p>RADNOR, Pa., Dec. 22, 2026 -- Mineralys today announced</p>';
  assert.equal(pageDay(`<div style="display:none">menu</div><h1>${T}</h1>${D}`, T), '2026-12-22', 'hidden page furniture is fine');
  assert.equal(pageDay(`<h1>FDA Approves Lorundrostat for Hypertension in Dogs</h1>${D}`, T), '', 'the feed cut the title short');
  assert.equal(pageDay(`<h1>${T}</h1><p>Reissued 06/02/2026</p>${D}`, T), '');
});

test('recall after red team 5', () => {
  for (const [t, h, m] of [
    ['NTLA', 'Intellia Announces FDA Approval of Lonvoguran Ziclumeran to Prevent Attacks of Hereditary Angioedema'],
    ['CORT', 'Corcept Announces FDA Approval of Relacorilant for Patients With Hypertension Secondary to Hypercortisolism'],
    ['MLYS', 'FDA Approves Lorundrostat (MLS-101) for Hypertension'],
    ['AXSM', 'FDA Approves AXS-12 (reboxetine) for Cataplexy in Narcolepsy'],
    ['SVRA', 'FDA Approves MOLBREEVI Inhalation Solution for Autoimmune Pulmonary Alveolar Proteinosis'],
    ['CGEM', 'Cullinan Therapeutics and Taiho Oncology Announce FDA Approval of Zipalertinib for NSCLC With EGFR Exon 20 Insertion Mutations'],
  ]) { const c = onRow(t, h, m); assert.equal(c.ok, true, `${h}: ${c.why}`); }
  const H = 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension';
  assert.equal(exhibitDate(`<p>${H}</p><p>RADNOR, Pa., DECEMBER 22, 2026 -- x</p>`), '2026-12-22', 'a month in capitals');
  assert.equal(exhibitDate(`<p>${H}</p><p>RADNOR, Pa.,\nDec. 22,\n2026 -- x</p>`), '2026-12-22', 'a line break inside the dateline');
  assert.equal(exhibitHeadline(`<p>FDA Approves Mineralys&#146; Lorundrostat for Hypertension</p><p>RADNOR, Pa., Dec. 22, 2026 -- x</p>`), "FDA Approves Mineralys' Lorundrostat for Hypertension");
});

test('red team 6: a sponsor word or a non-drug word is never a brand', () => {
  for (const h of ['FDA Approves Placebo (lorundrostat) for Hypertension', 'FDA Approves Mineralys (lorundrostat) for Hypertension',
                   'FDA Approves Therapy (lorundrostat) for Hypertension'])
    assert.equal(onRow('MLYS', h).ok, false, h);
  assert.equal(onRow('MLYS', 'FDA Approves Lorundrostat for Hypertension').ok, true);
});

test('red team 6: text a reader sees outside the page text voids the exhibit', () => {
  const D = '<p>RADNOR, Pa., Dec. 22, 2026 -- x</p>', H = '<p>Mineralys Announces FDA Approval of Lorundrostat for Hypertension</p>';
  assert.equal(exhibitHeadline(H + D), 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension');
  for (const x of ['<!--><p>CORRECTION: WITHDRAWN</p>', '<!---><p>CORRECTION: WITHDRAWN</p>', '<!-- a --!><p>CORRECTION: WITHDRAWN</p>'])
    assert.match(exhibitHeadline(x + H + D), /^CORRECTION: WITHDRAWN /, x);        // read, so the whole fails to parse
  for (const x of ['<input value="CORRECTION:">', '<img alt="WITHDRAWN" src="a.png">', '<svg><text>Not</text></svg>', '<iframe src="x"></iframe>'])
    assert.equal(exhibitHeadline(x + H + D, ['Mineralys Therapeutics, Inc.']), '', x);
  for (const x of ['<img alt="NOT APPROVED">', '<img alt="Update: FDA letter">', '<img alt="Retracted">'])
    assert.equal(exhibitHeadline(x + H + D, ['Mineralys Therapeutics, Inc.']), '', x);
  for (const x of ['<img alt="Mineralys Therapeutics logo" src="a.png">', '<img alt="ex99-1_001.jpg" src="a.png">', '<img src="a.png">',
                   '<img alt="A blue and white logo Description automatically generated" src="a.png">', '<img alt="Company Logo">',
                   '<img alt="MLYS">', '<img alt="Text Description automatically generated with medium confidence">'])
    assert.notEqual(exhibitHeadline(x + H + D, ['Mineralys Therapeutics, Inc.']), '', x);
});

test('red team 6: a hand-edited state is damaged, not empty', () => {
  for (const v of ['{"pub":{"x":null}}', '{"pub":[]}', '{"seen":null}', '{"done":[1]}', '{"rss":"x"}'])
    assert.equal(readState(v), null, v);
  assert.deepEqual(readState('{"pub":{},"seen":{"edgar|x":null}}'), { pub: {}, seen: { 'edgar|x': null } });
});

test('red team 6: a post once made is never made again', () => {
  const it = { channel: 'edgar', cik: 1933414, title: 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension', exDay: TODAY, url: 'https://www.sec.gov/x', atMs: ago(2), key: 'edgar|1' };
  assert.equal(check(it, ARMED, {}, NOW).ok, true);
  for (const k of ['pdufa_mlys_2026-12-22', 'https://www.sec.gov/x', 'edgar|1'])
    assert.equal(check(it, { ...ARMED, done: { [k]: ago(60) } }, {}, NOW).ok, false, k);
});

test('red team 6: the record may date the decision a few days before the release, and its outcome is what it opens with', () => {
  const rec = { id: 'a', kind: 'approval', status: 'posted', source: { published_at: '2026-11-23T08:00:00-05:00' } };
  const at = h => Date.parse('2026-11-23T13:00:00Z') + h * 3600000;
  const st = (oc, dcd) => ({ ...ARMED, status: { a: { st: 'Decided', oc, dcd } } });
  assert.equal(reconcile({ a: rec }, st('Approved', '2026-11-20'), at(80)).a.status, 'confirmed', 'Friday action, Monday release');
  assert.equal(reconcile({ a: rec }, st('Approved', '2026-11-10'), at(80)).a.status, 'retracted', 'two weeks before: not this release');
  assert.equal(reconcile({ a: rec }, st('Approved', '2026-11-23'), at(1)).a.status, 'confirmed');
  assert.equal(reconcile({ a: rec }, st('CRL', '2026-11-23'), at(1)).a.status, 'retracted');
  assert.equal(reconcile({ a: rec }, st('Not approvable letter', '2026-11-23'), at(1)).a.status, 'retracted');
  // both kinds of word, or "approvable": unclear, so the post waits (red team 7)
  for (const oc of ['Approved (after CRL)', 'Approved in part; CRL for second indication', 'Approvable letter'])
    for (const kind of ['approval', 'crl'])
      assert.equal(reconcile({ a: { ...rec, kind } }, st(oc, '2026-11-23'), at(1)).a.status, 'posted', `${oc} / ${kind}`);
});

test('red team 8: more picture words and CSS generated text void the exhibit', () => {
  const D = '<p>RADNOR, Pa., Dec. 22, 2026 -- x</p>', H = '<p>Mineralys Announces FDA Approval of Lorundrostat for Hypertension</p>';
  for (const x of ['<img alt="ERRATUM">', '<img alt="OBSOLETE - REPLACED">', '<img alt="SAMPLE">', '<img alt="SPECIMEN">', '<img alt="Old version">',
                   '<img alt="MOCK-UP">', '<img alt="Illustrative example only">', '<img alt="Invalid">', '<img alt="ARCHIVED">',
                   '<style>p::before{content:"RETRACTED: "}</style>'])
    assert.equal(exhibitHeadline(x + H + D, ['Mineralys Therapeutics, Inc.']), '', x);
  assert.notEqual(exhibitHeadline('<style>.c::after{content:""}</style>' + H + D), '', 'an empty clearfix is not text');
});

test('red teams 6 to 9: a later release by the sponsor that may change a post pauses it; routine news does not', () => {
  const r = ARMED.rows[0];
  const pub = (status, kind = 'approval') => ({ [r.id]: { kind, status, source: { url: 'https://www.sec.gov/a', published_at: etIso(ago(60)) } } });
  const item = (title, o = {}) => ({ channel: 'edgar', cik: r.cik, title, atMs: ago(5), url: 'https://www.sec.gov/b', ...o });
  const W = (h, p, o) => corrections(item(h, o), ARMED, p);
  for (const h of ['Mineralys Retracts Press Release Regarding FDA Approval of Lorundrostat; No FDA Decision Has Been Received',
                   'Mineralys Issues Correction to Earlier Release Regarding FDA Decision', 'Mineralys Clarifies Status of Lorundrostat Application',
                   'Mineralys Updates Previously Issued Press Release Regarding Lorundrostat', 'Mineralys Comments on False Report of FDA Approval',
                   'Mineralys Issues Statement Regarding Inaccurate Report on Lorundrostat', 'Mineralys Amends Press Release Regarding FDA Approval',
                   'FDA Approval of Lorundrostat Has Not Occurred; Mineralys Statement', 'Mineralys Notes Misstatement in Lorundrostat Release',
                   'Mineralys Says FDA Has Not Yet Approved Lorundrostat', 'Mineralys Receives Complete Response Letter from FDA for Lorundrostat for Hypertension',
                   'CORRECTION -- Mineralys Announces Receipt of Complete Response Letter', 'Mineralys Retracts Earlier Press Release',
                   'Mineralys Issues Correction to December 1 Press Release', 'Mineralys Statement Regarding Fraudulent Press Release',
                   'Mineralys: Press Release Issued in Error', 'Mineralys Warns of Fake Press Release',
                   'Mineralys: Previous Release Regarding Lorundrostat Was Incorrect', 'Mineralys Confirms FDA Review of Lorundrostat Is Ongoing; Earlier Announcement Was Premature',
                   'Mineralys Provides Update: Lorundrostat NDA Remains Under FDA Review', 'Mineralys Did Not Issue Press Release Announcing FDA Approval of Lorundrostat',
                   'Mineralys Says Press Release Was Inadvertently Released', 'Correction: Lorundrostat Approved in Japan, Not the U.S.',
                   'Mineralys Statement: Release Is Not Authentic', 'Mineralys Warns of Fabricated Press Release']) {
    assert.deepEqual(W(h, pub('posted')), [r.id], h);
    assert.deepEqual(W(h, pub('confirmed')), [], `${h}: a confirmed post is left to the review`);
  }
  assert.deepEqual(W('FDA Approves Lorundrostat for Hypertension', pub('posted', 'crl')), [r.id], 'an approval after a letter post');
  for (const h of ['Mineralys Receives Complete Response Letter for MLS-999',
                   'Mineralys Announces Amended Term Loan Facility to Support U.S. Launch of Lorundrostat',
                   'Mineralys Updates Previously Issued 2026 Financial Guidance to Reflect Lorundrostat Launch',
                   'Mineralys Amends Previously Announced Royalty Agreement Following FDA Approval',
                   'CORRECTING and REPLACING Mineralys to Report Fourth Quarter Results; Updated Conference Call Release Time'.replace('CORRECTING and REPLACING ', ''),
                   'Mineralys Reports Third Quarter Results and Highlights FDA Approval of Lorundrostat',
                   'Mineralys Announces Launch of Lorundrostat Following FDA Approval', 'Mineralys to Present at Conference'])
    assert.deepEqual(W(h, pub('posted')), [], h);
  assert.deepEqual(W('Mineralys Retracts Press Release', pub('posted'), { atMs: ago(90) }), [], 'older than the post');
  assert.deepEqual(W('Mineralys Retracts Press Release', pub('posted'), { cik: 1088856 }), [], 'another sponsor');
  assert.deepEqual(W('Mineralys Retracts Press Release on Relacorilant', pub('posted')), [], 'names another armed drug');
  // a correction that strikes the old words through is read from its text above the dateline, struck text included
  assert.deepEqual(corrections(item('', { ctitle: correctionHeadline('<p>CORRECTION: <del>FDA Approves</del> Lorundrostat Not Yet Approved</p><p>RADNOR, Pa., Dec. 1, 2026 -- x</p>') }), ARMED, pub('posted')), [r.id]);
  // feed items: fresh, on the feed's own site (base host allowed)
  const A2 = { ...ARMED, rows: ARMED.rows.map(x => x.id === r.id ? { ...x, feeds: ['https://investor.mineralys.com/rss'] } : x) };
  const fr = { channel: 'rss', feed: 'https://investor.mineralys.com/rss', url: 'https://mineralys.com/news/2', atMs: ago(5), fresh: true, title: 'Mineralys Retracts Lorundrostat Release' };
  assert.deepEqual(corrections(fr, A2, pub('posted')), [r.id]);
  assert.deepEqual(corrections({ ...fr, fresh: false, firstMs: 0, atMs: ago(90) }, A2, pub('posted')), [], 'a baseline item dated before the post');
  assert.deepEqual(corrections({ ...fr, url: 'https://evil.example/news/2' }, A2, pub('posted')), []);
});

test('red team 9: a paused post is confirmed or withdrawn by the review, like a posted one', () => {
  const rec = { id: 'a', kind: 'approval', status: 'paused', source: { published_at: '2026-11-23T08:00:00-05:00' } };
  const at = h => Date.parse('2026-11-23T13:00:00Z') + h * 3600000;
  const st = (oc, dcd) => ({ ...ARMED, status: { a: { st: 'Decided', oc, dcd } } });
  assert.equal(reconcile({ a: rec }, st('Approved', '2026-11-23'), at(2)).a.status, 'confirmed');
  assert.equal(reconcile({ a: rec }, st('CRL', '2026-11-23'), at(2)).a.status, 'retracted');
  assert.equal(reconcile({ a: rec }, { ...ARMED, status: {} }, at(2)).a.status, 'paused');
  assert.equal(reconcile({ a: rec }, { ...ARMED, status: {} }, at(80)).a.status, 'retracted', 'not confirmed in three days');
  assert.equal(reconcile({ a: rec }, { ...ARMED, retract: { a: 'x' } }, at(2)).a.status, 'retracted');
});

test('red team 10: corrections that slipped past now pause; the clock runs from the source time; odd statuses hide', () => {
  const r = ARMED.rows[0];
  const run = ago(60);
  const pub = (o = {}) => ({ [r.id]: { kind: 'approval', status: 'posted', run_ms: run, headline: 'Mineralys Announces FDA Approval of Lorundrostat',
    source: { url: 'https://www.sec.gov/a', published_at: etIso(run) }, ...o } });
  const ed = (title, o = {}) => ({ channel: 'edgar', cik: r.cik, title, atMs: ago(5), url: 'https://www.sec.gov/b', ...o });
  // a tie with the source time (both in one read)
  assert.deepEqual(corrections(ed('Mineralys Retracts Press Release', { atMs: run }), ARMED, pub()), [r.id]);
  // no usable time, or dated before the source, but first seen after the post
  assert.deepEqual(corrections(ed('Mineralys Retracts Press Release', { atMs: NaN, firstMs: run + 60000 }), ARMED, pub()), [r.id]);
  assert.deepEqual(corrections(ed('Mineralys Retracts Press Release', { atMs: ago(600), firstMs: run }), ARMED, pub()), [r.id]);
  assert.deepEqual(corrections(ed('Mineralys Retracts Press Release', { atMs: ago(600), firstMs: run - 60000 }), ARMED, pub()), [], 'seen before the post');
  // an amended filing, with or without words
  assert.deepEqual(corrections(ed('', { form: '8-K/A' }), ARMED, pub()), [r.id]);
  // wordings
  for (const h of ['Mineralys Issues Revised Press Release', 'Mineralys Denies Report of FDA Approval', 'Mineralys Provides Regulatory Update on Lorundrostat NDA',
                   'Mineralys Receives Complete Response Letter from the FDA', 'Mineralys Addresses Misinformation', 'Mineralys Responds to Fictitious Press Release',
                   'FDA Extends Review of Lorundrostat NDA', 'Mineralys Announces PDUFA Goal Date Extension for Lorundrostat'])
    assert.deepEqual(corrections(ed(h), ARMED, pub()), [r.id], h);
  assert.deepEqual(corrections(ed('Mineralys Receives Complete Response Letter for MLS-999'), ARMED, pub()), [], 'another drug code');
  assert.deepEqual(corrections(ed('FDA Approves Lorundrostat Ahead of PDUFA Date'), ARMED, pub()), [], 'the same news again');
  // a feed retitles the post's own item
  const A2 = { ...ARMED, rows: ARMED.rows.map(x => x.id === r.id ? { ...x, feeds: ['https://investor.mineralys.com/rss'] } : x) };
  const own = { channel: 'rss', feed: 'https://investor.mineralys.com/rss', url: 'https://investor.mineralys.com/news/1', atMs: run, firstMs: run };
  const p2 = pub({ source: { url: own.url, published_at: etIso(run) } });
  assert.deepEqual(corrections({ ...own, title: 'RETRACTED: Mineralys Announces FDA Approval of Lorundrostat (issued in error)' }, A2, p2), [r.id]);
  assert.deepEqual(corrections({ ...own, title: 'Mineralys Announces FDA Approval of Lorundrostat' }, A2, p2), [], 'unchanged');
  // a filing with no press release exhibit: its Item 8.01 text
  assert.match(itemText('<p>FORM 8-K</p><p>Item 8.01 Other Events.</p><p>The Company retracts its press release of December 1.</p>'), /retracts its press release/);
  assert.equal(itemText('<p>FORM 8-K</p><p>Item 5.02 Departure of Directors</p>'), '');
  // three days from the source's own time
  const late = { a: { id: 'a', kind: 'approval', status: 'posted', source: { published_at: '2026-11-23T23:30:00-05:00' } } };
  const t0 = Date.parse('2026-11-23T23:30:00-05:00');
  assert.equal(reconcile(late, { ...ARMED, status: {} }, t0 + 60 * 3600000).a.status, 'posted');
  assert.equal(reconcile(late, { ...ARMED, status: {} }, t0 + 72 * 3600000).a.status, 'retracted');
  // a status the watch never writes is treated as paused
  assert.equal(reconcile({ a: { ...late.a, status: 'Paused' } }, { ...ARMED, status: {} }, t0 + 3600000).a.status, 'paused');
});

test('red team 11: twins of the post never pause it; baselines stay old; filing prose needs a plain retraction', () => {
  const r = ARMED.rows[0];
  const run = ago(60);
  const H = 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension';
  const pub = { [r.id]: { kind: 'approval', status: 'posted', run_ms: run, headline: H, source: { url: 'https://www.sec.gov/a', published_at: etIso(run) } } };
  const ed = (title, o = {}) => ({ channel: 'edgar', cik: r.cik, title, atMs: ago(5), firstMs: ago(5), url: 'https://www.sec.gov/b', ...o });
  // the same release furnished as an exhibit, with a subheadline that says "correct"
  assert.deepEqual(corrections(ed(H + ' Lorundrostat is the first therapy approved to correct the cause',
    { ctitle: H + ' Lorundrostat is the first therapy approved to correct the cause' }), ARMED, pub), []);
  assert.deepEqual(corrections(ed('CORRECTION -- ' + H), ARMED, pub), [r.id], 'a corrected reissue still pauses');
  assert.deepEqual(corrections(ed(H + ' Was Announced Prematurely'), ARMED, pub), [r.id]);
  // a baseline feed item that the feed re-stamps with the read time
  const A2 = { ...ARMED, rows: ARMED.rows.map(x => x.id === r.id ? { ...x, feeds: ['https://investor.mineralys.com/rss'] } : x) };
  const fi = { channel: 'rss', feed: 'https://investor.mineralys.com/rss', url: 'https://investor.mineralys.com/news/9', atMs: ago(1),
               title: 'Mineralys Responds to Misleading Short Seller Report' };
  assert.deepEqual(corrections({ ...fi, firstMs: 0 }, A2, pub), [], 'baseline');
  assert.deepEqual(corrections({ ...fi, firstMs: ago(1) }, A2, pub), [r.id], 'new after the post');
  // filing prose (no exhibit): passing words do not count; a plain retraction does
  const body = t => ed('', { ctitle: t, cbody: true });
  assert.deepEqual(corrections(body('On Dec 1 the FDA approved lorundrostat, the first therapy approved to correct aldosterone excess.'), ARMED, pub), []);
  assert.deepEqual(corrections(body('On Dec 1 the FDA approved lorundrostat after a complete response letter in 2025.'), ARMED, pub), []);
  assert.deepEqual(corrections(body('The press release furnished earlier today was issued in error. No FDA decision has been received.'), ARMED, pub), [r.id]);
  assert.deepEqual(corrections(body('The Company received a complete response letter from the FDA for lorundrostat.'), ARMED, pub), [r.id]);
  // Item text runs past a long Item 7.01 up to Item 9.01
  const long = '<p>Item 7.01 Regulation FD Disclosure.</p><p>' + 'x '.repeat(500) + '</p><p>Item 8.01 Other Events.</p><p>The release was issued in error.</p><p>Item 9.01 Exhibits</p><p>retracts</p>';
  assert.match(itemText(long), /issued in error/);
  assert.doesNotMatch(itemText(long), /retracts/);
});

test('red team 12: a release that quotes the post and calls it wrong is never a twin; a changed decision pauses', () => {
  const r = ARMED.rows[0];
  const run = ago(60);
  const H = 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension';
  const pub = { [r.id]: { kind: 'approval', status: 'posted', run_ms: run, headline: H, source: { url: 'https://www.sec.gov/a', published_at: etIso(run) } } };
  const ed = (title, o = {}) => ({ channel: 'edgar', cik: r.cik, title, atMs: ago(5), firstMs: ago(5), url: 'https://www.sec.gov/b', ...o });
  for (const h of [`Mineralys Says "${H}" Is Inaccurate`, `Mineralys Denies "${H}"`, `Unauthorized Release: ${H}`, `${H} (Superseded)`,
                   `${H} Is Untrue`, `${H} Was Misleading`, `${H} Was Issued by an Impostor`, `${H}: FDA Has Not Yet Acted`,
                   'Mineralys Wrongly Announced FDA Approval of Lorundrostat', 'Mineralys Announces FDA Accelerated Approval of Lorundrostat for Hypertension'])
    assert.deepEqual(corrections(ed(h), ARMED, pub), [r.id], h);
  // the twin with a correction only in its dateline paragraph or a subhead
  assert.deepEqual(corrections(ed(H, { ctitle: H + ' RADNOR, Pa., Dec. 1 -- This release corrects the version issued at 4:05 PM, which misstated the indication.' }), ARMED, pub), [r.id]);
  assert.deepEqual(corrections(ed(H, { ctitle: H + ' RADNOR, Pa., Dec. 1 -- Mineralys today announced that the FDA approved lorundrostat.' }), ARMED, pub), [], 'a plain twin');
  assert.deepEqual(corrections(ed('', { form: '8-K/A', title: H }), ARMED, pub), [r.id], 'an amended filing is never a twin');
  // "Wrongly Announced FDA Approval" never posts as an approval
  assert.equal(headlineKind('Mineralys Wrongly Announced FDA Approval of Lorundrostat').kind, null);
  // prose that says the release was wrong
  const body = t => ed('', { ctitle: t, cbody: true });
  for (const t of ['The press release incorrectly stated that the FDA approved lorundrostat. The Company has received a complete response letter.',
                   'The press release should not be relied upon and is hereby withdrawn.', 'The statement was inaccurate; the FDA has yet to take action.',
                   'The release was unauthorized and premature; the FDA review is ongoing.'])
    assert.deepEqual(corrections(body(t), ARMED, pub), [r.id], t);
});

test('red team 13: a headline that quotes the post with anything before it pauses; hidden-mark feed titles still count', () => {
  const r = ARMED.rows[0];
  const run = ago(60);
  const H = 'Mineralys Announces FDA Approval of Lorundrostat for Hypertension';
  const pub = { [r.id]: { kind: 'approval', status: 'posted', run_ms: run, headline: H, source: { url: 'https://www.sec.gov/a', published_at: etIso(run) } } };
  const ed = (title, o = {}) => ({ channel: 'edgar', cik: r.cik, title, atMs: ago(5), firstMs: ago(5), url: 'https://www.sec.gov/b', ...o });
  for (const h of [`Mineralys Disavows Release Titled ${H}`, `Fraud Alert: ${H}`, `Erratum: ${H}`, `Spurious Release: ${H}`,
                   `Mineralys Refutes ${H}`, `${H} Was Never Issued by the Company`, `Scam Warning Regarding ${H}`])
    assert.deepEqual(corrections(ed(h), ARMED, pub), [r.id], h);
  // the same release with "U.S." or other punctuation is still the same release
  assert.deepEqual(corrections(ed('Mineralys Announces U.S. FDA Approval of Lorundrostat for Hypertension'), ARMED, pub), []);
  // ordinary words in the twin's dateline paragraph
  assert.deepEqual(corrections(ed(H, { ctitle: H + ' RADNOR -- for patients who have not received prior treatment, after a resubmission that addressed the complete response letter.' }), ARMED, pub), []);
  // a feed title with a hidden mark never posts, but is read for corrections
  const items = parseFeed('<rss><item><title>⚠️ Mineralys Retracts Release Regarding Lorundrostat</title><link>https://investor.mineralys.com/n/3</link><pubDate>Tue, 01 Dec 2026 16:05:00 -0500</pubDate></item></rss>');
  assert.equal(items[0].title, '');
  assert.match(items[0].ctitle, /Retracts Release/);
});

test('the right-after check pulls a post only when its source changed in a way that matters (red teams 14 to 17)', () => {
  const r = ARMED.rows[0];
  const T = r.terms;
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const D = 'RADNOR, Pa., Dec. 1, 2026 (GLOBE NEWSWIRE) -- Mineralys Therapeutics today announced that ';
  const OK = D + 'the U.S. Food and Drug Administration (FDA) has approved lorundrostat 2.5 mg for adults with hypertension. The approval covers once-daily use.';
  const URL0 = 'https://ir.mineralys.com/news/1/mineralys-announces-approval';
  const body = '<p>The approval follows the resubmission after a complete response letter in 2025. Lorundrostat is not approved in Europe; 3% of patients withdrew. It corrected potassium in some patients.</p>'
    + '<p>About 1 in 3 adults has hypertension.</p><p>About Mineralys</p><p>Forward-looking statements should not be relied upon as representing our views as of any later date.</p><p>Media Contact: press office</p>';
  const side = items => `<aside><ul>${items.map(x => `<li>${x}</li>`).join('')}</ul></aside>`;
  const furniture = '<div class="share" style="display: none;"><svg></svg></div><span style="font-size:0"></span><nav-menu><a href="/">Home</a></nav-menu>';
  const base = `<nav><ul><li>News</li></ul></nav><div class="modal" style="display:none"></div><p>Updated 4:32 PM ET</p><header><h1>${H}</h1></header>${furniture}<p>${OK}</p>${body}`
    + side(['Mineralys Reports Third Quarter Results']) + '<div class="latest"><p>Latest news</p></div><footer><p>Privacy notice</p></footer>';
  const cos = [r.company];
  const src = { channel: 'rss', url: 'https://ir.mineralys.com/news/1', published_at: '2026-12-01T16:05:00-05:00' };
  const print = sourcePrint(base, 'rss', H, cos, 'approval', T, URL0);
  assert.ok(print && print.a && print.u === '/news/1/mineralys-announces-approval' && print.d === '2026-12-01', JSON.stringify(print));
  const rec = { id: r.id, kind: 'approval', headline: H, status: 'posted', source: src, source_print: print };
  const cmp = (html, url = URL0, o = {}) => compareSource(html, { ...rec, ...o }, r, cos, url);
  const same = (html, why) => assert.deepEqual(cmp(html), { ok: true }, why || html);
  const pulled = (html, re, o) => { const x = cmp(html, URL0, o); assert.equal(x.ok, false, html); assert.match(x.why, re); };

  // never pulled: the same page, whatever changes in its furniture, or in words it already held
  same(base);
  same(base.replace('Third Quarter Results', 'Correction of an earlier quarterly figure; the eyelid retraction study has not received FDA approval'), 'a new sidebar item');
  same(base.replace('Updated 4:32 PM ET', 'Updated 6:10 PM ET'), 'an update time above the headline');
  same(base.replace('<svg></svg>', '<svg style="display:none"></svg><svg hidden></svg>'), 'share bar markup');
  same(base.replace('withdrew.', 'withdrew. <span class="sr-only">opens in a new window</span><img src="x" style="display:none">'), 'inline hidden children');
  same(base.replace('<p>About Mineralys</p>', '<p>Lorundrostat is a once-daily aldosterone synthase inhibitor.</p><p>About Mineralys</p>'), 'a new neutral sentence');
  same(base.replace('for adults with hypertension. The approval', 'for adults with hypertension. Today\'s approval'), 'a fix to a sentence that does not state the outcome');
  // a page that is not a release, or a release moved to another page of the site, is a failed read
  assert.deepEqual(cmp('<html><body><h1>We will be back soon</h1></body></html>'), { unread: true, hard: true });
  assert.deepEqual(cmp(base, 'https://ir.mineralys.com/news'), { unread: true, hard: true });
  // a post with no print yet takes it now and is compared later
  const fresh = compareSource(base, { ...rec, source_print: undefined }, r, cos, URL0);
  assert.equal(fresh.ok, true); assert.deepEqual(fresh.print, print);

  // pulled: a correction notice, anywhere outside page furniture, in any common wording
  const add = (x, where = '<p>About Mineralys</p>') => base.replace(where, `<p>${x}</p>${where}`);
  for (const x of ['Correction: The FDA issued a Complete Response Letter, not an approval.', 'This press release has been removed.',
    'This press release was amended to state that the FDA action was a letter.', 'The earlier statement misstated the outcome.',
    'Please disregard the earlier release.', 'This release supersedes the one issued earlier today.', 'The approval was inaccurately described.',
    'Editor\'s note: details follow.', 'UPDATED', 'Correcting and Replacing', 'Important Notice'])
    pulled(add(x), /notice of a correction/);
  pulled(add('This release was corrected.', '<footer>'), /notice of a correction/);
  pulled(add('RETRACTED: This press release was issued in error.', '<p>Updated 4:32 PM ET</p>'), /notice of a correction/);
  pulled(base.replace(`<p>${OK}</p>`, `<h2>CORRECTION: The headline of this release was wrong.</h2><p>${OK}</p>`), /notice of a correction/);
  // pulled: a later status or the other outcome
  for (const x of ['The application remains under FDA review.', 'Lorundrostat is not yet approved.', 'The approval is a tentative approval.',
    'The FDA has extended the PDUFA goal date.', 'The FDA has not yet acted on the application.', 'UPDATE Dec. 1, 2026, 6:00 PM: the FDA action on lorundrostat was a complete response letter.'])
    pulled(add(x), /not an approval or is still pending|notice of a correction/);
  // a correction that breaks the dateline is pulled at once, not after retries
  pulled(base.replace(D, 'CORRECTION: ' + D).replace('<p>Updated 4:32 PM ET</p>', '<p>Updated Dec. 1, 2026 -- corrected</p>'), /notice of a correction/);
  // pulled: the outcome sentence changed, removed or hidden; seen text now hidden or struck through
  pulled(base.replace('has approved lorundrostat 2.5 mg', 'did not grant approval of lorundrostat 2.5 mg'), /outcome was changed|not an approval/);
  pulled(base.replace('has approved lorundrostat 2.5 mg', 'has delayed its approval decision on lorundrostat 2.5 mg'), /outcome was changed|not an approval/);
  pulled(base.replace(`<p>${OK}</p>`, `<p style="text-decoration: line-through">${OK}</p>`), /outcome was changed|hidden/);
  pulled(base.replace(`<p>${OK}</p>`, `<p><s>${OK}</s></p>`), /outcome was changed|hidden/);
  pulled(base.replace('<p>The approval follows', '<p><del>The approval follows</del> The approval follows'), /hidden or struck/);
  pulled(base.replace(`<header><h1>${H}</h1></header>${furniture}<p>${OK}</p>${body}`,
    `<div class="d-none"><header><h1>${H}</h1></header><p>${OK}</p>${body}</div><h1>${H}</h1><p>${D}the FDA issued a letter on lorundrostat.</p>`), /outcome was changed|hidden|notice|headline/);
  // pulled: the headline gone, the day moved
  pulled(base.replace(`<h1>${H}</h1>`, '<h1>Mineralys Provides Regulatory Update on Lorundrostat</h1>'), /headline/);
  pulled(base.replace('Dec. 1, 2026', 'Dec. 4, 2026'), /now dated/);

  // a letter: its own words ("did not approve", a drug approved for another use) are its news
  const C = 'Mineralys Therapeutics Receives Complete Response Letter from FDA for Lorundrostat';
  const cpage = `<h1>${C}</h1><p>${D}the FDA issued a complete response letter for lorundrostat and did not approve the New Drug Application in its present form.</p>`
    + '<p>The agency did not approve the application. Lorundrostat 10 mg, approved by the FDA in 2025 for another use, remains available; it has not been approved for hypertension.</p><p>About Mineralys</p>';
  const crec = { ...rec, kind: 'crl', headline: C, source_print: sourcePrint(cpage, 'rss', C, cos, 'crl', T, URL0) };
  assert.ok(crec.source_print.a);
  assert.deepEqual(compareSource(cpage, crec, r, cos, URL0), { ok: true });
  assert.deepEqual(compareSource(cpage.replace('<p>About', '<p>Mineralys plans to meet with the FDA about lorundrostat.</p><p>About'), crec, r, cos, URL0), { ok: true });
  const cx = compareSource(cpage.replace('<p>About', '<p>The FDA has now approved lorundrostat for hypertension.</p><p>About'), crec, r, cos, URL0);
  assert.equal(cx.ok, false); assert.match(cx.why, /states an approval/);

  // an SEC exhibit: the same file never pauses; one that reads differently does
  const ex = `<p>Exhibit 99.1</p><p>${H}</p><p>${OK}</p>${body}`;
  const erec = { ...rec, source: { ...src, channel: 'edgar', url: 'https://www.sec.gov/Archives/x/ex99.htm' }, source_print: sourcePrint(ex, 'edgar', H, cos, 'approval', T) };
  assert.deepEqual(compareSource(ex, erec, r, cos), { ok: true });
  assert.match(compareSource(ex.replace(H, 'Mineralys Announces Update'), erec, r, cos).why, /headline has changed/);
  assert.match(compareSource(ex, { ...erec, source: { ...erec.source, channel: 'wire' } }, r, cos).why, /no source/);
  assert.deepEqual(RECHECK_AT, [45000, 1800000, 10800000]);
});

test('the right-after check reads a large or malformed page quickly', () => {
  const r = ARMED.rows[0];
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const OK = 'RADNOR, Pa., Dec. 1, 2026 -- Mineralys Therapeutics today announced that the FDA has approved lorundrostat for adults with hypertension.';
  for (const junk of ['<span>'.repeat(40000) + '</div>'.repeat(40000), '<p>' + 'x<b>'.repeat(60000) + '</p>', ('<div><p>Some ordinary paragraph text here.</p></div>').repeat(20000)]) {
    const html = `<h1>${H}</h1><p>${OK}</p>${junk}`;
    const t0 = Date.now();
    const pr = sourcePrint(html, 'rss', H, [r.company], 'approval', r.terms, 'https://ir.mineralys.com/news/1');
    compareSource(html, { id: r.id, kind: 'approval', headline: H, source: { channel: 'rss', url: 'https://ir.mineralys.com/news/1', published_at: '2026-12-01T16:05:00-05:00' }, source_print: pr }, r, [r.company], 'https://ir.mineralys.com/news/1');
    assert.ok(Date.now() - t0 < 4000, `took ${Date.now() - t0} ms`);
  }
});

test('the right-after check, red team 18: page layouts that are not changes, and broad words in new text', () => {
  const r = ARMED.rows[0];
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const OK = 'RADNOR, Pa., Dec. 1, 2026 -- Mineralys Therapeutics today announced that the FDA has approved lorundrostat for adults with hypertension.';
  const URL0 = 'https://ir.mineralys.com/news/1';
  const src = { channel: 'rss', url: URL0, published_at: '2026-12-01T16:05:00-05:00' };
  const cmp = (base, now) => compareSource(now, { id: r.id, kind: 'approval', headline: H, source: src,
    source_print: sourcePrint(base, 'rss', H, [r.company], 'approval', r.terms, URL0) }, r, [r.company], URL0);
  // a headline copy hidden on phones, an unclosed screen-reader paragraph, a hidden body class: the page is printed and unchanged
  for (const page of [`<h1 class="d-none d-md-block">${H}</h1><h1 class="d-md-none">${H}</h1><p>${OK}</p>`,
    `<p class="sr-only">Skip to content<div><h1>${H}</h1><p>${OK}</p></div>`, `<h1>${H}</h1><p>${OK}</p>`]) {
    assert.ok(sourcePrint(page, 'rss', H, [r.company], 'approval', r.terms, URL0), page);
    assert.deepEqual(cmp(page, page), { ok: true }, page);
  }
  const base = `<h1>${H}</h1><p>${OK}</p><p>About Mineralys</p><div class="news"><p>Mineralys Reports Third Quarter Results</p></div>`;
  for (const x of ['We use cookies. You can withdraw your consent at any time.', 'Lorundrostat is not approved for use in children.',
    'Mineralys Announces Amended Loan Agreement', 'Lorundrostat is not approved in Europe.'])
    assert.deepEqual(cmp(base, base.replace('<p>About', `<p>${x}</p><p>About`)), { ok: true }, x);
  for (const x of ['The earlier version contained an error.', 'The headline should have read complete response letter.', 'This release was updated to reflect the FDA action.'])
    assert.equal(cmp(base, base.replace('<p>About', `<p>${x}</p><p>About`)).ok, false, x);
  // many unclosed <nav> tags never slow the run down
  const junk = `<h1>${H}</h1><p>${OK}</p>` + '<nav>'.repeat(120000);
  const t0 = Date.now(); cmp(junk, junk); assert.ok(Date.now() - t0 < 4000, `took ${Date.now() - t0} ms`);
  // a tag a browser reads ("<approves<>") hides its word, so the headline names no decision and never posts
  assert.equal(headlineKind("FDA <approves<>Apnimed's AD109 for Obstructive Sleep Apnea (OSA)").kind, null);
  assert.equal(clean('p<0.05 and <b>bold</b> a < b'), 'p 0.05 and bold a b');
});

test('the right-after check, red team 19: a nav left open, a headline only in furniture, US status, withdrawal wording', () => {
  const r = ARMED.rows[0];
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const OK = 'RADNOR, Pa., Dec. 1, 2026 -- Mineralys Therapeutics today announced that the FDA has approved lorundrostat for adults with hypertension.';
  const URL0 = 'https://ir.mineralys.com/news/1';
  const src = { channel: 'rss', url: URL0, published_at: '2026-12-01T16:05:00-05:00' };
  const cmp = (base, now) => compareSource(now, { id: r.id, kind: 'approval', headline: H, source: src,
    source_print: sourcePrint(base, 'rss', H, [r.company], 'approval', r.terms, URL0) }, r, [r.company], URL0);
  const open = `<nav><ul><li>News</li></ul><main><h1>${H}</h1><p>${OK}</p><p>About Mineralys</p></main>`;
  for (const x of ['Correction: this release was issued in error.', 'The FDA has not yet approved lorundrostat.', 'The FDA issued a complete response letter for lorundrostat.'])
    assert.equal(cmp(open, open.replace('<p>About', `<p>${x}</p><p>About`)).ok, false, x);
  assert.equal(cmp(open, open.replace(`<p>${OK}</p>`, `<p><s>${OK}</s></p>`)).ok, false);
  const base = `<nav><a>${H}</a></nav><h1>${H}</h1><p>${OK}</p><p>About Mineralys</p>`;
  assert.equal(cmp(base, base.replace(`<h1>${H}</h1>`, `<h1><del>${H}</del></h1>`)).ok, false, 'a struck headline with a copy in the breadcrumb');
  assert.equal(sourcePrint(`<nav><a>${H}</a></nav><p>${OK}</p>`, 'rss', H, [r.company], 'approval', r.terms, URL0), null, 'a headline only in furniture is no headline');
  for (const x of ['Lorundrostat has not been approved in the United States.', 'Lorundrostat is not yet approved in the U.S.', 'Mineralys withdraws the December 1 press release.'])
    assert.equal(cmp(base, base.replace('<p>About', `<p>${x}</p><p>About`)).ok, false, x);
  assert.deepEqual(cmp(base, base.replace('<p>About', '<p>Lorundrostat is not approved in Europe.</p><p>About')), { ok: true });
});

test('the right-after check, red team 20: screen-reader labels, responsive copies, layout tricks', () => {
  const r = ARMED.rows[0];
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const OK = 'RADNOR, Pa., Dec. 1, 2026 -- Mineralys Therapeutics today announced that the FDA has approved lorundrostat for adults with hypertension.';
  const URL0 = 'https://ir.mineralys.com/news/1';
  const src = { channel: 'rss', url: URL0, published_at: '2026-12-01T16:05:00-05:00' };
  const pr = page => sourcePrint(page, 'rss', H, [r.company], 'approval', r.terms, URL0);
  const cmp = (base, now) => compareSource(now, { id: r.id, kind: 'approval', headline: H, source: src, source_print: pr(base) }, r, [r.company], URL0);
  const base = `<h1>${H}</h1><p>${OK}</p><p>About Mineralys</p>`;
  for (const alert of ['<span class="sr-only">Notice:</span> This press release was issued in error.', '<span class="visually-hidden">Alert</span> Editor\'s note: the FDA has not acted.'])
    assert.equal(cmp(base, base.replace(`<h1>`, `<div class="alert">${alert}</div><h1>`)).ok, false, alert);
  for (const page of [`<h1 class="hidden md:block">${H}</h1><h1 class="block md:hidden">${H}</h1><p>${OK}</p>`,
    `<div style="font-size:0"><h1 style="font-size:32px">${H}</h1></div><p>${OK}</p>`, `<body class="invisible"><h1>${H}</h1><p>${OK}</p></body>`,
    `<h1 class="hidden-xs visible-md">${H}</h1><p>${OK}</p>`]) {
    assert.ok(pr(page), page); assert.deepEqual(cmp(page, page), { ok: true }, page);
  }
  for (const x of ['Mineralys filed an amended registration statement.', 'Apnimed Files Amended Proxy Statement', 'Mineralys removed its paywall from the news release archive.',
    'Lorundrostat has not been approved in any jurisdiction for other uses.', 'It is not approved in children.'])
    assert.deepEqual(cmp(base, base.replace('<p>About', `<p>${x}</p><p>About`)), { ok: true }, x);
});

test('an SEC filing may carry a release from just before a weekend (David, Dec 4: "Add it"; red team 21)', () => {
  // Dec 2026: Thu 10, Fri 11, Sat 12, Sun 13, Mon 14, Tue 15.
  for (const x of ['2026-12-11', '2026-12-12']) assert.equal(newsDay('2026-12-14', x, 'edgar'), 'weekend', x);
  for (const x of ['2026-12-13', '2026-12-14', '2026-12-15']) assert.equal(newsDay('2026-12-14', x, 'edgar'), 'same', x);
  for (const x of ['2026-12-10', '2026-12-09', '2026-12-16', '2025-12-11', '', 'x', '2026-12-11T00:00', '2026-12-32'])
    assert.equal(sameNewsDay('2026-12-14', x, 'edgar'), false, x);
  // a holiday Monday (Fri release, Tue filing), a Sunday filing day, midweek two days apart, an impossible date
  assert.equal(sameNewsDay('2026-12-15', '2026-12-11', 'edgar'), false);
  assert.equal(sameNewsDay('2026-12-13', '2026-12-11', 'edgar'), false);
  assert.equal(sameNewsDay('2026-12-10', '2026-12-08', 'edgar'), false);
  assert.equal(sameNewsDay('2026-03-02', '2026-02-27', 'edgar'), true);
  assert.equal(sameNewsDay('2026-03-02', '2026-02-30', 'edgar'), false, 'Feb 30 does not roll over to Mar 2');
  // a sponsor feed item: one day apart only, never across the weekend
  for (const x of ['2026-12-11', '2026-12-12']) assert.equal(sameNewsDay('2026-12-14', x, 'rss'), false, x);
  assert.equal(newsDay('2026-12-14', '2026-12-13', 'rss'), 'same');
  // DST: Fri Oct 30 to Mon Nov 2, 2026
  assert.equal(newsDay('2026-11-02', '2026-10-30', 'edgar'), 'weekend');
  assert.equal(etDayStart('2026-12-11'), Date.parse('2026-12-11T05:00:00Z'));

  // Vanda's real row, the BYSANTI pattern: release Fri Dec 11, 8-K Mon Dec 14 7:00 AM ET with one release in it.
  const r = REAL.rows.find(x => x.t === 'VNDA');
  const title = 'Vanda Pharmaceuticals Announces FDA Approval of Quimilza (imsidolimab) for Generalized Pustular Psoriasis';
  const mon = Date.parse('2026-12-14T12:00:00Z');
  const A = { ...REAL, status: {}, retract: {} };
  const it = (o, a = A) => check({ channel: 'edgar', form: '8-K', nex: 1, cik: r.cik, title, exDay: '2026-12-11', atMs: mon,
                                   url: 'https://www.sec.gov/vnda', ...o }, a, {}, mon + 2 * 60000);
  assert.deepEqual([it().ok, it().why, it().weekend], [true, '', true]);
  assert.equal(it({ exDay: '2026-12-14' }).weekend, false);
  assert.match(it({ exDay: '2026-12-10' }).why, /not the day it was published/);
  assert.match(it({ form: '8-K/A' }).why, /amended filing/);
  assert.match(it({ nex: 2 }).why, /more than one release/);
  assert.match(it({ nex: undefined }).why, /more than one release/, 'a filing read before this rule is not taken');
  // posting stopped Saturday and resumed: a person releases it; stopped the week before: it goes
  assert.match(it({}, { ...A, stopAt: Date.parse('2026-12-12T15:00:00Z') }).why, /stopped after the release/);
  assert.equal(it({}, { ...A, stopAt: Date.parse('2026-12-10T15:00:00Z') }).ok, true);
  assert.match(it({}, { ...A, stopAt: Date.parse('2026-12-11T05:30:00Z') }).why, /stopped after the release/, 'stopped 12:30 AM ET Friday');
  // the reviewed record already shows the decision: held
  assert.match(it({}, { ...A, status: { [r.id]: { st: 'Decided' } } }).why, /already shows/);
  // a feed item re-stamped Monday is held for its date
  assert.match(check({ channel: 'rss', feed: 'https://ir.mineralys.com/rss', title: 'FDA Approves Lorundrostat for Hypertension',
    atMs: Date.parse('2026-11-30T15:00:00Z'), url: 'https://ir.mineralys.com/b', fresh: true, exDay: '2026-11-27' }, ARMED, {},
    Date.parse('2026-11-30T15:05:00Z')).why, /not the day it was published/);

  // A correction the sponsor filed Friday night holds the Monday filing when looked for from the release's own day
  // (as news-watch does for a weekend post), though not from one day back.
  const fri9 = Date.parse('2026-12-12T02:00:00Z');
  const corr = { channel: 'edgar', form: '8-K', cik: r.cik, title: 'Vanda Pharmaceuticals Corrects Earlier Press Release Regarding Quimilza',
    ctitle: 'Vanda Pharmaceuticals Corrects Earlier Press Release Regarding Quimilza', exDay: '2026-12-11', url: 'https://www.sec.gov/corr',
    atMs: fri9, key: 'edgar|corr', firstMs: fri9 + 60000, cbody: false };
  const rec = { id: r.id, kind: 'approval', headline: title, status: 'posted',
    source: { channel: 'edgar', url: 'https://www.sec.gov/vnda', published_at: etIso(mon) } };
  assert.deepEqual(corrections(corr, A, { [r.id]: { ...rec, run_ms: Math.min(mon - 86400000, etDayStart('2026-12-11')) } }), [r.id]);
  assert.deepEqual(corrections(corr, A, { [r.id]: { ...rec, run_ms: mon - 86400000 } }), [], 'one day back misses it');

  // the re-read of a weekend filing: the Friday dateline stands, a move does not; a feed page never
  const m = ARMED.rows[0];
  const H = 'Mineralys Therapeutics Announces FDA Approval of Lorundrostat for Hypertension';
  const ex = d => `<p>${H}</p><p>RADNOR, Pa., ${d}, 2026 (GLOBE NEWSWIRE) -- Mineralys Therapeutics today announced that the U.S. Food and Drug Administration (FDA) has approved lorundrostat for adults with hypertension.</p><p>About Mineralys</p>`;
  const cos = [m.company];
  const mrec = { id: m.id, kind: 'approval', headline: H, status: 'posted',
    source: { channel: 'edgar', url: 'https://www.sec.gov/m', published_at: '2026-11-30T07:00:00-05:00' } };
  const first = compareSource(ex('Nov. 27'), mrec, m, cos);
  assert.equal(first.ok, true, JSON.stringify(first));
  const mrec2 = { ...mrec, source_print: first.print };
  assert.deepEqual(compareSource(ex('Nov. 27'), mrec2, m, cos), { ok: true });
  assert.equal(compareSource(ex('Nov. 26'), mrec2, m, cos).why, 'the source is now dated 2026-11-26');
  assert.equal(compareSource(ex('Nov. 26'), mrec, m, cos).why, 'the source is now dated 2026-11-26');
  assert.equal(compareSource(ex('Nov. 27'), { ...mrec, source: { ...mrec.source, channel: 'rss' } }, m, cos).why, 'the source is now dated 2026-11-27');
});

test('one closing tagline after an approval posts only when the release opens by stating it (Vanda, Dec 12 2026)', () => {
  // David 2026-12-04: Vanda's decision must post as soon as it is out. Vanda wrote its last two approvals with a
  // tagline: "... Schizophrenia - A New Chemical Entity ..." (Feb 20, 2026) and "... Motion: A Historic Scientific
  // Milestone ..." (Dec 30, 2025). The head must parse whole; the tagline is praise only; the opening states it.
  const FEED = 'https://vandapharmaceuticalsinc.gcs-web.com/rss/news-releases.xml';
  const U = 'https://vandapharmaceuticalsinc.gcs-web.com/news-releases/news-release-details/x';
  const real = REAL.rows.find(r => r.t === 'VNDA' && (r.terms || []).includes('imsidolimab'));
  assert.ok(real, 'Vanda imsidolimab is armed');
  assert.deepEqual(real.feeds, [FEED], 'Vanda\'s own news feed is armed, so a Friday release posts before the Monday 8-K');
  const v = { ...real, feeds: [FEED] };
  const armed = { ...ARMED, rows: [...ARMED.rows, v], status: {}, stopped: {}, stopAt: 0, done: {} };
  const now = Date.parse('2026-12-11T23:05:00Z');          // Fri Dec 11, 6:05 PM ET
  const H = 'Vanda Pharmaceuticals Announces FDA Approval of QUIMILZA&trade; (imsidolimab) for the Treatment of Generalized Pustular Psoriasis';
  const OPEN = 'WASHINGTON, Dec. 11, 2026 /PRNewswire/ -- Vanda Pharmaceuticals Inc. (Nasdaq: VNDA) today announced that the U.S. Food and Drug Administration (FDA) has approved QUIMILZA&trade; (imsidolimab) for the treatment of generalized pustular psoriasis (GPP) in adults.';
  const run = (title, open = OPEN, channel = 'rss') => {
    const html = channel === 'rss' ? `<nav><a href="/">Home</a></nav><h1>${title}</h1><p>${open}</p><p>About Vanda</p>`
      : `<p>Exhibit 99.1</p><p><b>${title}</b></p><p>${open}</p><p>About Vanda</p>`;   // an 8-K exhibit has no site menu
    const kind = decisionKind(title);
    const print = kind ? sourcePrint(html, channel, channel === 'edgar' ? exhibitHeadline(html, [v.company]) : title, [v.company], kind, v.terms, U, [v]) : null;
    const it = channel === 'rss'
      ? { channel, feed: FEED, url: U, title, atMs: now - 60000, fresh: true, exDay: pageDay(html, title), key: 'rss|' + U, print }
      : { channel, form: '8-K', cik: v.cik, title: exhibitHeadline(html, [v.company]), exDay: exhibitDate(html), url: 'https://www.sec.gov/v', atMs: Date.parse('2026-12-14T13:30:00Z'), key: 'edgar|v', nex: 1, print };
    return check(it, armed, {}, channel === 'rss' ? now : Date.parse('2026-12-14T13:32:00Z'));
  };
  for (const tag of [' - A Milestone for People Living with GPP', ': A Historic First for Patients', ' - A New Chemical Entity Opening New Horizons in Dermatology', ''])
    assert.equal(run(H + tag).ok, true, tag + ': ' + run(H + tag).why);
  { const e = run(H + ' - A Milestone for People Living with GPP', OPEN, 'edgar'); assert.equal(e.ok, true, 'the Monday 8-K of the Friday release: ' + e.why); }
  // red team: a tagline that denies, delays, retracts, narrows, dates or moves it, or names another decision
  for (const tag of [' - Report Is False', ': Decision Expected Monday', ' - Not Yet', ' - Correction', ' - Retracted', ' - First Since 2019',
    ' - Europe Next', ' - Approved in Dogs', ': FDA Says Otherwise', ' - Complete Response Letter to Follow', ' - Under Review',
    ' - A Milestone: Not Really', ' - Prevention Only', ' - Press Release Withdrawn', ' - Pending Label', ' - Fake', ' - Satire',
    ' - Later This Year', ' - 47 Years', ' -- Milestone', ' - Statement From the Company', ' - Says Analyst', ' - If Approved'])
    assert.equal(run(H + tag).ok, false, tag);
  // the opening must state the approval plainly, or a tagline never posts
  for (const o of [OPEN.replace('has approved', 'has issued a complete response letter for'), OPEN.replace('has approved', 'may approve'),
    OPEN.replace('has approved', 'has not approved'), OPEN.replace('has approved', 'is expected to approve'),
    OPEN.replace('today announced that the U.S. Food and Drug Administration (FDA) has approved QUIMILZA&trade; (imsidolimab)', 'today announced news')])
    assert.equal(run(H + ' - A Milestone for GPP', o).ok, false, o.slice(60, 160));
  // a head that does not parse whole never gets a tagline's pass
  assert.equal(run('Vanda Announces FDA Approval of QUIMILZA (imsidolimab) in Dogs - A Milestone').ok, false);
  assert.equal(run('FDA Approval of QUIMILZA (imsidolimab) Is Untrue - A Milestone for GPP').ok, false);
  // a letter never takes a tagline
  assert.equal(decisionKind('Vanda Pharmaceuticals Receives Complete Response Letter for Imsidolimab for Generalized Pustular Psoriasis - Plans to Meet FDA'), null);
  assert.equal(taglineSplit('Short - x'), null, 'a head under 20 characters is not a head');
  assert.equal(taglineWhy('A Milestone for GPP', v, armed.rows), '');
  assert.match(taglineWhy('Also Lorundrostat', v, armed.rows), /another armed application|says/);
  // red team, Dec 4 (round 1): a tagline is a short list of plain words, never a list of bad ones
  for (const tag of [' - Scrapped', ' - Vetoed', ': Bid Fails', ' - Embargoed Copy', ' - A Work of Fiction', ' - Reportedly',
    ' - Response Letter Issued', ' - In Dogs and Cats', ' - Vanda Disputes', ' - Under Appeal', ' - Fa&shy;ke', ' - Fa<b></b>ke',
    ' - Fa&lrm;ke', ' - Ret&ZeroWidthSpace;racted', ' - A Decade On', ' - Scotland', ' - Provisional', ' - With Spesolimab'])
    for (const ch of ['rss', 'edgar']) assert.equal(run(H + tag, OPEN, ch).ok, false, ch + tag);
  // the opening is one plain shape, naming this drug, with nothing in its paragraph that undoes, delays or doubts it
  const P = 'WASHINGTON, Dec. 11, 2026 /PRNewswire/ -- Vanda Pharmaceuticals Inc. (Nasdaq: VNDA) ';
  for (const o of ['today announced that the FDA has declined to grant approval of QUIMILZA (imsidolimab) for GPP.',
    'today announced that the FDA has refused approval of QUIMILZA (imsidolimab) for GPP.',
    'today announced that the FDA postponed its approval decision on QUIMILZA (imsidolimab) for GPP.',
    'today announced that the FDA approved the Investigational New Drug application for imsidolimab.',
    'today announced that the FDA approved QUIMILZA (imsidolimab) for GPP in December 2025.',
    'today announced that the FDA has approved QUIMILZA (imsidolimab) for GPP. The approval was later revoked.',
    'today announced that the FDA has n<i></i>ot approved QUIMILZA (imsidolimab) for GPP.',
    'today announced that the FDA has n&shy;ot approved QUIMILZA (imsidolimab) for GPP.',
    'today disputed claims that the FDA approved QUIMILZA (imsidolimab) for GPP.',
    'today announced that the FDA has approved QUIMILZA (imsidolimab) for GPP in Japan.',
    'today announced that the FDA has approved QUIMILZA (imsidolimab) for GPP, subject to a pre-approval inspection.'])
    for (const ch of ['rss', 'edgar']) assert.equal(run(H + ' - A Milestone for GPP', P + o, ch).ok, false, ch + ' ' + o);
  for (const o of [OPEN.replace('in adults.', 'in adults. QUIMILZA is the first IL-36 receptor antibody for GPP.'),
    OPEN.replace('(GPP) in adults', '(GPP) flares in adults and pediatric patients 12 years of age and older weighing at least 40 kg')])
    for (const ch of ['rss', 'edgar']) assert.equal(run(H + ' - A Milestone for People Living with GPP', o, ch).ok, true, ch + ' ' + o);
  // one sponsor's opening never vouches for its other drug (Praxis has two armed rows)
  const px = REAL.rows.filter(x => Number(x.cik) === 1689548);
  if (px.length > 1) {
    const pt = 'Praxis Precision Medicines Announces FDA Approval of Ulixacaltamide for the Treatment of Essential Tremor - A Milestone for Patients';
    const ph = `<p>Exhibit 99.1</p><p><b>${pt}</b></p><p>BOSTON, Dec. 21, 2026 /PRNewswire/ -- Praxis Precision Medicines, Inc. (Nasdaq: PRAX) today announced that the U.S. FDA has approved relutrigine for the treatment of developmental and epileptic encephalopathy, and that ulixacaltamide for essential tremor remains on track for its goal date.</p><p>About Praxis</p>`;
    const pcos = px.map(x => x.company), phd = exhibitHeadline(ph, pcos);
    const ppr = sourcePrint(ph, 'edgar', phd, pcos, decisionKind(phd), px.flatMap(x => x.terms), '', px);
    const at = Date.parse('2026-12-21T13:30:00Z');
    const RA = { ...REAL, status: {}, stopped: {}, stopAt: 0, done: {} };
    assert.equal(check({ channel: 'edgar', form: '8-K', cik: 1689548, title: phd, exDay: exhibitDate(ph), url: 'https://www.sec.gov/p', atMs: at, key: 'edgar|p', nex: 1, print: ppr }, RA, {}, at + 120000).ok, false);
  }
  // a later headline that is the posted one with a tagline that is not plain praise pauses the post
  const PH = 'Vanda Pharmaceuticals Announces FDA Approval of QUIMILZA (imsidolimab) for the Treatment of Generalized Pustular Psoriasis';
  const src = '2026-12-11T23:04:00Z';
  const vpub = { [v.id]: { status: 'posted', kind: 'approval', headline: PH, source: { url: U, published_at: src }, run_ms: Date.parse(src) + 60000 } };
  const later = t => ({ channel: 'edgar', cik: v.cik, form: '8-K', title: t, ctitle: t + ' ' + OPEN, url: 'https://www.sec.gov/z', atMs: Date.parse('2026-12-14T13:30:00Z'), firstMs: Date.parse('2026-12-14T13:31:00Z') });
  for (const tg of [' - Scrapped', ' - Embargoed Copy', ': Bid Fails', ' - A Work of Fiction']) assert.deepEqual(corrections(later(PH + tg), armed, vpub), [v.id], tg);
  assert.deepEqual(corrections(later(PH + ' - A Milestone for GPP'), armed, vpub), [], 'its own 8-K with a plain tagline is the same release');
  // red team, Dec 4 (round 2): the dateline paragraph itself decides, read whole and seen whole
  const D = 'Vanda Pharmaceuticals Inc. (Nasdaq: VNDA) today announced that the U.S. Food and Drug Administration (FDA) has approved QUIMILZA&trade; (imsidolimab) for the treatment of generalized pustular psoriasis (GPP) in adults.';
  for (const o of [P + 'Vanda issued the release below in error. It should be disregarded.</p><p>' + D,
    P + 'Vanda Pharmaceuticals Inc. (Nasdaq: VNDA) today announced that the FDA has <del>approved</del> not approved QUIMILZA (imsidolimab) for GPP.</p><p>' + D,
    P + D + ' The approval was subsequently annulled.', P + D + ' This release was issued prematurely; please disregard it.',
    'THIS IS A DRILL. ' + P + D, 'DRAFT FOR USE UPON APPROVAL: ' + P + D,
    P + 'SPOOF today announced that the FDA has approved QUIMILZA (imsidolimab) for GPP.',
    P + 'Acme Corp. (Nasdaq: ACME) today announced that the FDA has approved QUIMILZA (imsidolimab) for GPP.',
    P + 'Vanda Pharmaceuticals Inc. (Nasdaq: VNDA) today announced that the FDA has <img src=x.png alt="NOT"> approved QUIMILZA (imsidolimab) for GPP.'])
    for (const ch of ['rss', 'edgar']) assert.equal(run(H + ' - A Milestone for GPP', o, ch).ok, false, ch + ' ' + o.slice(0, 120));
  for (const tg of [' Revoked', ' Vacated', ' (Scrapped)', ' | Revoked', ', Then Revoked', ' Is Vacated by Court', ' Suspended', ' Overturned'])
    assert.deepEqual(corrections(later(PH + tg), armed, vpub), [v.id], tg);
  const upub = { [v.id]: { ...vpub[v.id], headline: PH.replace('FDA', 'U.S. FDA') } };
  assert.deepEqual(corrections(later(PH + ' - Scrapped'), armed, upub), [v.id], 'a posted headline that reads the same in other letters');
});

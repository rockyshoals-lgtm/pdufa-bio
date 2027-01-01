// _missing.mjs -- where an address that nothing serves should go. Pure functions, no I/O (api/missing.mjs does that).
//
// resolveMissing(pathname, routes) -> { to, permanent } or null.
//   * `to` is always a page in `routes` (api/_routes.json, every indexable page of the build) or one of FILES below,
//     so a redirect can never land on another missing page or off this site.
//   * It answers only when exactly one page fits. Two candidates, or a company or drug we have no page for, is null,
//     and the caller answers a real 404. A wrong page is worse than none.
// Measured from the site's own request log, 2026-12-25 to 12-31. Guard: tests/test_missing_addresses.py.

const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october',
  'november', 'december'];
const DEVICE_CSV = '/devices/decisions/data/device-decisions.csv';
// Files and function routes that are not pages, offered only for the exact guesses listed in EXACT.
export const FILES = ['/llms.txt', '/sitemap.xml', '/feed/decisions.xml', DEVICE_CSV];

const EXACT = {
  '/rss': '/feed', '/rss.xml': '/feed/decisions.xml', '/atom.xml': '/feed/decisions.xml', '/feed.xml': '/feed/decisions.xml',
  '/ai.txt': '/llms.txt', '/sitemap.txt': '/sitemap.xml', '/sitemaps.xml': '/sitemap.xml', '/wp-sitemap.xml': '/sitemap.xml',
  '/sitemap/index.xml': '/sitemap.xml', '/sitemap-index.xml': '/sitemap.xml',
  '/api/docs': '/developers', '/api/v1': '/developers', '/docs': '/developers', '/api-access': '/developers',
  '/patents': '/patent-cliff', '/contact': '/about', '/contact-us': '/about', '/about-us': '/about',
  '/run-up': '/runup-by-year', '/research/pdufa-run-up': '/runup-by-year', '/research/pdufa-run-up-by-year': '/runup-by-year',
  '/research/pdufa-stock-run-up-by-year': '/runup-by-year', '/research/readout-reactions': '/research/readout-reaction',
  '/crl-facts': '/crl/facts', '/dataset-changes': '/changes', '/data/changes': '/changes',
  '/calendar/date-changes': '/pdufa-date-changes', '/decisions/pdufa-date-changes': '/pdufa-date-changes',
};

// A dated or topical guess is read only when EVERY word in it is one of these, a year, a month or a month number.
const TOPIC = {
  readout: 'readouts', readouts: 'readouts', trial: 'readouts', trials: 'readouts',
  device: 'devices', devices: 'devices',
  adcom: 'adcomm', adcoms: 'adcomm', adcomm: 'adcomm', adcomms: 'adcomm', advisory: 'adcomm',
  crl: 'crl', crls: 'crl',
  approval: 'approvals', approvals: 'approvals',
  timing: 'timing',
  decision: 'decisions', decisions: 'decisions',
  conference: 'conferences', conferences: 'conferences',
  study: 'research', studies: 'research',
  calendar: 'calendar', pdufa: 'calendar', catalyst: 'calendar', catalysts: 'calendar',
};
const ORDER = ['readouts', 'devices', 'adcomm', 'crl', 'approvals', 'timing', 'decisions', 'conferences', 'research', 'calendar'];
const FILLER = new Set(['fda', 'date', 'dates', 'the', 'this', 'upcoming', 'drug', 'clinical', 'committee', 'committees',
  'database', 'letters', 'library', 'tracker', 'html', 'php']);

const monthOf = (w) => MONTHS.findIndex((m) => m === w || (w.length === 3 && m.startsWith(w)) || (w === 'sept' && m === 'september'));

/** Words of a guess: { topics:Set, year, month, today, week } or null when any word is not in the vocabulary. */
function readGuess(path) {
  const words = path.split(/[/\-_.]+/).filter(Boolean);
  if (!words.length) return null;
  const g = { topics: new Set(), year: null, month: null, today: false, week: false };
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    if (/^20\d\d$/.test(w)) { if (g.year) return null; g.year = w; continue; }
    const m = monthOf(w);
    if (m >= 0) { if (g.month !== null) return null; g.month = m; continue; }
    if (/^\d{1,2}$/.test(w)) {
      const n = Number(w);
      if (!g.year) return null;
      if (g.month === null && n >= 1 && n <= 12 && /^20\d\d$/.test(words[i - 1])) { g.month = n - 1; continue; }
      if (g.month !== null && n >= 1 && n <= 31) continue;          // a day we have no page for: its month
      return null;
    }
    if (w === 'today') { g.today = true; continue; }
    if (w === 'week') { g.week = true; continue; }
    if (/^q[1-4]$/.test(w) && g.year) continue;                      // /readouts/2027/q1: no quarter pages, the year's
    if (TOPIC[w]) { g.topics.add(TOPIC[w]); continue; }
    if (!FILLER.has(w)) return null;
  }
  if (!g.topics.size && !g.year && !g.today && !g.week) return null;
  return g;
}

function guessTarget(path, has, routes) {
  const g = readGuess(path);
  if (!g) return null;
  const topic = ORDER.find((t) => g.topics.has(t)) || 'calendar';
  const first = (...c) => c.find((p) => p && has(p)) || null;
  const ym = g.year && g.month !== null ? `/${g.year}/${MONTHS[g.month]}` : '';
  const y = g.year ? `/${g.year}` : '';
  if (topic === 'readouts') return first(ym && `/readouts${ym}`, '/readouts');
  if (topic === 'devices') return first(y && `/devices/decisions${y}`, '/devices/decisions');
  if (topic === 'adcomm') return first('/adcomm');
  if (topic === 'crl') return first(ym && `/crl${ym}`, y && `/crl${y}`, '/crl');
  if (topic === 'timing') return first('/research/fda-decision-timing');
  if (topic === 'conferences') return first('/conferences');
  if (topic === 'research') return first('/research');
  if (g.today) return first('/fda-decisions-today');
  if (g.week) return first('/fda-approval-decisions-this-week');
  if (topic === 'approvals') return first(ym && `/fda-approvals${ym}`, y && `/fda-approvals${y}`, '/fda-approvals');
  const years = routes.map((p) => /^\/decisions\/(20\d\d)$/.exec(p)).filter(Boolean).map((m) => m[1]).sort();
  const ahead = g.year && years.length && g.year > years[years.length - 1];
  if (topic === 'decisions' && !ahead) return first(y && `/decisions${y}`, '/decisions');
  // calendar: the month, then the year, then that year's decided list, then the live calendar (a year still ahead) or
  // the full archive (a year before the archive's own year pages).
  const past = g.year && years.length && g.year < years[0];
  return first(ym && `/calendar${ym}`, y && `/calendar${y}`, y && `/decisions${y}`, past ? '/decisions' : '/calendar');
}

const NOTE_WORDS = new Set(['phase', 'stage', 'study', 'trial', 'results', 'topline', 'readout', 'pdufa', 'date', 'fda',
  'approval', 'approved', 'decision', 'crl']);
// Red team 2027-01-01: a bare number is dropped only after "phase" or "stage" (/drug/x-phase-3). Alone it can be part of
// a name: /drug/neffy-1, /drug/azure-1, /drug/ars-2 are pages of their own, and /drug/opus-2 is not /drug/opus.
const notePop = (parts) => {
  const n = parts.length;
  if (n > 2 && /^[1-3]$/.test(parts[n - 1]) && (parts[n - 2] === 'phase' || parts[n - 2] === 'stage')) return 2;
  return n > 1 && NOTE_WORDS.has(parts[n - 1]) ? 1 : 0;
};
// Red team 2027-01-01: tickers that are also everyday words. A bare /help or /edit is not a guess at a company's page,
// so it gets the 404 page's list; /stocks/help and /ticker/help still reach it.
const WORD_TICKERS = new Set(['help', 'edit', 'glue', 'guts', 'iron', 'rare', 'beam', 'bolt', 'halo', 'howl', 'jazz',
  'mane', 'maze', 'mist', 'icu', 'calc', 'dare', 'aura', 'care', 'life', 'well', 'gold', 'open', 'play', 'live']);

export function resolveMissing(pathname, routes) {
  let p = String(pathname || '');
  try { p = decodeURIComponent(p); } catch { return null; }
  if (p.length > 300 || !p.startsWith('/')) return null;
  // Text glued to a link when it was copied out of a sentence, a table or a code span: /calendar`  /calendar)  /x,ALDX
  p = p.split(/[\s`"'<>()[\]{}|\\,;*]/)[0].replace(/[.:!?]+$/, '');
  p = p.replace(/\/{2,}/g, '/').replace(/\/index\.html?$/i, '').replace(/\/+$/, '') || '/';
  if (p === '/' && pathname !== '/') return { to: '/', permanent: false };
  const low = p.toLowerCase();
  const byLower = new Map(routes.map((r) => [r.toLowerCase(), r]));
  const has = (x) => byLower.has(x.toLowerCase());
  const hit = (x) => byLower.get(x.toLowerCase());

  if (has(low)) return { to: hit(low), permanent: true };                         // same address, other case or glued text
  if (/\.html?$/.test(low) && has(low.replace(/\.html?$/, ''))) return { to: hit(low.replace(/\.html?$/, '')), permanent: true };
  if (EXACT[low] && (FILES.includes(EXACT[low]) || has(EXACT[low]))) return { to: EXACT[low], permanent: false };
  if (/^\/device[^?]*\.csv$/.test(low)) return { to: DEVICE_CSV, permanent: false };
  if (/\.[a-z0-9]{2,5}$/.test(low) || low.startsWith('/api/') || low.startsWith('/.')) return null;   // files, API, probes

  if (/^\/[a-z0-9-]+$/.test(low) && has(`/learn${low}`)) return { to: hit(`/learn${low}`), permanent: false };   // old guide address

  const guess = guessTarget(low, has, routes);
  if (guess) return { to: guess, permanent: false };

  let m;
  // A company address in another site's shape: /stocks/SVRA, /company/lly, /earnings/LRV, /aldx-pdufa, /aqst
  if ((m = /^\/(?:stocks?|company|companies|earnings|tickers?|quote)\/([a-z0-9.-]{1,10})$/.exec(low))
      || (m = /^\/([a-z]{1,5})-pdufa$/.exec(low)) || ((m = /^\/([a-z]{2,5})$/.exec(low)) && !WORD_TICKERS.has(m[1]))) {
    return has(`/ticker/${m[1]}`) ? { to: hit(`/ticker/${m[1]}`), permanent: false } : null;
  }
  // /pdufa/CAMRF-cam2029 -> the one page whose address continues it; /pdufa/DYN-z-rostudirsen-dmd -> the one page it
  // continues, when no second page shares that start. Otherwise the company's own page, which lists all its dates.
  if ((m = /^\/pdufa\/([a-z0-9.]{1,6})(-[a-z0-9.-]+)?$/.exec(low))) {
    const lows = [...byLower.keys()].filter((r) => r.startsWith(`/pdufa/${m[1]}-`));
    if (m[2]) {
      const longer = lows.filter((r) => r.startsWith(`${low}-`));
      if (longer.length === 1) return { to: byLower.get(longer[0]), permanent: false };
      // Red team 2027-01-01: a longer guess goes to the shorter page only when what it adds are words like "pdufa" or
      // "date". /pdufa/AZN-enhertu-her2-low may be another Enhertu decision, so it gets the company's page instead.
      const shorter = lows.filter((r) => low.startsWith(`${r}-`));
      const tail = shorter.length === 1 ? low.slice(shorter[0].length + 1).split('-') : [];
      if (!longer.length && shorter.length === 1 && lows.filter((r) => r.startsWith(shorter[0])).length === 1
          && tail.length && tail.every((w) => NOTE_WORDS.has(w))) {
        return { to: byLower.get(shorter[0]), permanent: false };
      }
    }
    return has(`/ticker/${m[1]}`) ? { to: hit(`/ticker/${m[1]}`), permanent: false } : null;
  }
  // A decision we keep no page for: the company's page lists the ones we have.
  if ((m = /^\/fda-decision\/([a-z0-9.]{1,6})-\d{4}-\d\d-\d\d$/.exec(low))) {
    return has(`/ticker/${m[1]}`) ? { to: hit(`/ticker/${m[1]}`), permanent: false } : null;
  }
  // /drug/anktiva-fda-approval, /drug/accg-2671-phase: only words that are never part of a drug's name are dropped.
  if (low.startsWith('/drug/')) {
    const parts = low.slice(6).split('-');
    for (let k = notePop(parts); k; k = notePop(parts)) {
      parts.splice(parts.length - k, k);
      if (has(`/drug/${parts.join('-')}`)) return { to: hit(`/drug/${parts.join('-')}`), permanent: false };
    }
  }
  return null;
}

/** The nearest list for a 404 page: what kind of thing was asked for, by its first folder. Always one of our hubs. */
export function nearestHub(pathname) {
  const top = `/${String(pathname || '').toLowerCase().split('/')[1] || ''}`;
  return { '/drug': ['/drug', 'All drugs'], '/ticker': ['/tickers', 'All companies'], '/pdufa': ['/calendar', 'PDUFA calendar'],
    '/fda-decision': ['/decisions', 'FDA decisions'], '/crl': ['/crl', 'Complete response letters'],
    '/earnings': ['/earnings', 'Earnings dates'], '/conference': ['/conferences', 'Medical conferences'],
    '/readouts': ['/readouts', 'Trial readouts'], '/condition': ['/condition', 'Conditions'],
    '/research': ['/research', 'Studies'], '/learn': ['/learn', 'Guides'], '/devices': ['/devices/decisions', 'Device decisions'],
    '/adcomm': ['/adcomm', 'Advisory committees'] }[top] || null;
}

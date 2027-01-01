// missing.mjs -- answers every address nothing else on www.pdufa.bio serves (vercel.json: the last rewrite, "/(.*)").
// One page of ours fits: redirect to it. Nothing fits: a real 404 page, with links. Rules: api/_missing.mjs.
// The request's own address is never printed, and a redirect target is always one of our own pages.
import { readFileSync } from 'node:fs';
import { resolveMissing, nearestHub } from './_missing.mjs';

let routes = [];
try {
  routes = JSON.parse(readFileSync(new URL('./_routes.json', import.meta.url), 'utf8'));
} catch { routes = []; }

const HUBS = [['/calendar', 'PDUFA calendar'], ['/calendar/2027', '2027 PDUFA dates'], ['/fda-decisions-today', 'FDA decisions today'],
  ['/decisions', 'FDA decisions'], ['/crl', 'Complete response letters'], ['/readouts', 'Trial readouts'], ['/drug', 'All drugs'],
  ['/tickers', 'All companies'], ['/conferences', 'Medical conferences'], ['/sitemap', 'Every page on the site']];

function page(pathname) {
  const near = nearestHub(pathname);
  const links = (near ? [near] : []).concat(HUBS.filter(([h]) => !near || h !== near[0]))
    .map(([h, t]) => `<li><a href="${h}">${t}</a></li>`).join('');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">`
    + `<title>Page not found | pdufa.bio</title><meta name="robots" content="noindex"><link rel="icon" href="/favicon.ico">`
    + `<style>:root{color-scheme:light dark}body{font:17px/1.55 system-ui,sans-serif;max-width:40rem;margin:12vh auto;padding:0 1.25rem}`
    + `li{margin:.45rem 0}a{color:inherit}</style></head><body><main><h1>There is no page at this address</h1>`
    + `<p>pdufa.bio tracks FDA decision dates, FDA decisions, trial readouts and medical conferences. These pages list everything on the site:</p>`
    + `<ul>${links}</ul></main></body></html>`;
}

export default function handler(req, res) {
  const pathname = String(req.url || '/').split('?')[0].split('#')[0];
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.statusCode = 404; res.setHeader('Content-Type', 'text/plain; charset=utf-8'); res.end('Not found\n'); return;
  }
  const hit = resolveMissing(pathname, routes);
  // The answer changes only with a deploy, and a deploy clears the CDN. Browsers ask again after five minutes.
  res.setHeader('Cache-Control', 'public, max-age=300, s-maxage=86400');
  if (hit && hit.to !== pathname) {
    res.statusCode = hit.permanent ? 308 : 307;
    res.setHeader('Location', hit.to); res.end(); return;
  }
  res.statusCode = 404;
  res.setHeader('X-Robots-Tag', 'noindex');
  if (pathname.startsWith('/api/')) {
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    res.end(JSON.stringify({ error: 'not_found', message: 'No such endpoint. The list of endpoints is at https://www.pdufa.bio/developers' }));
  } else if (/\.[a-z0-9]{2,5}$/i.test(pathname) || pathname.startsWith('/.')) {
    res.setHeader('Content-Type', 'text/plain; charset=utf-8'); res.end('Not found\n');
  } else {
    res.setHeader('Content-Type', 'text/html; charset=utf-8'); res.end(page(pathname));
  }
}

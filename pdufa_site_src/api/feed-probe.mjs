// Temporary probe (preview branch only, never merged): how each armed sponsor feed answers from a Vercel function.
import ARMED from './_watch_armed.mjs';
const UAS = { site: 'Mozilla/5.0 (compatible; pdufa.bio news watch; +https://www.pdufa.bio/about)', plain: 'pdufa.bio-news-watch/1.0 (+https://www.pdufa.bio/about)' };
async function probe(url, ua, accept) {
  const t0 = Date.now(), ac = new AbortController(), timer = setTimeout(() => ac.abort(), 15000);
  try {
    const r = await fetch(url, { headers: { 'User-Agent': ua, Accept: accept }, signal: ac.signal, redirect: 'follow' });
    const txt = await r.text();
    return { status: r.status, ms: Date.now() - t0, bytes: txt.length, final: r.url !== url ? r.url : undefined, server: r.headers.get('server'), ctype: r.headers.get('content-type'), head: r.ok ? undefined : txt.slice(0, 160) };
  } catch (e) { return { err: String(e && (e.cause?.code || e.name || e)), ms: Date.now() - t0 }; } finally { clearTimeout(timer); }
}
export default async (req, res) => {
  const feeds = [...new Set(ARMED.rows.flatMap(r => r.feeds || []))];
  const out = {};
  for (const f of feeds) out[f] = { site_any: await probe(f, UAS.site, '*/*'), site_xml: await probe(f, UAS.site, 'application/rss+xml, application/xml;q=0.9, */*;q=0.8'), plain_any: await probe(f, UAS.plain, '*/*') };
  res.setHeader('Content-Type', 'application/json'); res.setHeader('Cache-Control', 'no-store');
  res.status(200).send(JSON.stringify(out, null, 1));
};

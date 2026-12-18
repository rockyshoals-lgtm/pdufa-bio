// Temporary probe (preview branch only, never merged): does EDGAR's current-filings list page with start=?
const U = (t, s) => `https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=${t}&company=&dateb=&owner=include&start=${s}&count=100&output=atom`;
export default async (req, res) => {
  const ua = process.env.SEC_USER_AGENT;
  if (!ua) return res.status(200).json({ err: 'no ua' });
  const out = {};
  for (const t of ['8-K', '6-K']) for (const s of [0, 100, 200, 300]) {
    try {
      const r = await fetch(U(t, s), { headers: { 'User-Agent': ua, Accept: '*/*' } });
      const x = await r.text();
      const ups = [...x.matchAll(/<entry>[\s\S]*?<updated>([^<]+)<\/updated>/g)].map(m => m[1]);
      out[`${t}@${s}`] = { status: r.status, n: ups.length, first: ups[0] || null, last: ups[ups.length - 1] || null };
    } catch (e) { out[`${t}@${s}`] = { err: String(e) }; }
    await new Promise(r => setTimeout(r, 200));
  }
  res.setHeader('Cache-Control', 'no-store');
  res.status(200).json(out);
};

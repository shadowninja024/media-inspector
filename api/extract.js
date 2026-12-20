function extractM3u8FromText(text) {
  if (!text) return null;
  // Unescape common JSON/JS slashes like https:\/\/...m3u8
  const cleaned = text.replace(/\\\//g, '/');
  const match = cleaned.match(/https?:\/\/[^\s"'<>\\]+\.m3u8[^\s"'<>\\]*/i);
  return match ? match[0] : null;
}

async function fetchHtml(url) {
  const res = await fetch(url, {
    headers: {
      'User-Agent':
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    },
    signal: AbortSignal.timeout(15000),
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} fetching ${url}`);
  }
  return res.text();
}

async function extractM3u8(targetUrl) {
  const pageHtml = await fetchHtml(targetUrl);

  // Check if .m3u8 is already in the main page HTML
  const directMatch = extractM3u8FromText(pageHtml);
  if (directMatch) return directMatch;

  // Look for iframe src inside .responsive-player (or fallback iframe)
  const responsiveMatch =
    pageHtml.match(/class=["'][^"']*responsive-player[^"']*["'][\s\S]*?<iframe[^>]+src=["']([^"']+)["']/i) ||
    pageHtml.match(/<iframe[^>]+src=["']([^"']+)["'][^>]*>/i);

  if (!responsiveMatch || !responsiveMatch[1]) {
    throw new Error('Embed URL not found (page may require JS execution)');
  }

  const embedUrl = new URL(responsiveMatch[1], targetUrl).toString();
  const embedHtml = await fetchHtml(embedUrl);

  const streamMatch = extractM3u8FromText(embedHtml);
  if (!streamMatch) {
    throw new Error('No .m3u8 link found in HTML (stream URL may be generated dynamically in JS)');
  }

  return streamMatch;
}

module.exports = async (req, res) => {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const urls = Array.isArray(req.body?.urls)
    ? req.body.urls.map((u) => String(u).trim()).filter(Boolean)
    : [];

  if (!urls.length) {
    return res.status(400).json({ error: 'Please provide at least one URL.' });
  }

  const results = [];
  for (const url of urls.slice(0, 5)) {
    try {
      const m3u8Url = await extractM3u8(url);
      results.push({ url, ok: true, m3u8Url });
    } catch (err) {
      results.push({
        url,
        ok: false,
        error: err instanceof Error ? err.message : String(err),
      });
    }
  }

  return res.status(200).json({ results });
};

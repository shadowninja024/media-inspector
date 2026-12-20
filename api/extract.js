const chromium = require('@sparticuz/chromium');
const puppeteer = require('puppeteer-core');
const path = require('path');

async function extractM3u8(targetUrl) {
  const executablePath = await chromium.executablePath();
  const execDir = path.dirname(executablePath);

  process.env.LD_LIBRARY_PATH = [
    execDir,
    '/tmp',
    process.env.LD_LIBRARY_PATH || '',
  ]
    .filter(Boolean)
    .join(':');

  const browser = await puppeteer.launch({
    args: [
      ...chromium.args,
      '--disable-notifications',
      '--no-sandbox',
      '--disable-setuid-sandbox',
    ],
    defaultViewport: chromium.defaultViewport,
    executablePath,
    headless: chromium.headless,
  });

  try {
    const page = await browser.newPage();
    await page.setUserAgent(
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    );

    let foundM3u8 = null;

    await page.setRequestInterception(true);
    page.on('request', (req) => {
      if (foundM3u8) {
        return req.abort();
      }
      const reqUrl = req.url();
      if (reqUrl.includes('.m3u8')) {
        foundM3u8 = reqUrl;
        return req.abort();
      }
      return req.continue();
    });

    await page.goto(targetUrl, {
      waitUntil: 'domcontentloaded',
      timeout: 25000,
    });

    const embedUrl = await page.evaluate(() => {
      const iframe = document.querySelector('.responsive-player iframe');
      return iframe ? iframe.src : null;
    });

    if (!embedUrl) {
      throw new Error('Embed URL not found');
    }

    await page.goto(embedUrl, {
      waitUntil: 'domcontentloaded',
      timeout: 25000,
    });

    const start = Date.now();
    while (!foundM3u8 && Date.now() - start < 8000) {
      await new Promise((r) => setTimeout(r, 250));
    }

    if (!foundM3u8) {
      throw new Error('No .m3u8 link detected');
    }

    return foundM3u8;
  } finally {
    await browser.close().catch(() => {});
  }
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

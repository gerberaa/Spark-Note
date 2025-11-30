// Node script that opens the local app page and runs showAuthPrompt() in the page
// Usage: node scripts/show-auth.js http://localhost:3000
// Requires: npm i puppeteer

const puppeteer = require('puppeteer');

(async () => {
  const url = process.argv[2] || 'http://localhost:3000';
  const browser = await puppeteer.launch({ headless: false, args: ['--start-maximized'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1200, height: 800 });
  console.log('Opening', url);
  await page.goto(url, { waitUntil: 'networkidle2' });

  // Wait until the showAuthPrompt helper exists on window (as added by script.js)
  try {
    await page.waitForFunction(() => typeof window.showAuthPrompt === 'function', { timeout: 5000 });
    console.log('Found showAuthPrompt(), calling it.');
    await page.evaluate(() => { window.showAuthPrompt(); });
  } catch (err) {
    console.warn('showAuthPrompt() not found — calling DOM fallback.');
    await page.evaluate(() => {
      const el = document.getElementById('auth-modal');
      if (el) el.classList.add('active');
    });
  }

  // keep the browser open so user can interact; close after 20s if you want
  console.log('Auth prompt shown — the browser will remain open. Close manually when done.');
})();

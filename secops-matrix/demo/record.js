// node record.js <player.html> <out-dir>   -> writes <out-dir>/*.webm
const { chromium } = require('playwright');
(async () => {
  const [html, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: out, size: { width: 1280, height: 720 } } });
  const page = await ctx.newPage();
  await page.goto('file://' + html);
  await page.waitForFunction('window.__done === true', null, { timeout: 560000, polling: 1000 });
  const v = page.video();
  await ctx.close(); await browser.close();
  console.log(await v.path());
})();

// Capture an animated HTML page frame by frame: node frames.js PAGE.html OUTDIR FPS N
// The page must expose window.setT(ms) that seeks every animation (all are created paused).
const { chromium } = require('playwright');
(async () => {
  const [page_path, out, fps, n] = process.argv.slice(2);
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await pg.goto('file://' + page_path);
  await pg.evaluate(() => document.fonts.ready);
  await pg.waitForTimeout(300);
  for (let i = 0; i < +n; i++) {
    await pg.evaluate(t => window.setT(t), i * 1000 / +fps);
    await pg.screenshot({ path: `${out}/f${String(i).padStart(4, '0')}.png` });
  }
  await b.close();
})();

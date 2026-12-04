// Still picture for the patched copy, made the way ../flowviz/shot.js makes work/shots/poster.png (paused, notes hidden, 2x).
const { serve, launch, open, OUT, ROOT2, path } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true);
  const { page } = await open(browser, port, { w: 1280, h: 900, ctx: { deviceScaleFactor: 2 } });
  await page.evaluate(() => { window.__flow.state.playing = false; window.__flow.setClock(40); window.__flow.apply(); document.querySelector('.stage-note').hidden = true; document.getElementById('status').hidden = true; });
  await page.waitForTimeout(500);
  await page.locator('#stage').screenshot({ path: path.join(OUT, 'poster.png') });
  await browser.close(); srv.close(); console.log(path.join(OUT, 'poster.png'));
})();

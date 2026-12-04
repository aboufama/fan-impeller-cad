// Probe: does the page load, what does it request, what is in the console
const { serve, launch, open, OUT, path } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port;
  const browser = await launch(true);
  const { page, log } = await open(browser, port, { w: 1280, h: 900, scheme: 'light' });
  console.log('ready:', await page.evaluate('window.__flowReady'), 'THREE:', await page.evaluate('window.THREE && THREE.REVISION'));
  console.log('responses:'); log.responses.forEach(r => console.log(' ', r.status, r.bytes, r.enc, r.type, r.url.slice(0, 140)));
  console.log('failed:', log.failed);
  console.log('console:', log.console);
  console.log('fonts:', await page.evaluate(() => [...document.fonts].map(f => f.family + ' ' + f.weight + ' ' + f.status)));
  console.log('status:', await page.evaluate(() => document.getElementById('status').textContent));
  console.log('gl:', await page.evaluate(() => { const c = document.querySelector('#stage canvas'); const gl = c.getContext('webgl2') || c.getContext('webgl'); const e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; }));
  await page.screenshot({ path: path.join(OUT, 'probe_1280_light_full.png'), fullPage: true });
  await browser.close(); srv.close();
})();

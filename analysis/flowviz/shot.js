// Screenshots of the flow-view page (local copy) with headless Chromium. Usage: node shot.js [outdir]
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, 'web'), OUT = process.argv[2] || path.join(__dirname, 'work', 'shots');
fs.mkdirSync(OUT, { recursive: true });
const types = { '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, r) => {
  const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); } });
}).listen(0, async () => {
  const port = srv.address().port, errs = [];
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  async function page(w, h, scheme, dsf) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dsf || 1, colorScheme: scheme });
    const p = await ctx.newPage();
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
    await p.goto(`http://127.0.0.1:${port}/local.html`);
    await p.waitForFunction('window.__flowReady === true', null, { timeout: 60000 }).catch(() => errs.push('flow never became ready'));
    await p.waitForTimeout(1500);
    return p;
  }
  const jobs = (process.argv[3] || 'desk,room,dir,tip,phone,poster').split(',');
  let p = await page(1280, 1500, 'light', 1);
  if (jobs.includes('desk')) await p.screenshot({ path: path.join(OUT, 'desk_light.png'), fullPage: true });
  const stage = p.locator('#stage');
  if (jobs.includes('room')) { await p.click('#viewRoom'); await p.waitForTimeout(1200); await stage.screenshot({ path: path.join(OUT, 'stage_room.png') }); await p.click('#viewBlade'); }
  if (jobs.includes('dir')) { await p.click('#colDir'); await p.waitForTimeout(600); await stage.screenshot({ path: path.join(OUT, 'stage_dir.png') }); }
  if (jobs.includes('tip')) { await p.click('#bandTip'); await p.click('#surfP'); await p.waitForTimeout(600); await stage.screenshot({ path: path.join(OUT, 'stage_tip_dir_p.png') }); }
  const scroll = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  await p.context().close();
  if (jobs.includes('phone')) {
    p = await page(400, 900, 'dark', 1);
    await p.screenshot({ path: path.join(OUT, 'phone_dark.png'), fullPage: true });
    const sc = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    console.log('phone horizontal overflow px:', sc);
    await p.context().close();
  }
  if (jobs.includes('figure')) {      // two clean stage pictures for the static figure
    p = await page(1100, 900, 'light', 2);
    await p.evaluate(() => { window.__flow.state.playing = false; window.__flow.setClock(40); window.__flow.apply(); document.querySelector('.stage-note').hidden = true; document.getElementById('status').hidden = true; });
    await p.waitForTimeout(400);
    await p.locator('#stage').screenshot({ path: path.join(OUT, 'fig_speed.png') });
    await p.click('#colDir'); await p.click('#bandTip'); await p.waitForTimeout(500);
    await p.locator('#stage').screenshot({ path: path.join(OUT, 'fig_rim.png') });
    await p.context().close();
  }
  if (jobs.includes('poster')) {
    p = await page(1280, 900, 'light', 2);
    await p.evaluate(() => { window.__flow.state.playing = false; window.__flow.apply(); document.querySelector('.stage-note').hidden = true; document.getElementById('status').hidden = true; });
    await p.waitForTimeout(400);
    await p.locator('#stage').screenshot({ path: path.join(OUT, 'poster.png') });
    await p.context().close();
  }
  console.log('desktop horizontal overflow px:', scroll, '| errors:', errs.length ? errs : 'none');
  await browser.close(); srv.close();
});

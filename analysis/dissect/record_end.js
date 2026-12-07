// node record_end.js outdir [W H dpr] [fps] [seconds] [first last]  -> outdir/e0000.jpg ...
// serves web/ (page, photo, camera) with analysis/flowviz/art/web/ (air paths and impeller mesh) behind it
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const DIRS = [path.join(__dirname, 'web'), path.join(__dirname, '..', 'flowviz', 'art', 'web')];
const [out, W = 1080, H = 1920, dpr = 1, fps = 30, secs = 24, first = 0, last] = process.argv.slice(2).map((v, i) => i ? +v : v);
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => {
  const rel = decodeURIComponent(q.url.split('?')[0]);
  const f = DIRS.map(d => path.join(d, rel)).find(p => fs.existsSync(p));
  if (!f) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : f.endsWith('.json') ? 'application/json' : f.endsWith('.jpg') ? 'image/jpeg' : 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
}).listen(0, async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: dpr })).newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/end.html`);
  await p.waitForFunction('window.__ready === true', null, { timeout: 300000 }).catch(() => errs.push('never ready'));
  const n = Math.round(secs * fps), end = last === undefined ? n - 1 : Math.min(last, n - 1), t0 = Date.now();
  for (let i = first; i <= end; i++) {
    await p.evaluate(t => window.renderAt(t), i / fps);
    await p.screenshot({ path: path.join(out, `e${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 93 });
    if ((i - first) % 30 === 0) console.log(i, '/', end, ((Date.now() - t0) / 1000).toFixed(1) + ' s');
  }
  console.log(errs.length ? errs.join('\n') : 'ok');
  await browser.close(); srv.close();
});

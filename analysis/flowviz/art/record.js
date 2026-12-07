// node record.js outdir [fps] [size] [dpr] [frames]  -> outdir/f0000.jpg ...  (camera turns once per clip)
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, 'web');
const out = process.argv[2], fps = +(process.argv[3] || 30), size = +(process.argv[4] || 1080), dpr = +(process.argv[5] || 1);
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => {
  const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200); r.end(d); } });
}).listen(0, async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: size, height: size }, deviceScaleFactor: dpr });
  const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/flow.html`);
  await p.waitForFunction('window.__ready === true', null, { timeout: 300000 }).catch(() => errs.push('never ready'));
  const meta = await p.evaluate('window.__meta');
  const n = +(process.argv[6] || Math.round(meta.clip_s * fps));
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const t = (i / Math.round(meta.clip_s * fps)) * meta.clip_s;
    await p.evaluate(([t, az]) => window.renderAt(t, az), [t, -38 + 360 * t / meta.clip_s]);
    await p.screenshot({ path: path.join(out, `f${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 94 });
    if (i % 40 === 0) console.log(i, '/', n, ((Date.now() - t0) / 1000).toFixed(1) + ' s');
  }
  console.log(errs.length ? errs.join('\n') : 'ok');
  await browser.close(); srv.close();
});

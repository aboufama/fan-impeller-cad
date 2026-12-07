// node shot.js out.png "az=-38&el=13" [size]
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, 'web');
const types = { '.html': 'text/html', '.bin': 'application/octet-stream', '.json': 'application/json' };
const out = process.argv[2], qs = process.argv[3] || '', size = +(process.argv[4] || 1300);
const srv = http.createServer((q, r) => {
  const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); } });
}).listen(0, async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: size, height: size }, deviceScaleFactor: 2 });
  const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/vortex.html?${qs}`);
  await p.waitForFunction('window.__ready === true', null, { timeout: 240000 }).catch(() => errs.push('never ready'));
  await p.waitForTimeout(500);
  await p.screenshot({ path: out });
  console.log(errs.length ? errs.join('\n') : 'ok', out);
  await browser.close(); srv.close();
});

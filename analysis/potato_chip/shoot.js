// node shoot.js outdir [W H dpr] -> outdir/<view>.png for every view in web/blade.html
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, 'web');
const [out, W = 1600, H = 1100, dpr = 2] = process.argv.slice(2).map((v, i) => i ? +v : v);
const views = (process.env.VIEWS || 'hero,tip,edge,fan').split(',');
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => {
  const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0]));
  if (!fs.existsSync(f)) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : f.endsWith('.json') ? 'application/json' : 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
}).listen(0, async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: dpr })).newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/blade.html`);
  await p.waitForFunction('window.__ready === true', null, { timeout: 300000 }).catch(() => errs.push('never ready'));
  for (const v of views) {
    await p.evaluate(n => window.show(n), v);
    await p.screenshot({ path: path.join(out, `${v}.png`) });
    console.log('wrote', v);
  }
  console.log(errs.length ? errs.join('\n') : 'ok');
  await browser.close(); srv.close();
});

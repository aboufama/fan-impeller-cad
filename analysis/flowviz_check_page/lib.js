// Shared helpers for the page checks: a static server for ../flowviz/web and a headless Chromium with software WebGL.
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const WEB = path.join(__dirname, '..', 'flowviz', 'web');
// PAGE_ROOT=<dir>: serve the files found in <dir> in place of those in flowviz/web (used to test the proposed fixes in ./patched)
const ROOT2 = process.env.PAGE_ROOT ? path.resolve(process.env.PAGE_ROOT) : null;
const TAG = process.env.PAGE_TAG || (ROOT2 ? 'patched' : '');      // PAGE_TAG names the version under test in the output file names
const OUT = path.join(__dirname, TAG ? 'shots_' + TAG : 'shots');
const RES = name => path.join(__dirname, (TAG ? TAG + '_' : '') + name);
fs.mkdirSync(OUT, { recursive: true });
const types = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.js': 'text/javascript' };
const GL_ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];

function serve(extraRoot = ROOT2) {
  return new Promise(res => {
    const srv = http.createServer((q, r) => {
      const u = decodeURIComponent(q.url.split('?')[0]);
      let f = path.join(WEB, u);
      if (extraRoot && fs.existsSync(path.join(extraRoot, u))) f = path.join(extraRoot, u);
      const exposed = u === '/local_x.html';      // the same page with the scene objects exposed on window.__flow.X (for tests only)
      if (exposed) f = path.join(extraRoot && fs.existsSync(path.join(extraRoot, 'local.html')) ? extraRoot : WEB, 'local.html');
      fs.readFile(f, (e, d) => {
        if (!e && exposed) {
          const src = d.toString('utf8'), key = 'window.__flow = { state: state,';
          if (!src.includes(key)) { r.writeHead(500); r.end('marker not found'); return; }
          d = Buffer.from(src.replace(key, 'window.__flow = { X: { scene: scene, renderer: renderer, lineObj: lineObj, streakObj: streakObj, heads: heads, wheel: wheel, mesh: mesh, wall: wall, lines: lines, streaks: streaks, sp: sp, sc: sc, hp: hp, hc: hc, lc: lc, lp: lp, vcol: vcol, lg: lg, bandSeg: bandSeg, segLine: segLine, segPt: segPt, meta: meta, getClock: function () { return clock; }, draw: draw, hover: hover, recolour: recolour, BG: BG, TAIL: TAIL }, state: state,'));
        }
        if (e) { r.writeHead(404); r.end(); }
        else { r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }
      });
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

async function launch(gl = true, extra = []) {
  return chromium.launch({ args: (gl ? GL_ARGS : []).concat(extra) });
}

// open the page; returns {page, ctx, log} where log collects console errors, page errors, failed requests and all responses
async function open(browser, port, opt = {}) {
  const ctx = await browser.newContext(Object.assign({
    viewport: { width: opt.w || 1280, height: opt.h || 900 }, deviceScaleFactor: 1, colorScheme: opt.scheme || 'light',
  }, opt.ctx || {}));
  const page = await ctx.newPage();
  const log = { console: [], errors: [], failed: [], responses: [] };
  page.on('console', m => { log.console.push(m.type() + ': ' + m.text()); if (m.type() === 'error') log.errors.push(m.text()); });
  page.on('pageerror', e => log.errors.push('PAGEERROR ' + e.message));
  page.on('requestfailed', r => log.failed.push(r.url() + ' ' + (r.failure() && r.failure().errorText)));
  page.on('response', async r => {
    const rec = { url: r.url(), status: r.status(), type: r.headers()['content-type'] || '', enc: r.headers()['content-encoding'] || '' };
    log.responses.push(rec);
    try { const b = await r.body(); rec.bytes = b.length; } catch (e) { rec.bytes = null; }
    if (r.status() >= 400) log.failed.push(r.url() + ' HTTP ' + r.status());
  });
  if (opt.before) await opt.before(page, ctx);
  await page.goto(`http://127.0.0.1:${port}/${opt.file || 'local.html'}`, { waitUntil: 'load' });
  if (opt.wait !== false) {
    await page.waitForFunction('window.__flowReady === true', null, { timeout: 90000 }).catch(() => log.errors.push('flow never became ready'));
    await page.waitForTimeout(opt.settle || 1200);
  }
  return { page, ctx, log };
}

module.exports = { chromium, serve, launch, open, WEB, OUT, RES, ROOT2, GL_ARGS, fs, path, zlib };

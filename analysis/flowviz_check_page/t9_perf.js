// Check 9: JavaScript time per animation frame and the size of what the page loads.
const { serve, launch, open, OUT, RES, path, fs, zlib, WEB } = require('./lib');
const stats = a => { const s = [...a].sort((x, y) => x - y), q = p => s[Math.min(s.length - 1, Math.floor(p * s.length))]; return { n: s.length, mean: +(s.reduce((x, y) => x + y, 0) / Math.max(1, s.length)).toFixed(2), median: +q(0.5).toFixed(2), p95: +q(0.95).toFixed(2), max: +s[s.length - 1].toFixed(2) }; };
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = {};
  // ---------- sizes (unmodified page), with transfer sizes from the network layer
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
    const page = await ctx.newPage(), cdp = await ctx.newCDPSession(page); await cdp.send('Network.enable');
    const req = {}; cdp.on('Network.responseReceived', e => { req[e.requestId] = { url: e.response.url, type: e.type, status: e.response.status, enc: e.response.headers['content-encoding'] || e.response.headers['Content-Encoding'] || '' }; });
    cdp.on('Network.loadingFinished', e => { if (req[e.requestId]) req[e.requestId].transfer = e.encodedDataLength; });
    const bodies = {}; page.on('response', async r => { try { bodies[r.url()] = (await r.body()).length; } catch (e) { } });
    const t0 = Date.now();
    await page.addInitScript(() => { window.__t = { nav: performance.now() }; });
    await page.goto(`http://127.0.0.1:${port}/local.html`, { waitUntil: 'load' });
    await page.waitForFunction('window.__flowReady === true', null, { timeout: 90000 });
    R.readyAfterMs = Date.now() - t0;
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight)); await page.waitForTimeout(1500);
    const rows = Object.values(req).map(r => ({ file: r.url.replace(/^https?:\/\/127\.0\.0\.1:\d+\//, '').replace(/\?.*/, '').slice(0, 90), status: r.status, encoding: r.enc, transferBytes: Math.round(r.transfer || 0), decodedBytes: bodies[r.url] }));
    R.files = rows; R.totalTransfer = rows.reduce((s, r) => s + r.transferBytes, 0); R.totalDecoded = rows.reduce((s, r) => s + (r.decodedBytes || 0), 0);
    R.timing = await page.evaluate(() => { const e = performance.getEntriesByType('resource').map(r => ({ name: r.name.split('/').pop().slice(0, 40), ms: Math.round(r.duration) })); return { resources: e, dcl: Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd) }; });
    await ctx.close();
  }
  // what the local data would weigh if the host compresses it
  R.compress = {}; for (const f of ['flowdata.json', 'impeller-flow-view.html']) { const b = fs.readFileSync(path.join(WEB, f)); R.compress[f] = { raw: b.length, gzip: zlib.gzipSync(b, { level: 6 }).length, brotli: zlib.brotliCompressSync(b).length }; }

  // ---------- frame cost on the unmodified page: time spent inside each requestAnimationFrame callback
  const rafProbe = () => { const raf = window.requestAnimationFrame.bind(window); window.__ft = []; window.__fi = []; let last = 0;
    window.requestAnimationFrame = cb => raf(t => { const a = performance.now(); cb(t); const b = performance.now(); window.__ft.push(b - a); if (last) window.__fi.push(a - last); last = a; }); };
  for (const [name, w, h, dsf, throttle] of [['desktop_1280', 1280, 900, 1, 1], ['phone_390_dpr2', 390, 844, 2, 1], ['phone_390_dpr2_cpu4x', 390, 844, 2, 4]]) {
    const { page, ctx } = await open(browser, port, { w, h, ctx: { deviceScaleFactor: dsf }, before: async p => { await p.addInitScript(rafProbe); } });
    const cdp = await ctx.newCDPSession(page); if (throttle > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: throttle });
    const take = async (label, ms) => { await page.evaluate(() => { window.__ft.length = 0; window.__fi.length = 0; }); await page.waitForTimeout(ms); const d = await page.evaluate(() => ({ ft: window.__ft.slice(), fi: window.__fi.slice() })); return { jsPerFrame_ms: stats(d.ft), frameInterval_ms: stats(d.fi) }; };
    const o = {};
    o.blade_playing = await take('blade', 2500);
    const box = await page.locator('#stage').boundingBox();
    // pointer moving over the lines (tooltip raycast every frame)
    await page.evaluate(() => { window.__ft.length = 0; window.__fi.length = 0; });
    for (let i = 0; i < 60; i++) { await page.mouse.move(box.x + box.width * (0.25 + 0.5 * i / 60), box.y + box.height * (0.45 + 0.2 * Math.sin(i / 6))); await page.waitForTimeout(30); }
    { const d = await page.evaluate(() => ({ ft: window.__ft.slice(), fi: window.__fi.slice() })); o.blade_playing_pointer_moving = { jsPerFrame_ms: stats(d.ft), frameInterval_ms: stats(d.fi) }; }
    await page.mouse.move(box.x - 5, box.y - 5);
    await page.click('#viewRoom'); o.room_playing = await take('room', 2500);
    await page.click('#play'); o.room_paused = await take('paused', 1500);
    // cost of one control click (recolour of all lines and the surface)
    o.clickCost_ms = await page.evaluate(() => { const out = {}; for (const id of ['viewBlade', 'colDir', 'surfP', 'bandTip', 'bandAll', 'surfPlain', 'colSpeed']) { const a = performance.now(); document.getElementById(id).click(); out[id] = +(performance.now() - a).toFixed(2); } return out; });
    R[name] = o; await ctx.close();
  }
  // ---------- parts, on the instrumented copy: the streak loop alone, the render call, the hover ray, a ray against the wheel
  {
    const { page, ctx } = await open(browser, port, { w: 1280, h: 900, file: 'local_x.html' });
    R.parts = await page.evaluate(() => {
      const F = window.__flow, X = F.X, THREE = window.THREE, out = {}; const N = 60;
      const time = fn => { const a = []; for (let i = 0; i < N; i++) { const t = performance.now(); fn(i); a.push(performance.now() - t); } a.sort((x, y) => x - y); return { median: +a[N >> 1].toFixed(3), p95: +a[Math.floor(N * 0.95)].toFixed(3), max: +a[N - 1].toFixed(3) }; };
      const gl = X.renderer.getContext();
      for (const view of ['blade', 'room']) { F.state.view = view; F.apply();
        out[view + '_draw_total_ms'] = time(i => { F.setClock(100 + i); X.draw(); });
        out[view + '_draw_and_gpu_finish_ms'] = time(i => { F.setClock(100 + i); X.draw(); gl.finish(); });
        const real = X.renderer.render; X.renderer.render = function () { };
        out[view + '_streak_loop_only_ms'] = time(i => { F.setClock(100 + i); X.draw(); }); X.renderer.render = real; }
      F.state.view = 'blade'; F.apply();
      out.recolour_ms = time(() => X.recolour());
      const ray = new THREE.Raycaster(); ray.params.Line.threshold = 2.2;
      out.ray_lines_ms = time(i => { ray.setFromCamera({ x: -0.5 + i / N, y: 0.1 }, F.camera); ray.intersectObject(X.lineObj); });
      out.ray_wheel_mesh_ms = time(i => { ray.setFromCamera({ x: -0.5 + i / N, y: 0.1 }, F.camera); ray.intersectObject(X.mesh); });
      out.counts = { lineSegments: X.lg.attributes.position.count / 2, streaks: X.streaks.length, streakSegments: X.streaks.length * X.TAIL, wheelTriangles: X.mesh.geometry.index.count / 3, wheelVertices: X.mesh.geometry.attributes.position.count, drawCalls: X.renderer.info.render.calls, trianglesDrawn: X.renderer.info.render.triangles, linesDrawn: X.renderer.info.render.lines, points: X.renderer.info.render.points, geometries: X.renderer.info.memory.geometries };
      out.memory = performance.memory ? { usedJSHeapMB: +(performance.memory.usedJSHeapSize / 1048576).toFixed(1) } : null;
      return out;
    });
    await ctx.close();
  }
  fs.writeFileSync(RES('results_t9_perf.json'), JSON.stringify(R, null, 1));
  console.log(JSON.stringify(R, null, 1));
  await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

// Checks 6 and 7: JavaScript off, WebGL unavailable, scripts or data blocked, reduced motion.
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
const look = () => {
  const q = id => document.getElementById(id), st = q('stage').getBoundingClientRect(), po = q('poster'), pr = po.getBoundingClientRect();
  const vis = el => { const s = getComputedStyle(el); return !el.hidden && s.display !== 'none' && s.visibility !== 'hidden'; };
  return {
    ready: window.__flowReady === true,
    poster: { hiddenAttr: po.hidden, visible: vis(po), loaded: po.complete && po.naturalWidth > 0, natural: [po.naturalWidth, po.naturalHeight], rect: [Math.round(pr.width), Math.round(pr.height)], coversStage: Math.abs(pr.width - st.width) < 1 && Math.abs(pr.height - st.height) < 1 },
    status: q('status').textContent, statusVisible: vis(q('status')),
    canvas: !!document.querySelector('#stage canvas'),
    noscript: [...document.querySelectorAll('noscript')].length,
    tableRows: q('rows').children.length,
    play: q('play').textContent, playPressed: q('play').getAttribute('aria-pressed'),
    controlsVisible: vis(document.querySelector('.controls')), legendVisible: vis(q('legendSpeed')),
    note: q('viewTitle').textContent,
  };
};
(async () => {
  const srv = await serve(), port = srv.address().port, R = {};
  const run = async (name, browser, opt, after) => {
    const { page, ctx, log } = await open(browser, port, Object.assign({ w: 1280, h: 900, scheme: 'light', wait: false }, opt));
    await page.waitForTimeout(opt.waitMs || 4000);
    const r = await page.evaluate(look).catch(e => ({ evalError: e.message }));
    r.errors = log.errors; r.failed = log.failed;
    if (after) Object.assign(r, await after(page));
    await page.locator('#stage').screenshot({ path: path.join(OUT, `fallback_${name}.png`) });
    await page.screenshot({ path: path.join(OUT, `fallback_${name}_page.png`) });
    R[name] = r; console.log(name, JSON.stringify(r, null, 1));
    await ctx.close();
  };
  // (1) JavaScript disabled (WebGL flags on, irrelevant). page.evaluate still works in Playwright with JS disabled.
  let browser = await launch(true);
  await run('js_off', browser, { ctx: { javaScriptEnabled: false } });
  await run('js_off_390_dark', browser, { w: 390, h: 844, scheme: 'dark', ctx: { javaScriptEnabled: false } });
  // (2) three.js blocked (CDN unreachable)
  await run('three_blocked', browser, { before: async p => { await p.route('**/three.min.js', r => r.abort()); } });
  // (3) only the orbit controls script blocked
  await run('orbit_blocked', browser, { before: async p => { await p.route('**/OrbitControls.js', r => r.abort()); } });
  // (4) flow data missing
  await run('data_404', browser, { before: async p => { await p.route('**/flowdata.json', r => r.fulfill({ status: 404, body: 'not found' })); } });
  // (4b) flow data arrives very slowly: what does the stage show meanwhile?
  await run('data_slow', browser, { waitMs: 2500, before: async p => { await p.route('**/flowdata.json', async r => { await new Promise(s => setTimeout(s, 60000)); r.abort().catch(() => {}); }); } });
  // (5) fonts blocked: page still fine?
  await run('fonts_blocked', browser, { waitMs: 6000, before: async p => { await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort()); } }, async p => ({ bodyFont: await p.evaluate(() => getComputedStyle(document.body).fontFamily.slice(0, 60)), overflowX: await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) }));
  // (7) reduced motion
  await run('reduced_motion', browser, { wait: true, waitMs: 1500, ctx: { reducedMotion: 'reduce' }, file: 'local_x.html' }, async p => {
    const a = await p.evaluate(async () => { const X = window.__flow.X, c0 = X.getClock(), cv = document.querySelector('#stage canvas'); const g = () => { const d = document.createElement('canvas'); d.width = cv.width; d.height = cv.height; const k = d.getContext('2d'); k.drawImage(cv, 0, 0); return k.getImageData(0, 0, cv.width, cv.height).data; }; const A = g(); await new Promise(r => setTimeout(r, 1500)); const B = g(); let n = 0; for (let i = 0; i < A.length; i += 4) if (A[i] !== B[i] || A[i + 1] !== B[i + 1] || A[i + 2] !== B[i + 2]) n++; return { clock0: c0, clock1: X.getClock(), pixelsChangedIn1500ms: n, playing: window.__flow.state.playing, mq: matchMedia('(prefers-reduced-motion: reduce)').matches }; });
    await p.click('#play'); await p.waitForTimeout(700);
    const b = await p.evaluate(() => ({ clockAfterPlay: window.__flow.X.getClock(), label: document.getElementById('play').textContent }));
    await p.click('#play'); await p.evaluate(() => window.scrollTo(0, 0));
    // room view while paused under reduced motion: is anything shown at clock 0?
    await p.click('#viewRoom'); await p.waitForTimeout(400); await p.evaluate(() => window.scrollTo(0, 0));
    await p.locator('#stage').screenshot({ path: path.join(OUT, 'reduced_motion_room_paused.png') });
    const c = await p.evaluate(() => { const X = window.__flow.X; let live = 0; const per = X.TAIL * 6; X.streaks.forEach((s, i) => { for (let t = 0; t < X.TAIL; t++) { const o = i * per + t * 6; if (X.sp[o] !== X.sp[o + 3] || X.sp[o + 1] !== X.sp[o + 4]) { live++; break; } } }); return { roomPausedLiveStreaks: live, clock: X.getClock() }; });
    await p.click('#viewBlade'); await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(300);
    return Object.assign(a, b, c);
  });
  await browser.close();
  // (6) WebGL unavailable: launch without the software GL flags, and once with the GPU and software rasteriser disabled
  browser = await launch(false);
  await run('no_gl_flags', browser, { waitMs: 6000 }, async p => ({ webglCtx: await p.evaluate(() => { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); }), hasWebGLRenderingContext: await p.evaluate(() => !!window.WebGLRenderingContext) }));
  await browser.close();
  browser = await launch(false, ['--disable-gpu', '--disable-software-rasterizer', '--disable-3d-apis']);
  await run('gl_disabled', browser, { waitMs: 6000 }, async p => ({ webglCtx: await p.evaluate(() => { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); }), hasWebGLRenderingContext: await p.evaluate(() => !!window.WebGLRenderingContext) }));
  await run('gl_disabled_390_dark', browser, { w: 390, h: 844, scheme: 'dark', waitMs: 6000 });
  await browser.close();
  fs.writeFileSync(RES('results_t6_fallback.json'), JSON.stringify(R, null, 1));
  srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

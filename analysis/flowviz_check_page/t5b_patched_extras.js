// Extra checks of the proposed fixes (run with PAGE_ROOT=patched): wheel gating, reset, inert controls while loading,
// tooltip cost with the occlusion test, and screenshots of the states whose look changed.
const { serve, launch, open, OUT, RES, ROOT2, path, fs } = require('./lib');
if (!ROOT2) { console.error('run with PAGE_ROOT=patched_v2 PAGE_TAG=v2p'); process.exit(1); }
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = {};
  {
    const { page, ctx, log } = await open(browser, port, { w: 1280, h: 1100, file: 'local_x.html' });
    const frames = async n => { for (let i = 0; i < n; i++) await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); };
    const st = () => page.evaluate(() => ({ d: +window.__flow.camera.position.distanceTo(window.__flow.controls.target).toFixed(1), sy: window.scrollY, zoomOn: window.__flow.controls.enableZoom }));
    const box = await page.locator('#stage').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    await page.mouse.move(cx, cy); R.wheel = { start: await st() };
    await page.mouse.wheel(0, 300); await frames(20); R.wheel.wheelBeforeClick = await st();
    await page.evaluate(() => window.scrollTo(0, 0)); await frames(3);
    await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.up(); await frames(3);
    await page.mouse.wheel(0, 300); await frames(20); R.wheel.wheelAfterClick = await st();
    await page.mouse.move(box.x - 30, cy); await frames(3); await page.mouse.move(cx, cy); await frames(3);
    await page.mouse.wheel(0, 300); await frames(20); R.wheel.wheelAfterLeavingAndComingBack = await st();
    await page.evaluate(() => window.scrollTo(0, 0)); await frames(3);
    // reset
    await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.move(cx + 140, cy + 60, { steps: 5 }); await page.mouse.up(); await frames(30);
    const before = await page.evaluate(() => window.__flow.camera.position.toArray().map(v => +v.toFixed(1)));
    await page.click('#reset'); await frames(30);
    R.reset = { cameraAfterDrag: before, cameraAfterReset: await page.evaluate(() => window.__flow.camera.position.toArray().map(v => +v.toFixed(1))), target: await page.evaluate(() => window.__flow.controls.target.toArray()) };
    await page.evaluate(() => window.scrollTo(0, 0));
    // tooltip cost: hover() as patched, pointer on the hub (worst case: many hidden lines behind) and on the rings
    R.hoverCost = await page.evaluate(() => {
      const F = window.__flow, X = F.X, stage = document.getElementById('stage'), r = stage.getBoundingClientRect(), out = {};
      const run = (fx, fy) => { const a = []; for (let i = 0; i < 40; i++) { stage.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + r.width * fx + i % 5, clientY: r.top + r.height * fy + (i % 3), bubbles: true, buttons: 0 })); const t = performance.now(); X.hover(); a.push(performance.now() - t); } a.sort((x, y) => x - y); return { median_ms: +a[20].toFixed(2), p95_ms: +a[37].toFixed(2), tip: document.getElementById('tip').hidden ? null : document.getElementById('tip').innerText }; };
      out.onHubFace = run(0.5, 0.37); out.onBlade = run(0.62, 0.42); out.onOuterRings = run(0.3, 0.68); out.onBackground = run(0.04, 0.9); return out;
    });
    // looks
    await page.click('#play'); await page.evaluate(() => window.__flow.setClock(100)); await frames(3);
    await page.click('#surfP'); await frames(3); await page.locator('#stage').screenshot({ path: path.join(OUT, 'patched_pressure_speed.png') });
    R.pressureState = await page.evaluate(() => ({ lineOpacity: window.__flow.X.lineObj.material.opacity, legendP: document.getElementById('legendP').innerText, legendSpeed: document.getElementById('legendSpeed').innerText }));
    await page.click('#surfPlain'); await frames(3); R.plainOpacity = await page.evaluate(() => window.__flow.X.lineObj.material.opacity);
    await page.click('#viewRoom'); await frames(3); R.roomLegend = await page.evaluate(() => ({ text: document.getElementById('legendSpeed').innerText, hintHidden: document.getElementById('legendHint').hidden, sub: document.getElementById('viewSub').textContent })); await page.click('#viewBlade');
    await page.click('#colDir'); await frames(3); R.dirLegend = await page.evaluate(() => document.getElementById('legendDir').innerText); await page.click('#colSpeed');
    await page.evaluate(() => window.scrollTo(0, 0));
    const b2 = await page.locator('#stage').boundingBox();
    await page.mouse.move(b2.x + b2.width / 2, b2.y + b2.height / 2); await page.mouse.down(); await page.mouse.up();
    for (let i = 0; i < 40; i++) await page.mouse.wheel(0, -400); await frames(30);
    await page.mouse.move(b2.x - 30, b2.y + 50); await frames(3);
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'patched_zoom_nearest.png') });
    R.errors = log.errors; await ctx.close();
  }
  { // controls while the data are still loading
    const { page, ctx } = await open(browser, port, { w: 1280, h: 1100, wait: false, before: async p => { await p.route('**/flowdata.json', async r => { await new Promise(s => setTimeout(s, 6000)); r.continue(); }); } });
    await page.waitForTimeout(2500);
    const bb = await page.locator('#viewRoom').boundingBox();
    await page.mouse.click(bb.x + bb.width / 2, bb.y + bb.height / 2); await page.waitForTimeout(200);
    R.loading = await page.evaluate(() => ({ inert: document.getElementById('controls').inert, opacity: getComputedStyle(document.getElementById('controls')).opacity, noteAfterClickOnStandInTheRoom: document.getElementById('viewTitle').textContent, legend: document.getElementById('legendTitle').textContent, status: document.getElementById('status').textContent, posterHidden: document.getElementById('poster').hidden }));
    await page.screenshot({ path: path.join(OUT, 'patched_loading.png') });
    await page.waitForFunction('window.__flowReady === true', null, { timeout: 60000 }); await page.waitForTimeout(500);
    R.afterLoad = await page.evaluate(() => ({ inert: document.getElementById('controls').inert, opacity: getComputedStyle(document.getElementById('controls')).opacity }));
    await page.click('#viewRoom'); R.afterLoad.noteAfterClick = await page.evaluate(() => document.getElementById('viewTitle').textContent);
    await ctx.close();
  }
  { // phone, default look
    const { page, ctx } = await open(browser, port, { w: 390, h: 844, scheme: 'dark' });
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'patched_phone_default.png') });
    await ctx.close();
  }
  fs.writeFileSync(RES('results_t5b_extras.json'), JSON.stringify(R, null, 1)); console.log(JSON.stringify(R, null, 1));
  await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

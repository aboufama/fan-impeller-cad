// Checks 4 and 5: hover tooltip (numbers, position, not while dragging), drag, wheel, touch.
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = {};
  // =============== desktop, 1280 light, instrumented copy ===============
  {
    const { page, ctx, log } = await open(browser, port, { w: 1280, h: 1100, scheme: 'light', file: 'local_x.html' });   // tall enough that no click scrolls the page
    const frames = async n => { for (let i = 0; i < n; i++) await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); };
    await page.click('#play'); await page.evaluate(() => window.__flow.setClock(100)); await frames(3);
    await page.evaluate(() => window.scrollTo(0, 0)); await frames(2);
    const box = await page.locator('#stage').boundingBox();
    R.scrollYAtStart = await page.evaluate(() => window.scrollY); R.stageBox = box;
    const tipState = () => page.evaluate(() => { const t = document.getElementById('tip'), s = document.getElementById('stage').getBoundingClientRect(), r = t.getBoundingClientRect(); return { hidden: t.hidden, text: t.hidden ? '' : t.innerText, inside: t.hidden ? null : (r.left >= s.left - 0.5 && r.right <= s.right + 0.5 && r.top >= s.top - 0.5 && r.bottom <= s.bottom + 0.5), rect: t.hidden ? null : [Math.round(r.left - s.left), Math.round(r.top - s.top), Math.round(r.width), Math.round(r.height)], stage: [Math.round(s.width), Math.round(s.height)] }; });
    const hoverAt = async (x, y) => { const sy = await page.evaluate(() => window.scrollY); if (sy !== 0) throw new Error('page scrolled to ' + sy); await page.mouse.move(box.x + x, box.y + y); await frames(2); return tipState(); };
    // (a) known points: the point of a line that is nearest to the camera along its own ray (so nothing else is hit first)
    const targets = await page.evaluate(() => {
      const F = window.__flow, X = F.X, THREE = window.THREE, cv = document.querySelector('#stage canvas'), W = cv.clientWidth, H = cv.clientHeight, out = [];
      const ray = new THREE.Raycaster(); ray.params.Line.threshold = 2.2; const v = new THREE.Vector3();
      const pick = (band, minR, maxR) => {
        for (let li = 0; li < X.lines.length; li++) { const L = X.lines[li]; if (L.band !== band) continue;
          for (let a = L.a0 + 2; a < L.a1 - 2; a += 3) {
            const r = Math.hypot(L.P[a * 3], L.P[a * 3 + 1]); if (r < minR || r > maxR) continue;
            v.set(L.P[a * 3], L.P[a * 3 + 1], L.P[a * 3 + 2]).project(F.camera); if (Math.abs(v.x) > 0.9 || Math.abs(v.y) > 0.8) continue;
            ray.setFromCamera({ x: v.x, y: v.y }, F.camera);
            const hl = ray.intersectObject(X.lineObj), hm = ray.intersectObject(X.mesh);
            if (!hl.length) continue; const si = hl[0].index >> 1;
            if (X.segLine[si] !== li || Math.abs(X.segPt[si] - a) > 1) continue;          // another line is in front
            if (hm.length && hm[0].distance < hl[0].distance) continue;                    // behind the wheel
            out.push({ band, li, a, x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, r_mm: r, z_mm: L.P[a * 3 + 2], w: L.w[a] / 255 * X.meta.w_scale, u: L.u[a] / 255 * X.meta.u_scale, wRaw: L.w[a], back: L.back[a], kind: L.kind, seed_r: L.r });
            return; } } };
      pick('hub', 50, 70); pick('mid', 70, 95); pick('tip', 96, 110); pick('tip', 138, 150); pick('tip', 115, 135);
      // a point that is flagged as heading back
      for (let li = 0; li < X.lines.length && out.length < 6; li++) { const L = X.lines[li]; for (let a = L.a0 + 2; a < L.a1 - 2; a++) { if (!L.back[a]) continue; v.set(L.P[a * 3], L.P[a * 3 + 1], L.P[a * 3 + 2]).project(F.camera); if (Math.abs(v.x) > 0.9 || Math.abs(v.y) > 0.8) continue; ray.setFromCamera({ x: v.x, y: v.y }, F.camera); const hl = ray.intersectObject(X.lineObj), hm = ray.intersectObject(X.mesh); if (!hl.length || X.segLine[hl[0].index >> 1] !== li || Math.abs(X.segPt[hl[0].index >> 1] - a) > 1 || (hm.length && hm[0].distance < hl[0].distance)) continue; out.push({ band: L.band, li, a, x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, r_mm: Math.hypot(L.P[a * 3], L.P[a * 3 + 1]), z_mm: L.P[a * 3 + 2], w: L.w[a] / 255 * X.meta.w_scale, u: L.u[a] / 255 * X.meta.u_scale, wRaw: L.w[a], back: 1, kind: L.kind, seed_r: L.r }); break; } }
      return out;
    });
    R.known = [];
    for (const t of targets) { const s = await hoverAt(t.x, t.y); R.known.push({ expect: { band: t.band, r_mm: +t.r_mm.toFixed(1), z_mm: +t.z_mm.toFixed(1), w: +t.w.toFixed(1), u: +t.u.toFixed(1), wRaw: t.wRaw, back: t.back }, at: [Math.round(t.x), Math.round(t.y)], tip: s }); }
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'hover_1280_light_known.png') });
    // (b) empty background: far corner, no tooltip
    R.emptyCorner = await hoverAt(30, box.height - 60);
    // (c) pointing at the hub face, where no line is drawn: does a tooltip of a line behind the wheel appear?
    R.occlusion = await page.evaluate(async () => {
      const F = window.__flow, X = F.X, THREE = window.THREE, cv = document.querySelector('#stage canvas'), W = cv.clientWidth, H = cv.clientHeight;
      const ray = new THREE.Raycaster(); ray.params.Line.threshold = 2.2; let n = 0, behind = 0; const ex = [];
      for (let y = 10; y < H; y += 8) for (let x = 10; x < W; x += 8) {
        ray.setFromCamera({ x: x / W * 2 - 1, y: -(y / H) * 2 + 1 }, F.camera);
        const hl = ray.intersectObject(X.lineObj), hm = ray.intersectObject(X.mesh);
        if (!hl.length) continue; n++;
        if (hm.length && hm[0].distance < hl[0].distance - 3) { behind++; if (ex.length < 400) ex.push([x, y, +(hl[0].distance - hm[0].distance).toFixed(0)]); }
      }
      return { gridPointsWithALineHit: n, ofWhichFirstHitIsBehindTheWheel: behind, examples: ex };
    });
    // try a few of those positions for real: is the pixel there free of line colour, and does the tooltip show?
    const exs = R.occlusion.examples.filter(e => e[2] > 15); R.occlusionLive = [];
    for (const e of exs.filter((_, i) => i % Math.max(1, Math.floor(exs.length / 8)) === 0).slice(0, 8)) {
      const s = await hoverAt(e[0], e[1]);
      const px = await page.evaluate(([x, y]) => { const c = document.querySelector('#stage canvas'), d = document.createElement('canvas'); d.width = c.width; d.height = c.height; const g = d.getContext('2d'); g.drawImage(c, 0, 0); const im = g.getImageData(Math.max(0, x - 4), Math.max(0, y - 4), 9, 9).data; let blue = 0; for (let i = 0; i < im.length; i += 4) if (im[i + 2] - im[i] > 38) blue++; return { bluePixelsIn9x9: blue, centre: [...g.getImageData(x, y, 1, 1).data].slice(0, 3) }; }, [e[0], e[1]]);
      R.occlusionLive.push({ at: [e[0], e[1]], lineIsBehindWheelBy_mm: e[2], tip: s.hidden ? null : s.text, px });
      if (!s.hidden && R.occlusionLive.filter(o => o.shot).length === 0) { await page.locator('#stage').screenshot({ path: path.join(OUT, 'hover_1280_light_behind_wheel.png') }); R.occlusionLive[R.occlusionLive.length - 1].shot = true; }
    }
    R.occlusion.examples = R.occlusion.examples.slice(0, 5);
    // (d) tooltip near the right and bottom edges: zoom in so that lines reach the edges, then scan
    await page.evaluate(() => { const f = window.__flow; f.camera.position.sub(f.controls.target).multiplyScalar(0.55).add(f.controls.target); f.controls.update(); }); await frames(25);
    R.edges = { right: [], bottom: [], corner: [] };
    for (let y = 120; y < box.height - 40 && R.edges.right.length < 4; y += 23) for (const dx of [3, 8, 14]) { const s = await hoverAt(box.width - dx, y); if (!s.hidden) { R.edges.right.push({ at: [Math.round(box.width - dx), y], inside: s.inside, rect: s.rect, text: s.text }); break; } }
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'hover_1280_light_right_edge.png') });
    for (let x = 200; x < box.width - 40 && R.edges.bottom.length < 4; x += 37) for (const dy of [3, 8, 14]) { const s = await hoverAt(x, box.height - dy); if (!s.hidden) { R.edges.bottom.push({ at: [x, Math.round(box.height - dy)], inside: s.inside, rect: s.rect, text: s.text }); break; } }
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'hover_1280_light_bottom_edge.png') });
    for (let d = 3; d < 60 && R.edges.corner.length < 2; d += 4) { const s = await hoverAt(box.width - d, box.height - d); if (!s.hidden) R.edges.corner.push({ at: [Math.round(box.width - d), Math.round(box.height - d)], inside: s.inside, rect: s.rect }); }
    // does the tooltip cover the note at the top left / the status line at the bottom left?
    R.edges.stageNoteRect = await page.evaluate(() => { const s = document.getElementById('stage').getBoundingClientRect(); return [...document.querySelectorAll('.stage-note > span, #status')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left - s.left), Math.round(r.top - s.top), Math.round(r.width), Math.round(r.height)]; }); });
    await page.evaluate(() => { const f = window.__flow; f.camera.position.set(250, -330, 205); f.controls.update(); }); await frames(25);
    // (e) not while dragging
    const t0 = targets[2] || targets[0];
    const before = await hoverAt(t0.x, t0.y);
    const cam0 = await page.evaluate(() => window.__flow.camera.position.toArray());
    await page.mouse.down(); await frames(2); const afterDown = await tipState();
    const during = [];
    for (let i = 1; i <= 8; i++) { await page.mouse.move(box.x + t0.x + i * 15, box.y + t0.y + i * 4); await frames(2); during.push((await tipState()).hidden); }
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'hover_1280_light_dragging.png') });
    await page.mouse.up(); await frames(30);
    const cam1 = await page.evaluate(() => window.__flow.camera.position.toArray());
    R.drag = { tipBefore: before.hidden ? null : before.text, tipHiddenAfterPress: afterDown.hidden, tipHiddenDuringDrag: during, cameraBefore: cam0.map(v => +v.toFixed(1)), cameraAfter: cam1.map(v => +v.toFixed(1)) };
    R.drag.azimuthChange_deg = +((Math.atan2(cam1[0], -cam1[1]) - Math.atan2(cam0[0], -cam0[1])) * 180 / Math.PI).toFixed(1);
    R.drag.distance = [Math.hypot(cam0[0], cam0[1], cam0[2] + 28), Math.hypot(cam1[0], cam1[1], cam1[2] + 28)].map(v => +v.toFixed(1));
    await page.evaluate(() => { const f = window.__flow; f.camera.position.set(250, -330, 205); f.controls.update(); }); await frames(25);
    // (f) room view and hidden band: no tooltip
    await page.click('#viewRoom'); await frames(3); R.roomHover = []; for (const t of targets.slice(0, 4)) R.roomHover.push((await hoverAt(t.x + 1, t.y + 1)).hidden);
    await page.click('#viewBlade'); await frames(3);
    await page.click('#bandHub'); await frames(3); R.hiddenBandHover = []; for (const t of targets) R.hiddenBandHover.push({ band: t.band, tip: (await hoverAt(t.x + 1, t.y + 1)).hidden ? null : 'shown' });
    await page.click('#bandAll'); await frames(3);
    // tooltip stays when the pointer leaves the stage?
    await hoverAt(targets[0].x, targets[0].y); await page.mouse.move(box.x - 20, box.y + 100); await frames(2); R.afterLeave = (await tipState()).hidden;
    // (g) wheel: zoom, and does the page scroll?
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    const d0 = await page.evaluate(() => ({ d: window.__flow.camera.position.distanceTo(window.__flow.controls.target), sy: window.scrollY }));
    await page.mouse.wheel(0, -300); await frames(30);
    const d1 = await page.evaluate(() => ({ d: window.__flow.camera.position.distanceTo(window.__flow.controls.target), sy: window.scrollY }));
    await page.mouse.wheel(0, 900); await frames(30);
    const d2 = await page.evaluate(() => ({ d: window.__flow.camera.position.distanceTo(window.__flow.controls.target), sy: window.scrollY }));
    for (let i = 0; i < 30; i++) await page.mouse.wheel(0, 400); await frames(30);
    const d3 = await page.evaluate(() => ({ d: window.__flow.camera.position.distanceTo(window.__flow.controls.target), sy: window.scrollY }));
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'zoom_1280_light_farthest.png') });
    for (let i = 0; i < 40; i++) await page.mouse.wheel(0, -400); await frames(30);
    const d4 = await page.evaluate(() => ({ d: window.__flow.camera.position.distanceTo(window.__flow.controls.target), sy: window.scrollY }));
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'zoom_1280_light_nearest.png') });
    await page.mouse.move(box.x + box.width / 2, box.y - 60); await page.mouse.wheel(0, 300); await frames(10);
    const d5 = await page.evaluate(() => ({ sy: window.scrollY }));
    R.wheel = { start: d0, afterWheelUp: d1, afterWheelDown: d2, farthest: d3, nearest: d4, wheelOverTheHeadingScrollsPageTo: d5.sy };
    // right-button drag pans (moves the target)?  keyboard?
    await page.evaluate(() => { window.scrollTo(0, 0); const f = window.__flow; f.camera.position.set(250, -330, 205); f.controls.target.set(0, 0, -28); f.controls.update(); }); await frames(25);
    await page.mouse.move(box.x + 400, box.y + 300); await page.mouse.down({ button: 'right' }); await page.mouse.move(box.x + 500, box.y + 340, { steps: 4 }); await page.mouse.up({ button: 'right' }); await frames(30);
    R.rightDragPan = await page.evaluate(() => window.__flow.controls.target.toArray().map(v => +v.toFixed(1)));
    R.desktopErrors = log.errors;
    await ctx.close();
  }
  // =============== touch device, 390 x 844 ===============
  {
    const { page, ctx, log } = await open(browser, port, { w: 390, h: 844, scheme: 'light', file: 'local_x.html', ctx: { hasTouch: true, isMobile: true, deviceScaleFactor: 2, userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' } });
    const frames = async n => { for (let i = 0; i < n; i++) await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); };
    const cdp = await ctx.newCDPSession(page);
    const box = await page.locator('#stage').boundingBox();
    const cam = () => page.evaluate(() => { const f = window.__flow, p = f.camera.position; return { az: Math.atan2(p.x, -p.y) * 180 / Math.PI, polar: Math.acos((p.z - f.controls.target.z) / p.distanceTo(f.controls.target)) * 180 / Math.PI, dist: p.distanceTo(f.controls.target), scrollY: window.scrollY, vvScale: window.visualViewport.scale }; });
    const swipe = async (x0, y0, x1, y1, n = 10) => {
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x0, y: y0, id: 1 }] });
      for (let i = 1; i <= n; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x0 + (x1 - x0) * i / n, y: y0 + (y1 - y0) * i / n, id: 1 }] }); await page.waitForTimeout(16); }
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await frames(30);
    };
    R.touch = { stage: box, canvas: await page.evaluate(() => { const c = document.querySelector('#stage canvas'); return [c.width, c.height, window.devicePixelRatio]; }), touchAction: await page.evaluate(() => getComputedStyle(document.getElementById('stage')).touchAction) };
    const c0 = await cam();
    await swipe(box.x + 250, box.y + 200, box.x + 110, box.y + 200);            // sideways drag on the stage
    const c1 = await cam();
    await swipe(box.x + 180, box.y + 320, box.x + 180, box.y + 120);            // upward drag on the stage (would scroll the page)
    const c2 = await cam();
    await page.locator('#stage').screenshot({ path: path.join(OUT, 'touch_390_after_drags.png') });
    R.touch.start = c0; R.touch.afterSidewaysDrag = c1; R.touch.afterUpwardDragOnStage = c2;
    // the same upward drag on the heading above the stage must scroll the page (shows that the emulated gesture scrolls at all)
    await swipe(200, 180, 200, 60); const c3 = await cam(); R.touch.afterUpwardDragOnHeading = c3;
    await page.evaluate(() => window.scrollTo(0, 0)); await frames(5);
    // two-finger pinch on the stage: zoom of the model, not of the page
    const b2 = await page.locator('#stage').boundingBox();
    const cx = b2.x + b2.width / 2, cy = b2.y + b2.height / 2;
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: cx - 30, y: cy, id: 1 }, { x: cx + 30, y: cy, id: 2 }] });
    for (let i = 1; i <= 10; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: cx - 30 - i * 8, y: cy, id: 1 }, { x: cx + 30 + i * 8, y: cy, id: 2 }] }); await page.waitForTimeout(16); }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await frames(30);
    R.touch.afterPinchOut = await cam();
    // tap on a line: is there any tooltip on touch?
    await page.evaluate(() => { const f = window.__flow; f.camera.position.set(250, -330, 205); f.controls.update(); }); await frames(25);
    const tp = await page.evaluate(() => { const F = window.__flow, X = F.X, THREE = window.THREE, cv = document.querySelector('#stage canvas'), v = new THREE.Vector3(); const L = X.lines[X.lines.length - 1], a = (L.a0 + L.a1) >> 1; v.set(L.P[a * 3], L.P[a * 3 + 1], L.P[a * 3 + 2]).project(F.camera); return [(v.x + 1) / 2 * cv.clientWidth, (1 - v.y) / 2 * cv.clientHeight]; });
    await page.touchscreen.tap(b2.x + tp[0], b2.y + tp[1]); await frames(4);
    R.touch.tooltipAfterTap = await page.evaluate(() => { const t = document.getElementById('tip'); return t.hidden ? null : t.innerText; });
    R.touch.errors = log.errors;
    await ctx.close();
  }
  fs.writeFileSync(RES('results_t4_hover_drag.json'), JSON.stringify(R, null, 1));
  console.log(JSON.stringify(R, null, 1));
  await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

// Checks 2 and 3: every control, the legends, hidden groups, pause. Uses the instrumented copy (/local_x.html) so that scene
// state can be read next to the pixels. Usage: node t2_controls.js [width] [height] [scheme]
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
const W = +(process.argv[2] || 1280), H = +(process.argv[3] || 900), SCHEME = process.argv[4] || 'light';
const tag = `${W}_${SCHEME}`;
const inPage = () => {
  const F = window.__flow, X = F.X, THREE = window.THREE;
  const grab = () => { const c = document.querySelector('#stage canvas'), d = document.createElement('canvas'); d.width = c.width; d.height = c.height; const g = d.getContext('2d'); g.drawImage(c, 0, 0); return g.getImageData(0, 0, c.width, c.height); };
  const bg = X.BG.map(v => Math.round(v * 255));
  window.T = {
    snaps: {},
    grab,
    snap(name) {
      const im = grab(), d = im.data, n = im.width * im.height, mask = new Uint8Array(n);
      let blue = 0, orange = 0, red = 0, grey = 0, back = 0, other = 0;
      for (let i = 0; i < n; i++) {
        const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2];
        if (Math.abs(r - bg[0]) < 7 && Math.abs(g - bg[1]) < 7 && Math.abs(b - bg[2]) < 7) { back++; continue; }
        if (r - b > 90 && r - g > 50) { orange++; mask[i] = 2; }
        else if (r - g > 55 && Math.abs(g - b) < 45) { red++; mask[i] = 3; }
        else if (b - r > 38) { blue++; mask[i] = 1; }
        else if (Math.abs(r - g) < 14 && Math.abs(g - b) < 20) grey++;
        else other++;
      }
      this.snaps[name] = { im, mask, w: im.width, h: im.height };
      return { blue, orange, red, grey, back, other, n };
    },
    diff(a, b) { const A = this.snaps[a].im.data, B = this.snaps[b].im.data; let c = 0; for (let i = 0; i < A.length; i += 4) if (Math.abs(A[i] - B[i]) > 2 || Math.abs(A[i + 1] - B[i + 1]) > 2 || Math.abs(A[i + 2] - B[i + 2]) > 2) c++; return c; },
    maskCmp(all, parts) {      // line pixels: union of the parts against the whole
      const A = this.snaps[all].mask, P = parts.map(p => this.snaps[p].mask); let nA = 0, nU = 0, onlyU = 0, onlyA = 0; const each = parts.map(() => 0);
      for (let i = 0; i < A.length; i++) { const a = A[i] === 1 || A[i] === 2; let u = false; P.forEach((m, k) => { if (m[i] === 1 || m[i] === 2) { u = true; each[k]++; } }); if (a) nA++; if (u) nU++; if (u && !a) onlyU++; if (a && !u) onlyA++; }
      return { all: nA, union: nU, inUnionNotAll: onlyU, inAllNotUnion: onlyA, each };
    },
    // project the drawn window of the lines of one band to the screen and count line-coloured pixels there in a snapshot
    bandPixels(band, snapName) {
      const S = this.snaps[snapName], v = new THREE.Vector3(); let n = 0, hit = 0;
      X.lines.forEach(L => { if (L.band !== band) return; for (let a = L.a0; a <= L.a1; a += 2) {
        v.set(L.P[a * 3], L.P[a * 3 + 1], L.P[a * 3 + 2]).project(F.camera); if (Math.abs(v.x) > 0.98 || Math.abs(v.y) > 0.98 || v.z > 1) continue;
        const px = Math.round((v.x + 1) / 2 * S.w), py = Math.round((1 - v.y) / 2 * S.h), m = S.mask[py * S.w + px]; n++; if (m === 1 || m === 2) hit++; } });
      return { pts: n, onLineColour: hit };
    },
    info() {
      const q = id => document.getElementById(id), st = F.state, cs = el => getComputedStyle(el);
      const live = { hub: 0, mid: 0, tip: 0 }, headsOn = { hub: 0, mid: 0, tip: 0 }, per = X.TAIL * 6;
      X.streaks.forEach((s, i) => { const L = X.lines[s.li]; let any = false; for (let t = 0; t < X.TAIL; t++) { const o = i * per + t * 6; if (X.sp[o] !== X.sp[o + 3] || X.sp[o + 1] !== X.sp[o + 4] || X.sp[o + 2] !== X.sp[o + 5]) { any = true; break; } } if (any) live[L.band]++; if (X.hp[i * 3 + 2] < 1e4) headsOn[L.band]++; });
      const vc = X.vcol; let plain = true, nBlue = 0, nRed = 0; for (let i = 0; i < vc.length; i += 3) { if (Math.abs(vc[i] - 0.74) > 1e-3 || Math.abs(vc[i + 1] - 0.77) > 1e-3 || Math.abs(vc[i + 2] - 0.80) > 1e-3) plain = false; if (vc[i + 2] - vc[i] > 0.1) nBlue++; if (vc[i] - vc[i + 2] > 0.1) nRed++; }
      const dr = X.lg.drawRange;
      return {
        state: JSON.parse(JSON.stringify(st)),
        pressed: [...document.querySelectorAll('button')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.id),
        play: { label: q('play').textContent, pressed: q('play').getAttribute('aria-pressed') },
        note: { title: q('viewTitle').textContent, sub: q('viewSub').textContent },
        legend: {
          speed: q('legendSpeed').hidden ? null : { title: q('legendTitle').textContent, min: q('legendSpeed').querySelector('.ramp span').textContent, max: q('rampMax').textContent, bar: cs(q('rampBar')).backgroundImage },
          dir: q('legendDir').hidden ? null : { title: q('legendDir').querySelector('.legend-title').textContent, items: [...q('legendDir').querySelectorAll('.swatches span')].map(s => s.textContent + ' = ' + cs(s.querySelector('i')).backgroundColor) },
          p: q('legendP').hidden ? null : { title: q('legendP').querySelector('.legend-title').textContent, ends: [...q('legendP').querySelectorAll('.ramp span:not(.bar)')].map(s => s.textContent), bar: cs(q('pBar')).backgroundImage },
        },
        scene: { linesVisible: X.lineObj.visible, drawRange: [dr.start, dr.count], bandSeg: JSON.parse(JSON.stringify(X.bandSeg)), wheelAngle: X.wheel.rotation.z, clock: X.getClock(), liveStreaks: live, heads: headsOn, meshPlain: plain, meshBlueVerts: nBlue, meshRedVerts: nRed, streakTotal: X.streaks.length },
        tipHidden: q('tip').hidden,
      };
    },
    // dominant drawn colours of line pixels (class 1 blue or 2 orange) in a snapshot: mean and the brightest
    lineColours(name, cls) { const S = this.snaps[name], d = S.im.data; let n = 0, s = [0, 0, 0], best = null, bv = -1; const hist = {};
      for (let i = 0; i < S.mask.length; i++) if (S.mask[i] === cls) { const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2]; n++; s[0] += r; s[1] += g; s[2] += b; const k = (r >> 3) + ',' + (g >> 3) + ',' + (b >> 3); hist[k] = (hist[k] || 0) + 1; const v = r + g + b; if (v > bv) { bv = v; best = [r, g, b]; } }
      const top = Object.entries(hist).sort((a, b) => b[1] - a[1]).slice(0, 3).map(e => e[0].split(',').map(x => x * 8 + 4).join(',') + ' x' + e[1]);
      return { n, mean: s.map(x => Math.round(x / Math.max(1, n))), brightest: best, commonest: top }; },
  };
};
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = { tag };
  const { page, ctx, log } = await open(browser, port, { w: W, h: H, scheme: SCHEME, file: 'local_x.html' });
  await page.evaluate(inPage);
  const stage = page.locator('#stage');
  const shot = n => stage.screenshot({ path: path.join(OUT, `ctl_${tag}_${n}.png`) });
  const info = () => page.evaluate(() => T.info());
  const snap = n => page.evaluate(n => T.snap(n), n);
  const frames = async n => { for (let i = 0; i < n; i++) await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); };
  const freeze = async c => { await page.evaluate(c => { window.__flow.setClock(c); }, c); await frames(2); };

  // ---- pause / play (default state, playing)
  R.initial = await info();
  await snap('playA'); const c0 = (await info()).scene.clock; await page.waitForTimeout(800); await snap('playB'); const c1 = (await info()).scene.clock;
  R.playing = { clockAdvance: c1 - c0, pixelsChanged: await page.evaluate(() => T.diff('playA', 'playB')), label: (await info()).play };
  await page.click('#play'); await page.waitForTimeout(600);
  await snap('pauseA'); const c2 = (await info()).scene.clock; await page.waitForTimeout(1000); await snap('pauseB'); const c3 = (await info()).scene.clock;
  R.paused = { clockAdvance: c3 - c2, pixelsChanged: await page.evaluate(() => T.diff('pauseA', 'pauseB')), label: (await info()).play };
  await page.click('#play'); await page.waitForTimeout(500); const c4 = (await info()).scene.clock;
  R.resumed = { clockAdvance: c4 - c3, label: (await info()).play };
  await page.click('#play');                      // stay paused from here on, at a fixed time
  await freeze(100);
  R.default = { info: await info(), px: await snap('default') }; await shot('01_default_blade_speed');
  R.default.colours = await page.evaluate(() => T.lineColours('default', 1));

  // ---- point of view
  await page.click('#viewRoom'); await freeze(100);
  R.room = { info: await info(), px: await snap('room') }; await shot('02_room_speed');
  R.room.colours = await page.evaluate(() => T.lineColours('room', 1));
  R.room.pixelsChangedVsBlade = await page.evaluate(() => T.diff('default', 'room'));
  // rotation while playing: rate, and the sense as seen on the screen from the default camera
  await page.click('#play');
  const rot = await page.evaluate(async () => {
    const X = window.__flow.X, cam = window.__flow.camera, THREE = window.THREE;
    const scr = () => { const p = new THREE.Vector3(100, 0, -18).applyMatrix4(X.wheel.matrixWorld).project(cam), c = new THREE.Vector3(0, 0, -18).project(cam); return [p.x - c.x, p.y - c.y]; };
    const t0 = performance.now(), a0 = X.wheel.rotation.z, k0 = X.getClock(), s0 = scr();
    await new Promise(r => setTimeout(r, 300)); await new Promise(r => requestAnimationFrame(r)); const s1 = scr(), aMid = X.wheel.rotation.z;
    await new Promise(r => setTimeout(r, 1700)); await new Promise(r => requestAnimationFrame(r));
    const t1 = performance.now(), a1 = X.wheel.rotation.z, k1 = X.getClock();
    return { seconds: (t1 - t0) / 1000, radPerSec: (a1 - a0) / ((t1 - t0) / 1000), stepsPerSec: (k1 - k0) / ((t1 - t0) / 1000), screenCross: s0[0] * s1[1] - s0[1] * s1[0], dAngleFirst: aMid - a0, camPos: cam.position.toArray(), camUp: cam.up.toArray() };
  });
  R.room.rotation = rot;
  await snap('roomPlayA'); await page.waitForTimeout(500); await snap('roomPlayB');
  R.room.pixelsChangedWhilePlaying = await page.evaluate(() => T.diff('roomPlayA', 'roomPlayB'));
  await page.click('#play'); await page.waitForTimeout(500);
  await snap('roomPauseA'); const ra = (await info()).scene.wheelAngle; await page.waitForTimeout(800); await snap('roomPauseB'); const rb = (await info()).scene.wheelAngle;
  R.room.paused = { wheelAngleChange: rb - ra, pixelsChanged: await page.evaluate(() => T.diff('roomPauseA', 'roomPauseB')) };
  await freeze(100);
  await page.click('#colDir'); await freeze(100);
  R.roomDir = { info: await info(), px: await snap('roomDir') }; await shot('03_room_dir');
  await page.click('#colSpeed'); await page.click('#viewBlade'); await freeze(100);
  R.backToDefault = { pixelsChangedVsDefault: await page.evaluate(() => { T.snap('default2'); return T.diff('default', 'default2'); }) };

  // ---- colouring
  await page.click('#colDir'); await freeze(100);
  R.dir = { info: await info(), px: await snap('dir') }; await shot('04_blade_dir');
  R.dir.blue = await page.evaluate(() => T.lineColours('dir', 1)); R.dir.orange = await page.evaluate(() => T.lineColours('dir', 2));

  // ---- bands (in the two-colour state so that line pixels are easy to tell from the wheel)
  R.bands = {};
  for (const [id, b] of [['bandHub', 'hub'], ['bandMid', 'mid'], ['bandTip', 'tip'], ['bandAll', 'all']]) {
    await page.click('#' + id); await freeze(100);
    R.bands[b] = { info: await info(), px: await snap('band_' + b) }; await shot('05_band_' + b + '_dir');
  }
  R.bands.maskCheck = await page.evaluate(() => T.maskCmp('band_all', ['band_hub', 'band_mid', 'band_tip']));
  R.bands.projected = await page.evaluate(() => { const o = {}; ['hub', 'mid', 'tip'].forEach(shown => { o['showing_' + shown] = {}; ['hub', 'mid', 'tip'].forEach(b => { o['showing_' + shown]['points_of_' + b] = T.bandPixels(b, 'band_' + shown); }); }); o.showing_all = {}; ['hub', 'mid', 'tip'].forEach(b => { o.showing_all['points_of_' + b] = T.bandPixels(b, 'band_all'); }); return o; });
  // the same four in the speed colouring, for the screenshots
  await page.click('#colSpeed');
  for (const [id, b] of [['bandHub', 'hub'], ['bandMid', 'mid'], ['bandTip', 'tip']]) { await page.click('#' + id); await freeze(100); await shot('06_band_' + b + '_speed'); R.bands[b].legendSpeed = (await info()).legend; }
  // bands in the room view (streaks only)
  await page.click('#viewRoom');
  R.bandsRoom = {};
  for (const [id, b] of [['bandHub', 'hub'], ['bandMid', 'mid'], ['bandTip', 'tip'], ['bandAll', 'all']]) { await page.click('#' + id); await freeze(100); const i = await info(); R.bandsRoom[b] = { live: i.scene.liveStreaks, heads: i.scene.heads, linesVisible: i.scene.linesVisible }; if (b !== 'all') await shot('07_room_band_' + b); }
  await page.click('#viewBlade'); await freeze(100);

  // ---- blade surface
  await page.click('#surfP'); await freeze(100);
  R.surfP = { info: await info(), px: await snap('surfP') }; await shot('08_pressure_speed');
  await page.click('#colDir'); await freeze(100);
  R.surfPDir = { info: await info(), px: await snap('surfPDir') }; await shot('09_pressure_dir');
  // look at the wheel from below (outlet side) with the pressure surface
  await page.evaluate(() => { const f = window.__flow; f.camera.position.set(250, -330, -260); f.controls.update(); }); await frames(20);
  R.surfPBelow = { px: await snap('surfPBelow') }; await shot('10_pressure_from_below');
  await page.evaluate(() => { const f = window.__flow; f.camera.position.set(250, -330, 205); f.controls.update(); }); await frames(20);
  await page.click('#bandTip'); await freeze(100); await shot('11_pressure_dir_tip');
  await page.click('#bandAll'); await page.click('#surfPlain'); await page.click('#colSpeed'); await freeze(100);
  R.surfPlainAgain = { info: await info(), px: await snap('plainAgain'), pixelsChangedVsDefault: await page.evaluate(() => T.diff('default', 'plainAgain')) };

  R.errors = log.errors; R.failed = log.failed;
  fs.writeFileSync(RES(`results_t2_controls_${tag}.json`), JSON.stringify(R, null, 1));
  console.log(JSON.stringify(R, null, 1));
  await ctx.close(); await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

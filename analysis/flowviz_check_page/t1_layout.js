// Check 1: console errors, failed requests, horizontal scroll, clipped or overlapping text, at 3 widths x 2 colour schemes.
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
const SIZES = [[1280, 900], [820, 1100], [390, 844]];
const audit = () => {
  const de = document.documentElement, vw = de.clientWidth;
  const out = { vw, scrollW: de.scrollWidth, bodyScrollW: document.body.scrollWidth, overflowX: de.scrollWidth - de.clientWidth, offscreen: [], clipped: [], overlaps: [], scrollers: [], small: [] };
  const vis = el => { const s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden') return false; for (let p = el; p; p = p.parentElement) if (p.hidden) return false; return true; };
  // text nodes -> rects
  const items = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) {
    const n = tw.currentNode, el = n.parentElement;
    if (!n.textContent.trim() || !el || ['SCRIPT', 'STYLE', 'TITLE'].includes(el.tagName) || !vis(el)) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const rects = [...r.getClientRects()].filter(q => q.width > 0.5 && q.height > 0.5);
    if (!rects.length) continue;
    const sy = window.scrollY, sx = window.scrollX;
    items.push({ el, text: n.textContent.trim().slice(0, 50), rects: rects.map(q => ({ l: q.left + sx, r: q.right + sx, t: q.top + sy, b: q.bottom + sy })) });
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 11.5) out.small.push({ text: n.textContent.trim().slice(0, 40), px: fs });
  }
  const desc = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ').join('.') : '');
  for (const it of items) {
    for (const q of it.rects) {
      if (q.l < -0.5 || q.r > vw + 0.5) { out.offscreen.push({ el: desc(it.el), text: it.text, l: Math.round(q.l), r: Math.round(q.r) }); break; }
    }
    // clipped by an ancestor that hides or scrolls its overflow
    for (let p = it.el; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (/(hidden|clip|auto|scroll)/.test(s.overflowX + s.overflowY)) {
        const pr = p.getBoundingClientRect(), sy = window.scrollY, sx = window.scrollX;
        const bad = it.rects.some(q => q.l < pr.left + sx - 1 || q.r > pr.right + sx + 1 || q.t < pr.top + sy - 1 || q.b > pr.bottom + sy + 1);
        if (bad) { out.clipped.push({ el: desc(it.el), text: it.text, by: desc(p) }); break; }
      }
    }
  }
  // overlaps between text of different elements
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const a = items[i], b = items[j];
    if (a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el)) continue;
    let hit = false;
    for (const p of a.rects) { for (const q of b.rects) { const w = Math.min(p.r, q.r) - Math.max(p.l, q.l), h = Math.min(p.b, q.b) - Math.max(p.t, q.t); if (w > 1.5 && h > 2.5) { hit = true; break; } } if (hit) break; }
    if (hit) out.overlaps.push({ a: desc(a.el) + ' "' + a.text + '"', b: desc(b.el) + ' "' + b.text + '"' });
  }
  // boxes that scroll sideways inside the page
  document.querySelectorAll('*').forEach(el => { if (vis(el) && el.scrollWidth > el.clientWidth + 1 && /(auto|scroll)/.test(getComputedStyle(el).overflowX)) out.scrollers.push({ el: desc(el), scrollW: el.scrollWidth, clientW: el.clientWidth }); });
  const st = document.getElementById('stage').getBoundingClientRect();
  out.stage = { w: Math.round(st.width), h: Math.round(st.height), top: Math.round(st.top + window.scrollY) };
  const cv = document.querySelector('#stage canvas'); out.canvas = cv ? { w: cv.width, h: cv.height, cssW: cv.clientWidth, cssH: cv.clientHeight } : null;
  out.posterHidden = document.getElementById('poster').hidden;
  out.docH = de.scrollHeight;
  out.fontsBody = getComputedStyle(document.body).fontFamily.split(',')[0];
  out.cutImg = (() => { const im = document.querySelector('.cut img'); return { src: im.currentSrc.split('/').pop(), natW: im.naturalWidth, natH: im.naturalHeight, w: Math.round(im.getBoundingClientRect().width), h: Math.round(im.getBoundingClientRect().height) }; })();
  out.buttons = [...document.querySelectorAll('button')].map(b => { const r = b.getBoundingClientRect(); return { id: b.id, w: Math.round(r.width), h: Math.round(r.height) }; });
  return out;
};
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), res = {};
  for (const [w, h] of SIZES) for (const scheme of ['light', 'dark']) {
    const key = `${w}_${scheme}`;
    const { page, ctx, log } = await open(browser, port, { w, h, scheme });
    // let the lazy image load: scroll to the bottom and back
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight)); await page.waitForTimeout(600);
    await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(300);
    await page.evaluate(() => document.fonts.ready);
    const a = await page.evaluate(audit);
    a.errors = log.errors; a.failed = log.failed; a.warnings = log.console.filter(c => c.startsWith('warning')).length;
    a.nonWarnConsole = log.console.filter(c => !c.startsWith('warning'));
    a.scrollXAfterTry = await page.evaluate(() => { window.scrollTo(500, 0); const x = window.scrollX; window.scrollTo(0, 0); return x; });
    res[key] = a;
    await page.screenshot({ path: path.join(OUT, `full_${key}.png`), fullPage: true });
    await page.locator('#stage').screenshot({ path: path.join(OUT, `stage_default_${key}.png`) });
    await ctx.close();
    console.log(key, 'overflowX', a.overflowX, 'scrollX', a.scrollXAfterTry, 'errors', a.errors.length, 'failed', a.failed.length, 'offscreen', a.offscreen.length, 'clipped', a.clipped.length, 'overlaps', a.overlaps.length, 'scrollers', JSON.stringify(a.scrollers), 'stage', JSON.stringify(a.stage), 'canvas', JSON.stringify(a.canvas), 'img', JSON.stringify(a.cutImg));
    if (a.errors.length) console.log('  errors', a.errors);
    if (a.failed.length) console.log('  failed', a.failed);
    if (a.nonWarnConsole.length) console.log('  console', a.nonWarnConsole);
    if (a.offscreen.length) console.log('  offscreen', JSON.stringify(a.offscreen));
    if (a.clipped.length) console.log('  clipped', JSON.stringify(a.clipped));
    if (a.overlaps.length) console.log('  overlaps', JSON.stringify(a.overlaps));
  }
  fs.writeFileSync(RES('results_t1_layout.json'), JSON.stringify(res, null, 1));
  const k = Object.keys(res)[0]; console.log('small text (<11.5px) at', k, JSON.stringify(res[k].small.slice(0, 12)));
  console.log('buttons 390', JSON.stringify(res['390_light'].buttons));
  await browser.close(); srv.close();
})();

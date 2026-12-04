// Keyboard use, live resize, theme override, enlarged text.
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = {};
  { // keyboard
    const { page, ctx } = await open(browser, port, { w: 1280, h: 1100 });
    await page.focus('#viewBlade'); await page.keyboard.press('Tab');
    const f1 = await page.evaluate(() => document.activeElement.id);
    await page.keyboard.press('Enter'); await page.waitForTimeout(200);
    const s1 = await page.evaluate(() => ({ view: window.__flow.state.view, outline: getComputedStyle(document.activeElement).outlineStyle + ' ' + getComputedStyle(document.activeElement).outlineWidth + ' ' + getComputedStyle(document.activeElement).outlineColor, focusVisible: document.activeElement.matches(':focus-visible') }));
    const order = []; await page.focus('#viewBlade'); for (let i = 0; i < 12; i++) { order.push(await page.evaluate(() => document.activeElement.id || document.activeElement.tagName)); await page.keyboard.press('Tab'); }
    await page.focus('#play'); await page.keyboard.press('Space'); await page.waitForTimeout(150);
    R.keyboard = { afterTabFromFirst: f1, afterEnter: s1, tabOrder: order, spaceOnPlay: await page.evaluate(() => ({ playing: window.__flow.state.playing, label: document.getElementById('play').textContent })), canvasFocusable: await page.evaluate(() => document.querySelector('#stage canvas').tabIndex) };
    await page.locator('.controls').screenshot({ path: path.join(OUT, 'keyboard_focus_ring.png') });
    await ctx.close();
  }
  { // live resize
    const { page, ctx, log } = await open(browser, port, { w: 1280, h: 900 }); R.resize = [];
    for (const [w, h] of [[390, 844], [820, 1100], [1280, 900], [600, 400]]) {
      await page.setViewportSize({ width: w, height: h }); await page.waitForTimeout(700);
      R.resize.push(await page.evaluate(() => { const st = document.getElementById('stage'), c = st.querySelector('canvas'), de = document.documentElement; return { vw: innerWidth, stage: [st.clientWidth, st.clientHeight], canvasBuffer: [c.width, c.height], canvasCss: [c.clientWidth, c.clientHeight], aspect: +window.__flow.camera.aspect.toFixed(3), fov: window.__flow.camera.fov, overflowX: de.scrollWidth - de.clientWidth }; }));
      if (w === 600) await page.locator('#stage').screenshot({ path: path.join(OUT, 'resize_600.png') });
    }
    R.resizeErrors = log.errors; await ctx.close();
  }
  for (const [scheme, theme] of [['dark', 'light'], ['light', 'dark']]) { // host theme override
    const { page, ctx } = await open(browser, port, { w: 1280, h: 900, scheme, before: async p => { await p.addInitScript(t => { document.documentElement.setAttribute('data-theme', t); }, theme); } });
    R['system_' + scheme + '_dataTheme_' + theme] = await page.evaluate(() => ({ body: getComputedStyle(document.body).backgroundColor, paper: getComputedStyle(document.querySelector('.sheet')).backgroundColor, ink: getComputedStyle(document.body).color, stageBg: getComputedStyle(document.getElementById('stage')).backgroundColor, btnOn: getComputedStyle(document.getElementById('viewBlade')).backgroundColor }));
    await page.screenshot({ path: path.join(OUT, `theme_system_${scheme}_data_${theme}.png`) });
    await ctx.close();
  }
  for (const [w, h, pct] of [[1280, 900, 200], [390, 844, 150]]) { // enlarged text
    const { page, ctx } = await open(browser, port, { w, h });
    await page.evaluate(p => { document.documentElement.style.fontSize = p + '%'; }, pct); await page.waitForTimeout(700);
    R[`text_${pct}pct_at_${w}`] = await page.evaluate(() => { const de = document.documentElement; return { overflowX: de.scrollWidth - de.clientWidth, tablebox: [document.querySelector('.tablebox').scrollWidth, document.querySelector('.tablebox').clientWidth], stage: [document.getElementById('stage').clientWidth, document.getElementById('stage').clientHeight], noteH: document.querySelector('.stage-note').getBoundingClientRect().height }; });
    await page.screenshot({ path: path.join(OUT, `text_${pct}pct_at_${w}.png`), fullPage: true });
    await ctx.close();
  }
  fs.writeFileSync(RES('results_t7_misc.json'), JSON.stringify(R, null, 1)); console.log(JSON.stringify(R, null, 1));
  await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

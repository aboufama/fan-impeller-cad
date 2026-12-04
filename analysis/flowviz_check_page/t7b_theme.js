// Host theme override: data-theme on the root element must win over the system colour scheme.
const { serve, launch, open, OUT, RES, path, fs } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true), R = {};
  const read = () => ({ attr: document.documentElement.getAttribute('data-theme'), body: getComputedStyle(document.body).backgroundColor, paper: getComputedStyle(document.querySelector('.sheet')).backgroundColor, ink: getComputedStyle(document.body).color, stageCss: getComputedStyle(document.getElementById('stage')).backgroundColor, btnOn: getComputedStyle(document.getElementById('viewBlade')).backgroundColor,
    canvasCorner: (() => { const c = document.querySelector('#stage canvas'), d = document.createElement('canvas'); d.width = c.width; d.height = c.height; const g = d.getContext('2d'); g.drawImage(c, 0, 0); return [...g.getImageData(3, c.height - 3, 1, 1).data].slice(0, 3); })() });
  for (const [scheme, theme] of [['dark', 'light'], ['light', 'dark']]) {
    const { page, ctx } = await open(browser, port, { w: 1280, h: 900, scheme });
    const before = await page.evaluate(read);
    await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme); await page.waitForTimeout(600);
    R['system_' + scheme + '_then_dataTheme_' + theme] = { before, after: await page.evaluate(read) };
    await page.screenshot({ path: path.join(OUT, `theme_system_${scheme}_data_${theme}.png`) });
    await ctx.close();
  }
  fs.writeFileSync(RES('results_t7b_theme.json'), JSON.stringify(R, null, 1)); console.log(JSON.stringify(R, null, 1));
  await browser.close(); srv.close();
})().catch(e => { console.error('FAILED', e); process.exit(1); });

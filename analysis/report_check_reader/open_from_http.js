// The same page served by "python3 -m http.server" from analysis/flowviz/web
const { chromium } = require('/opt/node-tools/node_modules/playwright');
(async () => {
  const port = process.argv[2];
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const name of ['local.html', 'impeller-flow-view.html']) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 1200 } });
    const p = await ctx.newPage(); const errs = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 160)); });
    p.on('pageerror', e => errs.push('PAGEERROR ' + e.message.slice(0, 160)));
    await p.goto(`http://127.0.0.1:${port}/${name}`);
    const ready = await p.waitForFunction('window.__flowReady === true', null, { timeout: 40000 }).then(() => true).catch(() => false);
    const status = await p.locator('#status').innerText().catch(() => '(none)');
    console.log(JSON.stringify({ name, ready, status, errs }));
    await ctx.close();
  }
  await browser.close();
})();

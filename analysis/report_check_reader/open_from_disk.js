// Does the flow-view page show the 3D view when it is opened straight from disk (file://)?
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const name of ['impeller-flow-view.html', 'local.html']) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 1200 } });
    const p = await ctx.newPage(); const errs = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 160)); });
    p.on('pageerror', e => errs.push('PAGEERROR ' + e.message.slice(0, 160)));
    await p.goto('file://' + path.resolve(__dirname, '..', 'flowviz', 'web', name));
    const ready = await p.waitForFunction('window.__flowReady === true', null, { timeout: 15000 }).then(() => true).catch(() => false);
    const status = await p.locator('#status').innerText().catch(() => '(none)');
    const three = await p.evaluate('typeof THREE');
    console.log(JSON.stringify({ name, ready, status, three, errs }));
    await ctx.close();
  }
  await browser.close();
})();

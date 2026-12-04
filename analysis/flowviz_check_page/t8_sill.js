// Legend area at phone width with two legends showing, and the room-view note.
const { serve, launch, open, OUT, path } = require('./lib');
(async () => {
  const srv = await serve(), port = srv.address().port, browser = await launch(true);
  const { page } = await open(browser, port, { w: 390, h: 844, scheme: 'light' });
  await page.click('#play'); await page.click('#viewRoom'); await page.click('#colDir'); await page.click('#surfP'); await page.waitForTimeout(500);
  await page.evaluate(() => window.scrollTo(0, 0));
  const r = await page.evaluate(() => { const a = document.getElementById('stage').getBoundingClientRect(), b = document.querySelector('.controls').getBoundingClientRect(); return { y: a.top + scrollY - 6, h: b.bottom - a.top + 12, note: document.querySelector('.stage-note').getBoundingClientRect().height, sill: document.querySelector('.sill').getBoundingClientRect().height }; });
  console.log(JSON.stringify(r));
  await page.screenshot({ path: path.join(OUT, 'phone_room_dir_pressure.png'), fullPage: true, clip: { x: 0, y: r.y, width: 390, height: r.h } });
  await browser.close(); srv.close();
})();

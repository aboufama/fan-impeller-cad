// deliverables/AIRFLOW_onepage.html -> deliverables/AIRFLOW_onepage.pdf (one Letter page; the page's own print rules set the size)
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const root = path.resolve(__dirname, '..', '..');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 816, height: 1056 } });
  await page.goto('file://' + path.join(root, 'deliverables', 'AIRFLOW_onepage.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: path.join(root, 'deliverables', 'AIRFLOW_onepage.pdf'), preferCSSPageSize: true, printBackground: true });
  await browser.close();
  console.log('wrote deliverables/AIRFLOW_onepage.pdf');
})();

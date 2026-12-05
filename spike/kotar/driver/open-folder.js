const { open, shot, BASE, log } = require('./common');
const L = require('./link');
(async () => {
  const { ctx, page } = await open({ initScript: L.pickerStub });
  await page.goto(BASE + 'LICENSE.txt');
  await L.seed(page, L.repoFiles());
  await page.goto(BASE);
  await page.waitForTimeout(20000);
  log('requests.log', `${new Date().toISOString()} MARK open-folder`);
  await page.getByText('demo', { exact: true }).first().click();
  await page.waitForTimeout(800);
  await page.getByText(/^All workspaces/).click();
  await page.waitForTimeout(1500);
  await page.getByText(/^Open existing folder/).first().click();
  await page.waitForTimeout(5000);
  console.log(await shot(page, 'open-folder'));
  await ctx.close();
})();

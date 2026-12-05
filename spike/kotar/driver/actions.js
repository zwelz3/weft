const inDiag = h => h.path.includes('nd-');
module.exports = {
  async 'add-part'(page, D) {
    await D.clickText(page, 'Skid', { filter: inDiag });
    await page.waitForTimeout(800);
    await page.getByRole('button', { name: /^New part/ }).click();
    await page.waitForTimeout(1500);
    await page.keyboard.press('Control+A');
    await page.keyboard.type('valve : Valve');
    await page.keyboard.press('Enter');
  },
  async 'rename'(page, D) {
    await D.clickText(page, 'Pump', { filter: inDiag });
    await page.waitForTimeout(800);
    await page.keyboard.press('F2');
    await page.waitForTimeout(1200);
    await page.keyboard.press('Control+A');
    await page.keyboard.type('CentrifugalPump');
    await page.keyboard.press('Enter');
  },
  async 'move'(page, D, C) {
    const from = (await D.find(page, 'BootLoader')).filter(inDiag)[0];
    const to = await D.emptyPointIn(page, 'Interfaces');
    await D.drag(page, from, to);
    await page.mouse.up();
    await page.waitForTimeout(1500);
    await C.shot(page, 'e-move-0b-confirm');
    await page.getByRole('button', { name: 'Move', exact: true }).click();
  },
  async 'satisfy'(page, D, C) {
    if (!(await D.find(page, 'PlantRequirements')).some(inDiag)) {
      await page.getByRole('button', { name: 'packages to render' }).click();
      await page.waitForTimeout(1000);
      await page.getByText('PlantRequirements', { exact: true }).first().click();
      await page.waitForTimeout(3000);
    }
    await page.getByRole('button', { name: 'Fit the drawing in the view' }).click();
    await page.waitForTimeout(1500);
    await D.clickText(page, 'transferRate', { filter: inDiag });
    await page.waitForTimeout(1200);
    const handle = await page.evaluate(() => { const e = document.querySelector('.nd-connect-handle'); const r = e.getBoundingClientRect(); return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; });
    const target = (await D.find(page, 'pump1')).filter(inDiag)[0];
    await D.drag(page, handle, target);
    await page.mouse.up();
    await page.waitForTimeout(1500);
    await C.shot(page, 'e-satisfy-0b-menu');
    await page.getByRole('button', { name: 'satisfy', exact: true }).click();
  },
};

// Проверяет исходную и исправленную страницу из статической копии сайта.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
(async()=>{
  const browser = await chromium.launch({headless:true});
  try {
    const page = await browser.newPage({viewport:{width:980,height:740}});
    const file = path.resolve(process.env.DS_SITE || 'site', 'ch09/04-transform.html');
    await page.goto(pathToFileURL(file).href+'#масштаб-тоже-матрица');
    const card = page.locator('.predict[data-q="q1"]');
    await card.locator('.popt').first().waitFor({timeout:8000});
    const why = card.locator('p').filter({hasText:/два столбца|Почему/});
    assert.equal(await why.count(),1);
    console.log("Пояснение доступно до выбора",await why.isVisible());
    assert.equal(await why.isVisible(),process.argv.includes('--before'));
    if(process.env.SHOTS)await card.screenshot({path:path.join(process.env.SHOTS,'predict.png')});
    await card.locator('.popt').first().click();
    assert(await why.isVisible());
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

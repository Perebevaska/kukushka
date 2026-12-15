// Проверяем экспорт и импорт через элементы сайта в двух изолированных профилях.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
module.exports=async (browser,origin)=>{
  const fixture={v:2};
  for(let n=3;n<=15;n++){
    const id='ch'+String(n).padStart(2,'0');
    const old=JSON.parse(fs.readFileSync(path.join(__dirname,'..',id,'profile.json'),'utf8'));
    for(const field of ['tasks','notes','quiz','exam'])Object.assign(fixture[field]??={},old[field]);
    fixture.last=old.last;
    fixture.t=old.t;
  }
  const page=await browser.newPage({serviceWorkers:'block'});
  await page.goto(origin+'/index.html');
  await page.evaluate(f=>localStorage.setItem('dsc.v2.state',JSON.stringify(f)),fixture);
  await page.reload();
  const [backup]=await Promise.all([page.waitForEvent('download'),page.locator('#export-btn').click()]);
  const imported=await browser.newPage({serviceWorkers:'block'});
  await imported.goto(origin+'/index.html');
  const reload=imported.waitForEvent('load',{timeout:8000});
  await imported.locator('#import-file').setInputFiles({name:'saved.json',mimeType:'application/json',buffer:fs.readFileSync(await backup.path())});
  await reload;
  const result=await imported.evaluate(()=>JSON.parse(localStorage.getItem('dsc.v2.state')));
  for(const field of ['tasks','notes','quiz','exam','last']) assert.deepEqual(result[field],fixture[field],field);
  const target=fixture.last.lesson+'.html#'+fixture.last.anchor;
  const resume=imported.locator('#resume-link');
  assert.equal(await resume.getAttribute('href'),target);
  await resume.click();
  await imported.locator('#'+fixture.last.anchor+' .CodeMirror').first().waitFor({state:'attached',timeout:10000});
  console.log('Export + import ch03–15',Object.keys(result.tasks).length,'tasks, resume',target);
  await page.close();
  await imported.close();
};

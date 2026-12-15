// Из корня проекта с установленными Playwright и локальным Chromium Headless Shell. Доступ только к статическим файлам site/.
const {chromium} = require('playwright');
const http = require('node:http'), fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const base = path.resolve(process.env.DS_SITE||'site');
const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript',
  '.css':'text/css','.json':'application/json','.wasm':'application/wasm','.svg':'image/svg+xml'};
const server = http.createServer((req,res) => {
  const f = path.resolve(base, '.' + new URL(req.url,'http://localhost').pathname);
  if (!f.startsWith(base+'/') || !fs.existsSync(f) || !fs.statSync(f).isFile()) {
    res.writeHead(404); res.end(); return;
  }
  res.setHeader('content-type',types[path.extname(f)] || 'application/octet-stream');
  fs.createReadStream(f).pipe(res);
});
server.listen(0,'127.0.0.1',async () => {
  let browser;
  try {
    browser = await chromium.launch({headless:true});
    console.log('Chromium Headless Shell',browser.version());
    const origin='http://127.0.0.1:'+server.address().port;
    await require("./profile.cjs")(browser,origin);
    for(const core of [true,false]){
      const context=await browser.newContext({serviceWorkers:'block'});
      await context.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
      const page=await context.newPage();
      const errors=[];
      page.on('pageerror',e=>errors.push([page.url(),String(e)]));
      page.setDefaultTimeout(7500);
      async function visit(file){
        const res=await page.goto(origin+'/'+file);
        assert.equal(res.status(),200,file);
        await page.locator('main').waitFor();
      }
      async function check(selector,target){
        const el=page.locator(selector+':visible');
        assert.equal(await el.count(),1,page.url()+' '+selector);
        const link=new URL(await el.getAttribute('href'),page.url());
        assert.equal(link.origin+link.pathname,origin+'/'+target,page.url()+' '+selector);
      }
      await visit('ch01/index.html');
      const toggle=page.locator('[data-core-only]').first();
      if(!(await toggle.isVisible()))await page.locator('.lnav .lnav-switch').click();
      await toggle.setChecked(core);
      const chapters=(await page.evaluate(()=>window.DSC_COURSE)).filter(c=>!core||c.n<=8||c.n===15);
      let lessons=0,exams=0,questions=0;
      for(const [i,c] of chapters.entries()){
        const index=c.id+'/index.html';
        const seq=[index];
        for(const row of c.lessons.filter(r=>!core||r.core)){
          seq.push(row.url);
          lessons++;
          for(const exam of c.exams.filter(e=>e.after===row.id)){
            seq.push(exam.url);
            exams++;
          }
        }
        seq.push(c.test.url);
        for(const [j,file] of seq.entries()){
          const test=file===c.test.url;
          await visit(file+(j&&!test?'#recap':''));
          if(j)await check('nav.pager a.prev',seq[j-1]);
          if(!test){
            await check('nav.pager a.next',seq[j+1]);
            continue;
          }
          const summary=page.locator('.test-questions summary');
          if(await summary.count())await summary.click();
          const ids=await page.locator('.quiz-c:visible').evaluateAll(nodes=>nodes.map(q=>q.dataset.q));
          const expected=core&&c.test.coreQuestions?c.test.coreQuestions:Array.from({length:c.test.n},(_,k)=>'c'+(k+1));
          assert.deepEqual(ids,expected,file);
          questions+=ids.length;
          if(c.n===8){
            await check('nav.pager a.next','ch15/01-artifact.html');
            if(!core)await page.locator('details.specialization:has(a[href="../ch09/index.html"]) summary').click();
            if(!core)await check('main ol[aria-label="Маршрут"] a[href="../ch09/index.html"]','ch09/index.html');
          }else await check('nav.pager a.next',chapters[i+1]?chapters[i+1].id+'/index.html':'index.html');
        }
        console.log(core?'core':'full',c.id,seq.length-2,'+ test');
      }
      await visit('index.html');
      assert.deepEqual(errors,[]);
      console.log(JSON.stringify({core,lessons,exams,tests:chapters.length,questions,errors}));
      await context.close();
    }
  }catch(e){console.error(e);process.exitCode=1;}
  finally{if(browser)await browser.close();server.close();}
});

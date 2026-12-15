// Из корня проекта с установленными Playwright и Chromium. Доступ только к статическим файлам site/.
const {chromium} = require('playwright');
const http = require('node:http'), fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const base = path.resolve('site');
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
    const page = await browser.newPage({viewport:{width:1200,height:840}});
    page.setDefaultTimeout(12000);
    const url = 'http://127.0.0.1:'+server.address().port+'/';
    const errors = [];
    page.on('pageerror',e=>errors.push(String(e)));
    const go = file => page.goto(url+file);
    const text = sel => page.locator(sel).innerText();
    const profile = () => page.evaluate(()=>JSON.parse(localStorage.getItem('dsc.v2.state')));
    const shot = async label => {
      if (process.env.SHOTS) await page.screenshot({path:path.join(process.env.SHOTS,label+'.png')});
    };
    const chapters = JSON.parse(fs.readFileSync(path.join(__dirname,'before.json'),'utf8'));
    const route = mode => ['index',...chapters.filter(x=>!mode||x.core||x.lesson==='test').map(x=>x.lesson)];
    const open = async id => {assert.equal((await go('ch02/'+id+'.html'+(!['index','test'].includes(id)?'#recap':''))).status(),200)};
    const toggle = async checked => {
      const cb = page.locator('[data-core-only]').first();
      if(!(await cb.isVisible()))await page.locator('.lnav .lnav-switch').click();
      await cb.setChecked(checked,{timeout:3000});
    };
    const ref = async (sel,want) => assert.equal(await page.locator(sel).getAttribute('href'), want, page.url()+' '+sel);
    await open('index');
    await page.locator('#diagnostic > summary').click();
    for (const summary of await page.locator('#diagnostic details summary').all()) await summary.click();
    assert.match(await text('#diagnostic'),/560 ₽/);
    await ref('#diagnostic a[href^="05-merge"]','05-merge.html#главная-ловушка-дубли-в-справочнике');
    assert.deepEqual((await profile()).tasks,{});
    await page.locator('#diagnostic > summary').click();
    await toggle(true);
    for(const mode of [true,false]){
      const ids=route(mode);
      await open('index');
      await toggle(mode);
      assert.equal(await page.locator('.ch-rows a:visible').count(),ids.length-1);
      const facts = await text('.ch-facts:visible');
      assert.match(facts,mode?/18\s*уроков[\s\S]*140\s*задач[\s\S]*129/:/23\s*урока[\s\S]*173\s*задач[\s\S]*159/);
      assert.match(await text('.lesson-head .eyebrow'), mode ? /12 ч 0?5 мин/ : /17 ч 30 мин/);
      await shot(mode?'core':'full');
      for(const [i,id] of ids.entries()){
        if(i) await open(id);
        if(i>0) await ref('nav.pager a.prev:visible',ids[i-1]+'.html');
        if(i<ids.length-1) await ref('nav.pager a.next:visible',ids[i+1]+'.html');
      }
      console.log('OK переходы в обе стороны',ids.length-2,'уроков');
    }
    await go('ch02/07s-subqueries-cte.html#recap');
    await page.locator('#notes-text').fill('Вернусь к подзапросам');
    await page.waitForFunction(()=>document.querySelector('#notes-state').textContent==='Сохранено');
    await toggle(true);
    await ref('#ch02-leave-deep','07a-sql-python.html');
    await go('index.html');
    await ref('#resume-link','ch02/07a-sql-python.html');
    await page.locator('#resume-link').click();
    await page.locator('body.has-lnav .lnav').waitFor();
    await toggle(false);
    await page.locator('#ch02-return-deep').click();
    assert.match(page.url(),/07s-subqueries-cte\.html#recap$/);
    await page.waitForFunction(()=>document.querySelector('#notes-text')?.value==='Вернусь к подзапросам');
    assert.equal(await page.locator('#notes-text').inputValue(),'Вернусь к подзапросам');
    console.log('OK возврат к углублению вместе с заметкой');
    await open('test');
    await toggle(true);
    await page.locator('.test-questions summary').click();
    assert.equal(await page.locator('.quiz-c:visible').count(),18);
    async function answerVisible(){
      const todo = page.locator('.quiz-c:visible:not([data-answered])');
      for(let n=await todo.count(); n>0; n--){
        await todo.first().locator('.qopt').first().click();
        assert.equal(await todo.count(),n-1);
      }
    }
    await answerVisible();
    assert.match(await text('#test-result'),/из 18/);
    const earlier=(await profile()).quiz;
    await toggle(false);
    assert.equal(await page.locator('.quiz-c:visible').count(),23);
    await answerVisible();
    assert.match(await text('#test-result'),/из 23/);
    for(const [k,v] of Object.entries(earlier))assert.deepEqual((await profile()).quiz[k],v);
    await toggle(true);
    assert.equal(await page.locator('.quiz-c:visible .picked').count(),18);
    await toggle(false);
    await page.reload();
    assert.equal(await page.locator('.quiz-c:visible .picked').count(),23);
    console.log('OK 18 + 5 ответов, режимы, перезагрузка');
    await go('ch02/01-dataframe.html#task-load');
    const card=page.locator('#task-load');
    const tryLoad=async(code,result)=>{
      await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),code);
      await card.getByRole('button',{name:'Проверить',exact:true}).click();
      await card.locator('.verdict.'+result).waitFor({timeout:60000});
    };
    await tryLoad("import pandas as pd\ndf=pd.read_csv('orders_3m.csv',usecols=['order_id'])\nn_rows=len(df)",'fail');
    console.log('Отказ',await card.locator('.verdict').innerText());
    await tryLoad("import pandas as pd\ndf=pd.read_csv('orders_3m.csv')\nn_rows=df.shape[0]",'ok');
    console.log('OK pandas в Chromium');
    await go('ch02/09-project.html#project-review');
    const review=page.locator('#project-review');
    await review.waitFor();
    await shot('project');
    const boxes=review.locator('input[type=checkbox]');
    assert(await boxes.count()>=3);
    await boxes.first().check();
    await go('index.html');
    await page.locator('#stage-i').scrollIntoViewIfNeeded();
    assert.match(await text('#stage-i'),/23 ч 10 мин/);
    assert.match(await text('#stage-i'),/Нет данных о ревью/);
    assert.match(await text('#stage-i'),/0 из 3/);
    await page.locator('#stage-i').evaluate(el=>el.scrollIntoView({block:'center'}));
    await shot('stage');
    const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#export-btn').click()]);
    const backup=await download.path();
    const snapshot=await profile();
    await page.evaluate(()=>localStorage.clear());
    await page.reload();
    page.on('dialog',d=>d.accept());
    await page.locator('#import-file').setInputFiles(backup);
    await page.waitForFunction(()=>Object.keys(window.DSC.Progress.state.projects).length);
    await open('test');
    for(const key of ['quiz','notes','projects']) assert.deepEqual((await profile())[key],snapshot[key]);
    assert((await profile()).tasks['ch02/01-dataframe/load'].solved);
    await go('ch02/09-project.html#project-review');
    assert(await boxes.first().isChecked());
    console.log('OK экспорт и восстановление учебного профиля');
    await page.setViewportSize({width:390,height:844});
    for(const file of ['index.html','ch02/index.html','ch02/09-project.html#project-review','ch02/test.html']){
      await go(file);
      await page.waitForTimeout(380);
      const spill = await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth ? [] :
        [...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth)
          .slice(0,8).map(e=>[e.tagName,e.className,e.textContent.slice(0,36)]));
      assert.deepEqual(spill,[],file+JSON.stringify(spill));
      if(file==='ch02/index.html')await shot('mobile');
    }
    assert.deepEqual(errors,[]);
    console.log('OK мобильная ширина 390px, ошибок страницы нет');
  } finally { await browser?.close(); server.close(); }
});

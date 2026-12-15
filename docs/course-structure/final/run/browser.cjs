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
    browser=await chromium.launch({headless:true});
    console.log('Локальный Chromium Headless Shell',browser.version());
    const origin='http://127.0.0.1:'+server.address().port;
    const ch=process.env.CH02?'ch02':'ch01';
    if(process.env.STAGE2 && process.env.PROBES){
      await require('../../stage2/ch01/screen.cjs')(browser,origin);
      return;
    }
    if(process.env.PROBES){
      await require('./ch01/probes.cjs')(browser,origin);
      return;
    }
    for (const mode of ['core','full']){
      if(process.env.PROFILE && mode!==process.env.PROFILE) continue;
      const context=await browser.newContext({serviceWorkers:'block'});
      await context.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
      const page=await context.newPage(),errors=[];
      page.setDefaultTimeout(25000);
      page.on('pageerror',e=>errors.push(String(e)));
      const baseRun=process.env.STAGE2 ? path.resolve(__dirname,'../../stage2') : __dirname;
      const folder=path.join(baseRun,ch,process.env.RETAKE?'fixes':'',mode);
      const journal=fs.readFileSync(path.join(folder,'attempts.jsonl'),'utf8');
      const attempts=process.env.STAGE2 ? require('node:child_process').execFileSync(
        '.venv/bin/python',[path.join(baseRun,'parsons.py'),mode],{input:journal,encoding:'utf8'}
      ) : journal;
      const rows=attempts.trim().split('\n').map(JSON.parse);
      const tilesFile=path.join(folder,'parsons.json');
      const tiles=ch==='ch02' && fs.existsSync(tilesFile)?JSON.parse(fs.readFileSync(tilesFile,'utf8')):{};
      const go=file=>page.goto(origin+'/'+ch+'/'+file,{waitUntil:'domcontentloaded'});
      await go('index.html');
      const toggle=page.locator('[data-core-only]').first();
      if(!(await toggle.isVisible()))await page.locator('.lnav .lnav-switch').click();
      await toggle.setChecked(mode==='core');
      if(ch==='ch01'){
        await page.locator('#diagnostic summary').click();
        const form=page.locator('#python-entry-form');
        for(const [k,v] of Object.entries({count:3,city:200,total:290}))await form.locator('[name='+k+']').fill(String(v));
        await form.locator('select').selectOption({label:'None'});
        await form.locator('button').click();
        assert.equal(await form.locator('li a').count(),0);
      }
      let total=0,passed=new Set(),last='';
      for(const a of rows){
        if(typeof a.answer!=='string')continue;
        if(process.env.ONLY && !process.env.ONLY.split(',').includes(a.name))continue;
        const id=a.name+'/'+a.id;
        if(last!==a.name){
          console.log(mode,a.name);
          last=a.name;
        }
        await go(a.name+'.html#task-'+a.id);
        const card=page.locator('#task-'+a.id);
        await card.waitFor();
        if(await card.getAttribute('data-kind')==='parsons'){
          await card.locator('.pline').first().waitFor();
          await card.evaluate((box,attempt)=>{
            const rows=()=>Array.from(box.querySelectorAll('.pline'));
            const click=(i,title)=>rows()[i].querySelector('button[title="'+title+'"]').click();
            const wanted=attempt.split('\n').filter(l=>l.trim());
            if(rows().length!==wanted.length)throw Error('Строки: '+attempt);
            wanted.forEach((s,i)=>{
              const pos=rows().findIndex((el,k)=>k>=i&&el.querySelector('code').textContent===s.trim());
              if(pos===-1)throw Error(s);
              for(let j=pos;j>i;j--)click(j,'Выше');
              const indent=(s.length-s.trimStart().length)/4;
              for(let j=0;j<indent;j++)click(i,'Больше отступ');
            });
          },tiles[id]??a.answer);
        }else{
          await card.locator('.CodeMirror').first().evaluate((node,answer)=>node.CodeMirror.setValue(answer),a.answer);
        }
        // При повторной сдаче прежний вердикт виден до ответа Python.
        // Не читать его второй раз, даже когда новый текст совпадает.
        const previous=await card.locator('.verdict.ok,.verdict.fail').elementHandles();
        if(previous.length)await previous[0].evaluate(el=>{
          el.dataset.waiting='true';
          const observer=new MutationObserver(()=>{
            if(!el.textContent.trim())return;
            delete el.dataset.waiting;
            observer.disconnect();
          });
          observer.observe(el,{childList:true,subtree:true});
        });
        await card.getByRole('button',{name:'Проверить',exact:true}).click();
        if(previous.length)await card.locator('.verdict[data-waiting]').waitFor({state:'detached',timeout:60000});
        const verdict=card.locator('.verdict.ok,.verdict.fail');
        await verdict.waitFor({timeout:60000});
        const ok=(await verdict.getAttribute('class')).includes('ok');
        const corrected = ch==='ch02' && process.env.AFTER && mode==='full' && !a.passed &&
          ['05-merge/per-seat','05-merge/margin'].includes(id);
        assert.equal(ok,!!corrected || a.passed,id+' '+await verdict.innerText());
        if(corrected)console.log('Исправлен отказ',id);
        total++;
        if(ok)passed.add(id);else console.log('Отказ совпал',id);
      }
      const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('dsc.v2.state')));
      const solved=Object.values(saved.tasks).filter(t=>t.solved).length;
      assert.equal(solved,passed.size);
      if(!process.env.ONLY)assert.equal(solved,ch==='ch02'?(mode==='core'?140:173):(process.env.RETAKE?23:161));
      assert.deepEqual(errors,[]);
      console.log(mode,'совпало вердиктов',total,'сохранено зачётов',solved,'ошибок страницы',errors.length);
      await context.close();
    }
  }catch(e){console.error(e);process.exitCode=1;}
  finally{if(browser)await browser.close();server.close();}
});

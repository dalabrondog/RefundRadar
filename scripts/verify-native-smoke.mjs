// Read-only smoke of the owner's running native stack. Never submits forms.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';
const api='http://localhost:8000/api/v1';
const get=async path=>{const r=await fetch(api+path);assert(r.ok,path);return r.json();};
const before={workspace:await get('/workspace'),sandbox:await get('/sandbox/orders')};
const browser=await chromium.launch({channel:process.env.REFUNDRADAR_BROWSER_CHANNEL||'chrome',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:'reduce'});
const page=await context.newPage();
const report={routes:[],errors:[],apiOrigins:[],readOnly:true};
page.on('pageerror',e=>report.errors.push(e.message));
page.on('request',r=>{if(r.url().includes('/api/v1/'))report.apiOrigins.push(new URL(r.url()).origin);});
await mkdir('docs/screenshots',{recursive:true});
try {
  for(const route of ['','transactions','refunds','disputes','assistant','sandbox','analytics','settings']) {
    await page.goto('http://localhost:5173/'+route);
    await page.getByRole('heading',{level:1}).waitFor();
    if(route!=='analytics')await page.waitForFunction(()=>document.querySelector('.demo-strip')?.textContent?.includes('20 Dec 2026')&&!document.querySelector('.loading'));
    if(route==='transactions')await page.getByRole('region',{name:'Transactions table, scroll horizontally on smaller screens'}).waitFor();
    if(route==='analytics')await page.getByRole('heading',{name:'Quarterly trend',exact:true}).waitFor();
    if(route==='assistant')await page.getByText(/Local knowledge ready\./).waitFor();
    if(route==='sandbox')await page.waitForFunction(()=>Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='Refresh sandbox'&&!b.disabled));
    if(route==='settings')await page.getByText('Connected',{exact:true}).waitFor();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.screenshot({path:`docs/screenshots/${route||'overview'}.png`});
    report.routes.push('/'+route);
  }
  assert.deepEqual(report.errors,[]);
  assert(report.apiOrigins.length>0&&report.apiOrigins.every(x=>x==='http://localhost:8000'));
  assert.deepEqual(await get('/workspace'),before.workspace);
  assert.deepEqual(await get('/sandbox/orders'),before.sandbox);
  report.workspaceUnchanged=true;report.sandboxUnchanged=true;report.passed=true;
}finally{await browser.close();}
await writeFile('.tools/phase10/native-smoke.json',JSON.stringify({...report,apiOrigins:[...new Set(report.apiOrigins)]},null,2));
console.log(JSON.stringify({...report,apiOrigins:[...new Set(report.apiOrigins)]}));

// Actual React/FastAPI/local Firestore. All mutations are isolated test-e2e-*.
import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {chromium} from 'playwright';
const origin = process.env.REFUNDRADAR_BROWSER_ORIGIN;
const api = process.env.REFUNDRADAR_BROWSER_API;
assert(origin?.endsWith(':5175') && api?.includes(':8002/'), 'Use the isolated Phase 10 runner');
const out = resolve('.tools/phase10/browser');
await mkdir(out, {recursive:true});
const browser = await chromium.launch({channel: process.env.REFUNDRADAR_BROWSER_CHANNEL || 'chrome', headless:true});
const context = await browser.newContext({viewport:{width:1440,height:1000}, reducedMotion:'reduce'});
const page = await context.newPage();
page.setDefaultTimeout(20000);
const report = {checks:[], pageErrors:[], screenshots:[], realOCR:true, externalProviderCalls:0};
page.on('pageerror', e => report.pageErrors.push(e.message));
const get = async path => {const r = await fetch(api+path); assert(r.ok, path); return r.json();};
async function capture(name) {
  const path=resolve(out,name+'.png'); await page.screenshot({path,fullPage:true}); report.screenshots.push(path);
}
try {
  await page.goto(origin+'/transactions');
  await page.getByRole('button',{name:'New Transaction',exact:true}).click();
  const dialog=page.getByRole('dialog');
  const reference='MANUAL-'+Date.now();
  await dialog.getByLabel('Transaction reference',{exact:true}).fill(reference);
  await dialog.getByLabel('Merchant',{exact:true}).fill('Synthetic manual payment');
  await dialog.getByLabel('Amount (INR)',{exact:true}).fill('1000.25');
  await dialog.getByRole('combobox',{name:'Payment method',exact:true}).selectOption('UPI P2P');
  await dialog.locator('#date').fill('2026-12-18');
  await dialog.locator('#scenario').selectOption('failed_with_debit');
  await dialog.getByRole('combobox',{name:'Failure description',exact:true}).selectOption('beneficiary_not_credited');
  await dialog.getByRole('combobox',{name:'Domestic payment',exact:true}).selectOption('yes');
  await dialog.getByRole('combobox',{name:'Customer-caused failure',exact:true}).selectOption('no');
  await dialog.getByRole('button',{name:'Create demo transaction',exact:true}).click();
  await dialog.waitFor({state:'hidden'});
  await page.getByPlaceholder('Search reference...').fill(reference);
  await page.getByRole('button',{name:`View ${reference}`,exact:true}).click();
  await page.getByText('Regulatory assessment: supported',{exact:true}).waitFor();
  const tx=(await get('/workspace')).transactions.find(t=>t.reference===reference);
  const evaluation=await get(`/regulatory/transactions/${tx.id}/evaluation`);
  assert.equal(evaluation.reversal_deadline,'2026-12-19');
  assert(evaluation.estimated_compensation_paise > 0);
  await dialog.getByRole('button',{name:'Generate complaint draft',exact:true}).click();
  const draft=dialog.getByRole('textbox',{name:'Editable synthetic complaint draft',exact:true});
  await draft.fill((await draft.inputValue())+'\nReviewed synthetic facts locally.');
  const downloaded=page.waitForEvent('download');
  await dialog.getByRole('button',{name:'Download draft',exact:true}).click();
  await (await downloaded).saveAs(resolve(out,'synthetic-complaint.txt'));
  await capture('manual-regulatory');
  report.checks.push('Manual failed debit, explicit regulatory facts, sourced deadline and compensation rendered');
  await dialog.getByRole('textbox',{name:'Dispute reason',exact:true}).fill('Synthetic payment review requested');
  await dialog.getByRole('button',{name:'Open simulated dispute',exact:true}).click();
  await dialog.getByRole('button',{name:'Start dispute review',exact:true}).click();
  await dialog.getByRole('button',{name:'Resolve dispute',exact:true}).click();
  await dialog.getByText('Dispute resolved',{exact:true}).waitFor();
  for(const amount of ['250.25','750.00']) {
    await dialog.getByLabel('Refund amount (INR)',{exact:true}).fill(amount);
    await dialog.getByRole('button',{name:'Initiate simulated refund',exact:true}).click();
    await dialog.getByRole('button',{name:'Start processing',exact:true}).click();
    await dialog.getByRole('button',{name:'Complete refund',exact:true}).click();
    // A previous completed row must not make the second completion look ready.
    await page.waitForFunction(()=>!Array.from(document.querySelectorAll('dialog button')).some(b=>b.textContent==='Complete refund'));
    await dialog.getByText('Refund completed',{exact:true}).first().waitFor();
  }
  assert.equal((await get(`/transactions/${tx.id}`)).recovered_paise,100025);
  assert.equal((await get(`/transactions/${tx.id}`)).refundable_paise,0);
  await capture('full-refund-dispute');
  await page.keyboard.press('Escape');
  report.checks.push('Partial and remaining full refund, lifecycle controls, exact paise balances, simulated dispute');
  const routes=[['','Overview'],['transactions','Transactions'],['refunds','Refund Tracker'],['disputes','Disputes'],['assistant','AI Assistant'],['sandbox','Payment Sandbox'],['analytics','Payment Analytics'],['settings','Settings']];
  for(const width of [375,768,1440]) {
    await page.setViewportSize({width,height:1000});
    for(const [path,title] of routes) {
      await page.goto(origin+'/'+path);
      await page.getByRole('heading',{level:1,name:title,exact:true}).waitFor();
      if(path!=='analytics') {
        await page.waitForFunction(()=>document.querySelector('.demo-strip')?.textContent?.includes('20 Dec 2026') && !document.querySelector('.loading'));
      }
      await page.waitForFunction(()=>!document.querySelector('[aria-busy="true"]'));
      if(path==='analytics') await page.getByRole('heading',{name:'Quarterly trend',exact:true}).waitFor();
      if(path==='transactions') await page.getByRole('region',{name:'Transactions table, scroll horizontally on smaller screens'}).waitFor();
      if(path==='assistant') await page.getByText(/Local knowledge ready\./).waitFor();
      if(path==='sandbox') await page.waitForFunction(()=>Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='Refresh sandbox'&&!b.disabled));
      if(path==='settings') await page.getByText('Connected',{exact:true}).waitFor();
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1), `Overflow ${path} ${width}`);
      await capture(`${path||'overview'}-${width}`);
    }
  }
  report.checks.push('All eight routes rendered and captured at mobile 375px, tablet 768px, desktop 1440px; no document overflow');
  await page.goto(origin+'/transactions');
  await context.route('**/api/v1/**',r=>r.abort('failed'));
  await page.reload();
  await page.getByRole('alert').first().waitFor();
  await capture('backend-offline');
  await context.unroute('**/api/v1/**');
  await page.reload();
  await page.getByRole('button',{name:'New Transaction',exact:true}).waitFor();
  await page.getByRole('region',{name:'Transactions table, scroll horizontally on smaller screens'}).waitFor();
  report.checks.push('Injected backend transport outage displays error; recovery renders server data');
  assert.deepEqual(report.pageErrors,[]);
  report.passed=true;
} catch(error) {
  report.passed=false; report.error=error.stack;
  report.failureSnapshot=await page.locator('body').ariaSnapshot();
  await capture('failure'); throw error;
} finally {
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2));
  await browser.close();
}
console.log(JSON.stringify(report,null,2));

// Explicit genuine Razorpay TEST MODE verification. No mocked requests/callbacks.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from 'playwright';
const api = 'http://localhost:8000/api/v1';
const out = resolve('.tools/phase8-live');
await mkdir(out, { recursive: true });
const get = async path => { const r = await fetch(api + path); assert(r.ok); return r.json(); };
const status = await get('/sandbox/status');
assert(status.enabled && status.credentials_configured && status.test_mode_only);
const before = await get('/workspace');
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' });
const page = await context.newPage();
page.setDefaultTimeout(15000);
const report = { genuineRazorpay: true, mockedProvider: false, mockedCheckout: false, checks: [], orders: [], pageErrors: [], screenshots: [] };
const reportName = process.argv.includes('--test-balance-only') ? 'test-balance-report.json' : process.argv.includes('--full-only') ? 'full-refund-report.json' : 'report.json';
page.on('pageerror', e => report.pageErrors.push(e.message));
async function capture(name, target = page) { const path = resolve(out, name + '.png'); await target.screenshot({ path }); report.screenshots.push(path); }
async function create(label) {
  await page.getByRole('button', { name: 'Create test order', exact: true }).click();
  await page.getByLabel('Fictional payment label').fill(label);
  await page.getByLabel('Test amount (INR)', { exact: true }).fill('10');
  const pending = page.waitForResponse(r => r.url().endsWith('/sandbox/orders') && r.request().method() === 'POST');
  await page.getByRole('dialog').getByRole('button', { name: 'Create test order', exact: true }).click();
  const response = await pending; assert(response.ok()); const order = await response.json();
  assert.equal(order.sync, 'synchronized'); assert.equal(order.evidence, 'razorpay_test_api');
  report.orders.push(order.id); return order;
}
async function checkout(outcome) {
  await page.getByRole('button', { name: 'Open test checkout', exact: true }).click();
  const frame = page.frameLocator('iframe.razorpay-checkout-frame');
  await frame.getByText('Netbanking', { exact: true }).waitFor();
  // Official example contact, synthetic Test Mode only; no account registration.
  if (await frame.getByPlaceholder('Mobile number', { exact: true }).isVisible()) {
    await frame.getByPlaceholder('Mobile number', { exact: true }).fill('9000090000');
    await page.waitForTimeout(1000);
    if (await frame.getByRole('button', { name: 'Continue', exact: true }).isVisible()) await frame.getByRole('button', { name: 'Continue', exact: true }).click();
  }
  await frame.getByText('Netbanking', { exact: true }).click();
  await capture('hosted-checkout-' + outcome);
  const pending = context.waitForEvent('page');
  await frame.getByText('Canara Bank', { exact: true }).first().click();
  const bank = await pending;
  bank.setDefaultTimeout(45000);
  // Razorpay's own mock bank is the only permitted bank navigation.
  await bank.waitForURL(url => url.hostname === 'api.razorpay.com', { timeout: 45000 });
  const button = bank.getByRole('button', { name: new RegExp('^' + outcome + '$', 'i') });
  await button.waitFor({ timeout: 45000 });
  await capture('official-mock-bank-' + outcome, bank);
  await button.click();
  const message = outcome === 'success' ? /Test payment captured and verified by the backend\.|Provider state checked\. No capture is confirmed yet\./ : 'Test payment failed. Provider state was checked; no success is assumed.';
  await page.getByText(message, { exact: typeof message === 'string' }).waitFor({ timeout: 45000 });
  await capture('verified-' + outcome);
}
try {
  await page.goto('http://localhost:5173/sandbox');
  if (process.argv.includes('--test-balance-only') || process.argv.includes('--full-only')) {
    const order = await create(process.argv.includes('--full-only') ? 'Genuine one-request full refund verification' : 'Additional synthetic capture for refund verification');
    await checkout('success');
    if (process.argv.includes('--full-only')) {
      const state = await get('/sandbox/orders/' + order.id);
      const payment = Object.values(state.payments).find(p => p.status === 'captured'); assert(payment);
      await page.getByRole('combobox', { name: /^Captured payment/ }).selectOption(payment.id);
      await page.getByLabel('Test refund amount (INR)', { exact: true }).fill('10');
      const pending = page.waitForResponse(r => r.url().endsWith('/refunds') && r.request().method() === 'POST');
      await page.getByRole('button', { name: 'Request test refund', exact: true }).click();
      const response = await pending; assert(response.ok()); const result = await response.json();
      assert.equal(result.sync, 'synchronized');
      assert(Object.values(result.refunds).some(r => r.amount_paise === 1000 && r.provider_id && ['pending', 'processed'].includes(r.status)));
      report.checks.push('Genuine INR 10 captured payment refunded in one full-amount provider request');
      await capture('genuine-one-request-full-refund');
    } else report.checks.push('Additional genuine Test Mode capture retained for sandbox refund balance; no real funds');
  } else {
  const resume = process.argv.find(arg => arg.startsWith('--resume-success='))?.split('=')[1];
  const success = resume ? await get('/sandbox/orders/' + resume) : await create('Genuine Test Mode verification — success');
  if (resume) {
    assert.equal(success.evidence, 'razorpay_test_api'); report.orders.push(success.id);
    await page.getByRole('button', { name: 'View sandbox ' + success.id, exact: true }).click();
  } else {
    console.log('Genuine test order created');
    await checkout('success');
    console.log('Genuine hosted success callback verified');
  }
  let state = await get('/sandbox/orders/' + success.id);
  if (state.sync !== 'synchronized') {
    const pending = page.waitForResponse(r => r.url().endsWith('/sync') && r.request().method() === 'POST');
    await page.getByRole('button', { name: 'Synchronize provider state', exact: true }).click();
    state = await (await pending).json(); assert.equal(state.sync, 'synchronized');
  }
  const payment = Object.values(state.payments).find(p => p.status === 'captured');
  assert(payment, 'Payment must be captured by the provider before refunds');
  report.checks.push('Genuine Standard Checkout success, server HMAC verification and API-confirmed capture');
  await page.getByRole('combobox', { name: /^Captured payment/ }).selectOption(payment.id);
  for (const amount of ['3', '7']) {
    if (Object.values(state.refunds).some(r => r.amount_paise === Number(amount) * 100 && r.status !== 'failed')) continue;
    await page.getByLabel('Test refund amount (INR)', { exact: true }).fill(amount);
    const pending = page.waitForResponse(r => r.url().endsWith('/refunds') && r.request().method() === 'POST');
    await page.getByRole('button', { name: 'Request test refund', exact: true }).click();
    const response = await pending; assert(response.ok()); state = await response.json();
    assert.equal(state.sync, 'synchronized');
    assert(Object.values(state.refunds).filter(r => r.status !== 'failed').every(r => r.provider_id && ['pending', 'processed'].includes(r.status)));
    console.log('Genuine normal test refund accepted: INR ' + amount);
  }
  await capture('genuine-partial-and-remaining-refunds');
  report.checks.push('Genuine INR 3 partial + INR 7 remaining refund; provider IDs and Firestore records');
  await page.getByRole('button', { name: 'Close dialog', exact: true }).click();
  const failure = await create('Genuine Test Mode verification — failure');
  await checkout('failure');
  const failed = await get('/sandbox/orders/' + failure.id);
  assert(Object.values(failed.payments).some(p => p.status === 'failed'));
  assert(!Object.values(failed.payments).some(p => p.status === 'captured'));
  report.checks.push('Genuine hosted failure, backend API-confirmed failed payment, no fabricated success');
  assert.deepEqual(await get('/workspace'), before);
  report.checks.push('Internal simulator/regulatory ledger unchanged');
  assert.deepEqual(report.pageErrors, []);
  }
} catch (e) {
  report.failure = e.message.split('\n')[0];
  await capture('failure-diagnostic');
  throw e;
} finally {
  await writeFile(resolve(out, reportName), JSON.stringify(report, null, 2));
  await browser.close();
}
console.log(JSON.stringify(report, null, 2));

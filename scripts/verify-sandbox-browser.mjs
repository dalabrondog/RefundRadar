// Actual React/FastAPI/Firestore; explicitly mocked provider and checkout.
// Requires backend/tests/sandbox_browser_fixture.py on loopback 8001.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createHmac } from 'node:crypto';
import { chromium } from 'playwright';
const out = resolve('.tools/phase8-browser');
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: process.env.REFUNDRADAR_BROWSER_CHANNEL || 'chrome', headless: true });
const report = { genuineRazorpay: false, provider: 'mocked_test_provider', firestore: true, signedReplay: true, checks: [], pageErrors: [], screenshots: [] };
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' });
const page = await context.newPage();
page.on('pageerror', e => report.pageErrors.push(e.message));
async function capture(name) { const path = resolve(out, name + '.png'); await page.screenshot({ path }); report.screenshots.push(path); }
const dialog = page.getByRole('dialog');
async function create() {
  await page.getByRole('button', { name: 'Create test order', exact: true }).click();
  await page.getByLabel('Test amount (INR)', { exact: true }).fill('100');
  await dialog.getByRole('button', { name: 'Create test order', exact: true }).click();
  await page.getByText('Sandbox payment details', { exact: true }).waitFor();
}
try {
  await page.goto((process.env.REFUNDRADAR_BROWSER_ORIGIN || 'http://localhost:5173') + '/sandbox');
  const status = await (await fetch((process.env.REFUNDRADAR_BROWSER_API || 'http://localhost:8000/api/v1') + '/sandbox/status')).json();
  await page.getByRole('button', { name: 'Refresh sandbox', exact: true }).waitFor();
  await page.waitForFunction(() => Array.from(document.querySelectorAll('button')).some(b => b.textContent === 'Refresh sandbox' && !b.disabled));
  assert.equal(await page.getByRole('button', { name: 'Create test order', exact: true }).isDisabled(), !status.enabled);
  await capture('desktop-configuration');
  report.checks.push('Normal app renders configuration state; no provider mutation made by this mock verifier');
  await context.route('**/api/v1/**', async route => {
    const target = route.request().url().replace(/http:\/\/(?:localhost|127\.0\.0\.1):8000/, (process.env.REFUNDRADAR_BROWSER_API?.replace('/api/v1', '') || 'http://127.0.0.1:8001'));
    const response = await route.fetch({ url: target });
    await route.fulfill({ response });
  });
  await context.addInitScript(({api}) => {
    window.__testFailure = false;
    window.Razorpay = class {
      constructor(options) { this.options = options; }
      on(name, fn) { if (name === 'payment.failed') this.failed = fn; }
      async open() {
        const r = await fetch(api + '/_test/pay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ order_id: this.options.order_id, status: window.__testFailure ? 'failed' : 'captured' }) });
        const result = await r.json();
        if (window.__testFailure) this.failed({}); else this.options.handler(result);
      }
    };
  }, {api: process.env.REFUNDRADAR_BROWSER_API || 'http://localhost:8000/api/v1'});
  await page.reload();
  await page.getByRole('button', { name: 'Create test order', exact: true }).waitFor();
  await create();
  await page.getByText('Mocked integration test. This is not a genuine Razorpay API result.').waitFor();
  await page.getByRole('button', { name: 'Open test checkout', exact: true }).click();
  await page.getByText('Test payment captured and verified by the backend.', { exact: true }).waitFor();
  await page.getByRole('combobox', { name: /^Captured payment/ }).selectOption('pay_Fake1');
  await page.getByLabel('Test refund amount (INR)', { exact: true }).fill('25');
  await page.getByRole('button', { name: 'Request test refund', exact: true }).click();
  await page.getByText('rfnd_Fake1', { exact: true }).waitFor();
  await page.getByText(/refundable ₹75.00/).waitFor();
  await capture('desktop-partial-refund');
  await page.getByLabel('Test refund amount (INR)', { exact: true }).fill('76');
  await page.getByRole('button', { name: 'Request test refund', exact: true }).click();
  await page.getByRole('alert').waitFor();
  // A rejected request stays frozen for safe recovery. Close and reopen to start a new operation.
  await page.getByRole('button', { name: 'Close dialog', exact: true }).click();
  await page.getByRole('button', { name: /^View sandbox / }).first().click();
  await page.getByLabel('Test refund amount (INR)', { exact: true }).fill('75');
  await page.getByRole('button', { name: 'Request test refund', exact: true }).click();
  await page.getByText('rfnd_Fake2', { exact: true }).waitFor();
  await page.getByText(/refundable ₹0.00/).waitFor();
  report.checks.push('Mock checkout → real backend HMAC verification → Firestore; partial/full refund and over-refund rejection');
  await page.getByRole('button', { name: 'Close dialog', exact: true }).click();
  await create();
  await page.evaluate(() => { window.__testFailure = true; });
  await page.getByRole('button', { name: 'Open test checkout', exact: true }).click();
  await page.getByText('Test payment failed. Provider state was checked; no success is assumed.', { exact: true }).waitFor();
  assert(await page.getByRole('button', { name: 'Open test checkout', exact: true }).isDisabled());
  await capture('desktop-failed-payment');
  await page.getByRole('button', { name: 'Close dialog', exact: true }).click();
  report.checks.push('Mock failed checkout reconciles failure and requires a fresh order');
  const orders = await (await fetch((process.env.REFUNDRADAR_BROWSER_API || 'http://127.0.0.1:8001/api/v1') + '/sandbox/orders')).json();
  const paid = orders.find(o => Object.values(o.payments).some(p => p.status === 'captured'));
  const raw = JSON.stringify({ event: 'payment.authorized', payload: { payment: { entity: { id: 'pay_Fake1', order_id: paid.provider_order_id } } } });
  const signature = createHmac('sha256', 'synthetic-browser-webhook-secret-only').update(raw).digest('hex');
  const send = () => fetch((process.env.REFUNDRADAR_BROWSER_API || 'http://127.0.0.1:8001/api/v1') + '/sandbox/webhooks/replay', { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-razorpay-signature': signature, 'x-razorpay-event-id': 'browser-local-replay' }, body: raw });
  const first = await send(); assert(first.ok); const state = await first.json();
  const duplicate = await send(); assert(duplicate.ok); assert.deepEqual(await duplicate.json(), state);
  assert.equal(state.payments.pay_Fake1.status, 'captured');
  assert.equal(state.events.at(-1).origin, 'local_signed_replay');
  report.checks.push('Real raw-body signed local replay: duplicate receipt and older event cannot regress capture');
  for (const width of [375, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    await capture(`sandbox-${width}`);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const view = page.getByRole('button', { name: /^View sandbox / }).last();
    await view.scrollIntoViewIfNeeded();
    await view.click();
    await capture(`details-${width}`);
    assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth));
    await page.keyboard.press('Escape');
    assert.equal(await dialog.count(), 0);
  }
  assert.deepEqual(report.pageErrors, []);
  report.checks.push('375/768/1024/1440px rendered screenshots; no document overflow or runtime exceptions');
} finally {
  await writeFile(resolve(out, 'report.json'), JSON.stringify(report, null, 2));
  await browser.close();
}
console.log(JSON.stringify(report, null, 2));

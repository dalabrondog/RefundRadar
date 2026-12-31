// Real local services + a separate headless Chrome profile. No API fixtures,
// foreground windows, workspace resets, or interaction with the user's browser.
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright";

const origin = (process.env.REFUNDRADAR_BROWSER_ORIGIN || "http://localhost:5173");
const api = (process.env.REFUNDRADAR_BROWSER_API || "http://localhost:8000/api/v1");
const out = resolve(".tools/phase6-browser");
await mkdir(out, { recursive: true });
async function json(path) {
  const response = await fetch(api + path);
  assert(response.ok, `${path}: ${response.status}`);
  return response.json();
}
const storage = await json("/storage");
assert.equal(storage.mode, "firestore");
assert.equal(storage.project, "demo-refundradar");
assert.equal(storage.available, true);
assert.equal((await json("/ocr/status")).available, true);
const before = await json("/workspace");
const reference = `OCR-BROWSER-${Date.now()}`;
const browser = await chromium.launch({ channel: process.env.REFUNDRADAR_BROWSER_CHANNEL || "chrome", headless: true });
const errors = [];
const failures = [];
const checks = [];
const report = { browser: browser.version(), reference, screenshots: [], checks, pageErrors: errors, failedRequests: failures };
const file = name => resolve("data/samples/ocr", name);
async function capture(page, name) {
  const path = resolve(out, name + ".png");
  await page.screenshot({ path, fullPage: await page.locator("dialog[open]").count() === 0 });
  report.screenshots.push(path);
}
async function contained(page) {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), "Document horizontal overflow");
  for (const dialog of await page.locator("dialog[open]").all()) {
    assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth + 1), "Dialog horizontal overflow");
  }
}
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  page.on("pageerror", error => errors.push(error.message));
  page.on("requestfailed", request => { if (request.failure()?.errorText !== "net::ERR_ABORTED") failures.push({ url: request.url(), error: request.failure()?.errorText }); });
  await page.goto(origin + "/transactions");
  await page.getByRole("button", { name: "New Transaction", exact: true }).waitFor();
  await page.getByRole("button", { name: "New Transaction", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Choose screenshot").setInputFiles(file("failed-upi.png"));
  await dialog.getByAltText("Selected payment screenshot for review").waitFor();
  await capture(page, "desktop-preview");
  const extractionResponse = page.waitForResponse(response => response.url().endsWith("/ocr/extract") && response.request().method() === "POST");
  await dialog.getByRole("button", { name: "Extract details", exact: true }).click();
  const extraction = await extractionResponse;
  assert.equal(extraction.status(), 200);
  const extracted = await extraction.json();
  assert.equal(extracted.fields.amount_paise.value, 209900);
  assert.equal(extracted.fields.payment_status.value, "failed");
  assert.equal(extracted.persisted, false);
  assert.deepEqual(await json("/workspace"), before, "Extraction must not save anything");
  await dialog.getByRole("heading", { name: "Review extracted details" }).scrollIntoViewIfNeeded();
  await capture(page, "desktop-extracted-fields");
  await contained(page);
  await dialog.getByRole("button", { name: "Use extracted fields" }).click();
  assert.equal(await dialog.getByLabel("Amount (INR)", { exact: true }).inputValue(), "2099.00");
  assert.equal(await dialog.locator("#scenario").inputValue(), "");
  const save = dialog.getByRole("button", { name: "Create demo transaction", exact: true });
  assert(await save.isDisabled());
  await dialog.getByLabel("Transaction reference", { exact: true }).fill(reference);
  await dialog.getByLabel("Amount (INR)", { exact: true }).fill("2100.25");
  await dialog.locator("#scenario").selectOption("failed_with_debit");
  await dialog.getByRole("combobox", { name: "Failure description", exact: true }).selectOption("beneficiary_not_credited");
  await dialog.getByRole("combobox", { name: "Domestic payment", exact: true }).selectOption("yes");
  await dialog.getByRole("combobox", { name: "Customer-caused failure", exact: true }).selectOption("no");
  const confirm = dialog.getByRole("checkbox");
  await confirm.check();
  await dialog.getByLabel("Merchant", { exact: true }).fill("Mango Meadow Studio reviewed");
  assert.equal(await confirm.isChecked(), false, "Editing must clear confirmation");
  assert(await save.isDisabled());
  await confirm.check();
  await capture(page, "desktop-confirmed-draft");
  const saveResponse = page.waitForResponse(response => response.url() === api + "/transactions" && response.request().method() === "POST");
  await save.click();
  const savedResponse = await saveResponse;
  assert.equal(savedResponse.status(), 201);
  const transaction = await savedResponse.json();
  report.transactionId = transaction.id;
  assert.equal(transaction.amount_paise, 210025);
  assert.equal(transaction.debited_paise, 210025);
  assert.equal(transaction.reported_time, "14:32:00");
  await dialog.waitFor({ state: "hidden" });
  await page.getByPlaceholder("Search reference...").fill(reference);
  await page.getByRole("button", { name: `View ${reference}`, exact: true }).click();
  await page.getByText("Regulatory assessment: supported", { exact: true }).waitFor();
  await page.getByRole("heading", { name: "RBI failed-payment assessment" }).scrollIntoViewIfNeeded();
  await capture(page, "desktop-regulatory-assessment");
  const assessment = await json(`/regulatory/transactions/${transaction.id}/evaluation`);
  assert.equal(assessment.eligibility, "supported");
  assert.equal(assessment.reversal_deadline, "2026-12-19");
  report.assessment = { eligibility: assessment.eligibility, reversal_deadline: assessment.reversal_deadline, estimated_compensation_paise: assessment.estimated_compensation_paise };
  await page.getByRole("button", { name: "Close dialog", exact: true }).click();
  await page.reload();
  await page.getByRole("button", { name: "New Transaction", exact: true }).waitFor();
  assert.equal((await json(`/transactions/${transaction.id}`)).reference, reference);
  checks.push("Real PNG OCR → corrected draft → explicit debit/facts → confirmation → saved transaction → rendered regulatory assessment → reload persistence");

  // Viewport checks use actual OCR but do not create additional records.
  for (const width of [375, 768, 1024]) {
    await page.setViewportSize({ width, height: 1000 });
    await page.getByRole("button", { name: "New Transaction", exact: true }).click();
    await dialog.getByLabel("Choose screenshot").setInputFiles(file("successful-upi.png"));
    await dialog.getByRole("button", { name: "Extract details", exact: true }).click();
    await dialog.getByRole("button", { name: "Use extracted fields" }).waitFor({ timeout: 20000 });
    await dialog.getByRole("heading", { name: "Review extracted details" }).scrollIntoViewIfNeeded();
    await contained(page);
    await capture(page, `${width}-extracted-fields`);
    await dialog.getByRole("button", { name: "Use extracted fields" }).click();
    await dialog.locator(".ocr-confirm").scrollIntoViewIfNeeded();
    await contained(page);
    await capture(page, `${width}-confirmation`);
    assert(await dialog.getByRole("button", { name: "Create demo transaction", exact: true }).isDisabled());
    await page.getByRole("button", { name: "Close dialog", exact: true }).click();
    checks.push(`OCR result and confirmation layouts contained at ${width}px`);
  }

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole("button", { name: "New Transaction", exact: true }).click();
  await dialog.getByLabel("Choose screenshot").setInputFiles(file("invalid-image.png"));
  const invalidResponse = page.waitForResponse(response => response.url().endsWith("/ocr/extract"));
  await dialog.getByRole("button", { name: "Extract details", exact: true }).click();
  assert.equal((await invalidResponse).status(), 422);
  await dialog.getByRole("alert").filter({ hasText: "corrupt" }).waitFor();
  assert.equal(await dialog.getByRole("button", { name: "Use extracted fields" }).count(), 0);
  assert.equal(await dialog.locator(".ocr-preview img").count(), 0);
  await capture(page, "invalid-image-error");
  await page.getByRole("button", { name: "Close dialog", exact: true }).click();
  checks.push("Corrupt image rejected with HTTP 422 and visible error; no broken preview or save");

  for (const [route, heading] of [["/", "Overview"], ["/transactions", "Transactions"], ["/refunds", "Refund Tracker"], ["/disputes", "Disputes"], ["/assistant", "AI Assistant"], ["/analytics", "Payment Analytics"], ["/settings", "Settings"]]) {
    await page.goto(origin + route);
    await page.getByRole("heading", { level: 1, name: heading, exact: true }).waitFor();

    if (route === "/transactions") await page.getByRole("region", { name: "Transactions table, scroll horizontally on smaller screens" }).waitFor();
    if (route === "/settings") await page.getByText("Connected", { exact: true }).waitFor();
    await contained(page);
    await capture(page, `route-${route.slice(1) || "overview"}`);
  }
  assert.equal((await json("/workspace")).transactions.length, before.transactions.length + 1);
  assert.deepEqual(errors, []);
  assert.deepEqual(failures, []);
  checks.push("All seven routes rendered without runtime errors; only one confirmed record added");
  report.completed = true;
  await context.close();
} catch (error) {
  report.completed = false;
  report.error = error.stack;
  for (const context of browser.contexts()) {
    for (const page of context.pages()) {
      await capture(page, "failure-state").catch(() => {});
      report.failureSnapshot = await page.locator("body").ariaSnapshot().catch(() => "Unavailable");
    }
  }
  throw error;
} finally {
  await writeFile(resolve(out, "report.json"), JSON.stringify(report, null, 2));
  await browser.close();
}
console.log(JSON.stringify({ completed: true, browser: report.browser, reference, transactionId: report.transactionId, checks }, null, 2));

// Real CPU retrieval, real FastAPI/Firestore, isolated headless Chrome.
// This test deliberately does not opt into external Gemini requests.
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright";
const origin = (process.env.REFUNDRADAR_BROWSER_ORIGIN || "http://localhost:5173");
const api = (process.env.REFUNDRADAR_BROWSER_API || "http://localhost:8000/api/v1");
const out = resolve(".tools/phase7-browser");
await mkdir(out, { recursive: true });
const json = async path => { const r = await fetch(api + path); assert(r.ok); return r.json(); };
const before = await json("/workspace");
const initialStatus = await json("/assistant/status");
assert(initialStatus.retrieval_ready);
const browser = await chromium.launch({ channel: process.env.REFUNDRADAR_BROWSER_CHANNEL || "chrome", headless: true });
const report = { browser: browser.version(), mockedGemini: false, liveGemini: false, externalOptIn: false, clipboardStub: true, checks: [], pageErrors: [], screenshots: [] };
let page;
async function capture(name) { const path = resolve(out, name + ".png"); await page.screenshot({ path }); report.screenshots.push(path); }
async function ask(question) {
  await page.getByRole("textbox", { name: "Your question", exact: true }).fill(question);
  const response = page.waitForResponse(r => r.url().endsWith("/assistant/ask") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Search local guidance", exact: true }).click();
  const r = await response;
  assert.equal(r.status(), 200);
  const result = await r.json();
  assert.equal(result.external_used, false);
  await page.getByRole("button", { name: "Search local guidance", exact: true }).waitFor();
  return result;
}
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: "reduce" });
  await context.addInitScript(() => Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async text => { window.__testCopiedDraft = text; } } }));
  page = await context.newPage();
  page.on("pageerror", error => report.pageErrors.push(error.message));
  await page.goto(origin + "/assistant");
  await page.getByText(/Local knowledge ready\./).waitFor();
  assert.equal(await page.getByRole("checkbox").isChecked(), false);
  await capture("desktop-empty");
  await page.getByRole("button", { name: "What happens when a UPI beneficiary is not credited?", exact: true }).click();
  const general = await ask(await page.getByRole("textbox", { name: "Your question", exact: true }).inputValue());
  assert.equal(general.mode, "local");
  assert(general.passages.some(p => p.id.startsWith("upi-p2p-2026")));
  assert(general.passages.every(p => p.source_id !== "rbi-tat-2019"));
  const link = page.locator(".assistant-sources details").first().getByRole("link");
  assert((await link.getAttribute("href")).startsWith("https://rbi.org.in/"));
  await capture("desktop-local-sources");
  report.checks.push("Suggested question → real CPU/FAISS retrieval → current effective sources and official citation link");

  const transaction = before.transactions.find(t => t.reference.startsWith("OCR-BROWSER-") && t.failure_context?.domestic === true) || before.transactions[0];
  await page.getByRole("combobox", { name: "Transaction context", exact: true }).selectOption(transaction.id);
  await page.getByRole("combobox", { name: "Help with", exact: true }).selectOption("complaint");
  const specific = await ask("Help prepare a complaint for this failed UPI payment");
  assert(specific.assessment && specific.complaint_draft);
  assert.equal(specific.effective_on, transaction.date);
  assert(specific.passages.some(p => p.source_id === "rbi-tat-2019"));
  await page.getByText("Local deterministic assessment", { exact: true }).waitFor();
  const draft = page.getByRole("textbox", { name: "Editable complaint draft", exact: true });
  await draft.fill((await draft.inputValue()) + "\nReviewed locally in the headless test.");
  await page.getByRole("button", { name: "Copy complaint draft", exact: true }).click();
  await page.getByText("Draft copied. Nothing was sent.", { exact: true }).waitFor();
  assert((await page.evaluate(() => window.__testCopiedDraft)).endsWith("Reviewed locally in the headless test."));
  await page.getByText("Local deterministic assessment", { exact: true }).scrollIntoViewIfNeeded();
  await capture("desktop-assessment");
  report.checks.push("Historical transaction context → deterministic assessment and editable draft; isolated copy handler; no ledger writes");

  for (const width of [375, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    await page.evaluate(() => scrollTo(0, 0));
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await capture(`${width}-composer`);
    await page.locator(".assistant-exchange").last().getByRole("heading", { level: 3 }).scrollIntoViewIfNeeded();
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await capture(`${width}-answer`);
  }
  report.checks.push("Composer and answer layouts rendered without document overflow at 375/768/1024/1440px");

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole("button", { name: "Clear conversation", exact: true }).click();
  assert.equal(await page.locator(".assistant-exchange").count(), 0);
  await page.getByRole("combobox", { name: "Transaction context", exact: true }).selectOption("");
  await page.getByRole("combobox", { name: "Help with", exact: true }).selectOption("explanation");
  const unknown = await ask("How much GST tax refund can I claim?");
  assert.equal(unknown.mode, "insufficient_evidence");
  assert.equal(unknown.passages.length, 0);
  await capture("unsupported-question");
  await page.route("**/assistant/ask", route => route.abort("failed"), { times: 1 });
  await page.getByRole("textbox", { name: "Your question", exact: true }).fill("Explain an ATM failed cash withdrawal");
  await page.getByRole("button", { name: "Search local guidance", exact: true }).click();
  await page.getByRole("alert").waitFor();
  await page.getByRole("button", { name: "Retry locally", exact: true }).click();
  await page.locator(".assistant-exchange").filter({ hasText: "Explain an ATM failed cash withdrawal" }).waitFor();
  await capture("retry-local-recovery");
  report.checks.push("Clear conversation, unsupported-question abstention, transport error and local retry recovery");
  assert.deepEqual(await json("/workspace"), before);
  assert.deepEqual(report.pageErrors, []);
  report.checks.push("Entire Firestore-backed workspace unchanged; no browser runtime exceptions");
  report.completed = true;
  await context.close();
} catch (error) {
  report.completed = false;
  report.error = error.stack;
  if (page) { await capture("failure").catch(() => {}); report.failureSnapshot = await page.locator("body").ariaSnapshot().catch(() => "Unavailable"); }
  throw error;
} finally {
  await writeFile(resolve(out, "report.json"), JSON.stringify(report, null, 2));
  await browser.close();
}
console.log(JSON.stringify({ completed: true, browser: report.browser, checks: report.checks, liveGemini: false }, null, 2));

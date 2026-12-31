// Explicit, bounded live verification. Requires user-confirmed unbilled settings.
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright";
const origin = "http://localhost:5173";
const api = "http://localhost:8000/api/v1";
const folder = resolve(".tools/phase7-live-browser");
await mkdir(folder, { recursive: true });
const get = async path => { const response = await fetch(api + path); assert(response.ok); return response.json(); };
assert.equal((await get("/assistant/status")).generation_enabled, true, "Private key and confirmed unbilled settings are required");
const before = await get("/workspace");
const tx = before.transactions.find(t => t.reference.startsWith("OCR-BROWSER-") && t.failure_context?.domestic === true);
assert(tx, "Synthetic supported-case record from Phase 6 is required");
const browser = await chromium.launch({ channel: "chrome", headless: true });
const report = { genuineGemini: true, model: "gemini-3.1-flash-lite", browser: browser.version(), calls: [], pageErrors: [], screenshots: [], clipboardStub: true };
let page;
async function screenshot(name) { const path = resolve(folder, name + ".png"); await page.screenshot({ path }); report.screenshots.push(path); }
async function ask(question) {
  await page.getByRole("textbox", { name: "Your question", exact: true }).fill(question);
  const consent = page.getByRole("checkbox");
  await consent.check();
  const pending = page.waitForResponse(r => r.url().endsWith("/assistant/ask") && r.request().method() === "POST", { timeout: 45000 });
  await page.getByRole("button", { name: "Ask with Gemini", exact: true }).click();
  const response = await pending;
  assert.equal(response.status(), 200);
  const answer = await response.json();
  report.calls.push(answer);
  assert.equal(await consent.isChecked(), false);
  return answer;
}
function validate(answer) {
  assert.equal(answer.mode, "gemini", answer.generation_error || "No generated answer");
  assert.equal(answer.external_used, true);
  assert(answer.generated.length > 0);
  for (const paragraph of answer.generated) {
    const passage = answer.passages.find(p => p.id === paragraph.passage_id);
    assert(passage && passage.text.includes(paragraph.quote));
    assert(new URL(passage.url).hostname.endsWith("rbi.org.in"));
    assert(passage.effective_from <= answer.effective_on);
    assert(!passage.effective_to || passage.effective_to >= answer.effective_on);
  }
}
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: "reduce" });
  await context.addInitScript(() => Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async text => { window.__copied = text; } } }));
  page = await context.newPage();
  page.on("pageerror", error => report.pageErrors.push(error.message));
  await page.goto(origin + "/assistant");
  await page.getByText(/Optional Gemini:/).waitFor();
  const general = await ask("Explain the conditions for reversal when a UPI beneficiary is not credited.");
  validate(general);
  await page.locator(".assistant-exchange").last().scrollIntoViewIfNeeded();
  await screenshot("general-generated-citations");
  await page.getByRole("combobox", { name: "Transaction context", exact: true }).selectOption(tx.id);
  const explanation = await ask("Explain the local assessment for this synthetic UPI transaction.");
  validate(explanation);
  assert.equal(explanation.assessment.eligibility, "supported");
  assert.equal(explanation.assessment.estimated_compensation_paise, 10000);
  assert.equal(explanation.assessment.principal_paise, 210025);
  const official = await get(`/regulatory/transactions/${tx.id}/evaluation`);
  assert.deepEqual(explanation.assessment, official);
  await page.locator(".assistant-exchange").last().getByText("Local deterministic assessment", { exact: true }).scrollIntoViewIfNeeded();
  await screenshot("transaction-explanation");
  await page.getByRole("combobox", { name: "Help with", exact: true }).selectOption("complaint");
  const complaint = await ask("Help review a complaint for this synthetic failed UPI payment.");
  validate(complaint);
  assert(complaint.complaint_draft.includes(tx.reference));
  assert(complaint.complaint_draft.includes("Not sent"));
  const editor = page.getByRole("textbox", { name: "Editable complaint draft", exact: true });
  await editor.fill((await editor.inputValue()) + "\nReviewed in the live verification.");
  await page.getByRole("button", { name: "Copy complaint draft", exact: true }).click();
  await page.getByText("Draft copied. Nothing was sent.", { exact: true }).waitFor();
  assert((await page.evaluate(() => window.__copied)).endsWith("Reviewed in the live verification."));
  await editor.scrollIntoViewIfNeeded();
  await screenshot("complaint-assistance");
  // A fourth consented attempt exercises our local limiter, not Google's quota.
  const limited = await ask("Explain the conditional payment reversal framework again.");
  assert.equal(limited.mode, "local");
  assert.equal(limited.external_used, false);
  assert.match(limited.generation_error, /Local AI request limit/);
  assert(limited.passages.length && limited.assessment && limited.complaint_draft);
  await page.locator(".assistant-exchange").last().getByText(limited.generation_error, { exact: true }).scrollIntoViewIfNeeded();
  await screenshot("local-rate-limit-fallback");
  report.rateLimitBlockedWithoutProviderCall = true;
  assert.deepEqual(await get("/workspace"), before);
  assert.deepEqual(report.pageErrors, []);
  report.workspaceUnchanged = true;
  report.completed = true;
  await context.close();
} catch (error) {
  report.completed = false;
  report.error = error.message;
  if (page) await screenshot("failure").catch(() => {});
  throw error;
} finally {
  await writeFile(resolve(folder, "report.json"), JSON.stringify(report, null, 2));
  await browser.close();
}
console.log(JSON.stringify({ completed: report.completed, genuineGeneratedResponses: report.calls.filter(c => c.mode === "gemini").length, validatedCitations: report.calls.reduce((sum, c) => sum + c.generated.length, 0), rateLimitBlockedWithoutProviderCall: report.rateLimitBlockedWithoutProviderCall, workspaceUnchanged: report.workspaceUnchanged }, null, 2));

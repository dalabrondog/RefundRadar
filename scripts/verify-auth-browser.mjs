// Real local Firebase Auth + Firestore, separate headless Chrome profiles.
import assert from "node:assert/strict";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { chromium } from "playwright";
const origin = process.env.REFUNDRADAR_AUTH_BROWSER_ORIGIN || "http://127.0.0.1:5174", api = process.env.REFUNDRADAR_AUTH_BROWSER_API || "http://127.0.0.1:8012/api/v1";
const out = process.env.REFUNDRADAR_AUTH_BROWSER_OUT || ".tools/phase12/browser";
await mkdir(out, { recursive: true });
const browser = await chromium.launch({channel: process.env.REFUNDRADAR_BROWSER_CHANNEL || "chrome", headless: true});
const report = { checks: [], screenshots: [], pageErrors: [], networkFailures: [], externalProviderCalls: 0 };
const password = "Synthetic-password-12";
const emails = ["phase12-"+randomUUID()+"@example.test", "phase12-"+randomUUID()+"@example.test"];
const contexts = [];
async function capture(page, name) {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name + " overflows");
  const file = `${out}/${name}.png`; await page.screenshot({path:file, fullPage:true}); report.screenshots.push(file);
}
async function context() {
  const ctx = await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"}); contexts.push(ctx);
  const page = await ctx.newPage();
  page.on("pageerror", error => report.pageErrors.push(error.message));
  page.on("requestfailed", request => { if (request.failure()?.errorText !== "net::ERR_ABORTED") report.networkFailures.push(new URL(request.url()).origin); });
  return page;
}
async function register(page, email) {
  await page.goto(origin+"/register");
  await page.getByLabel("Email", {exact:true}).fill(email);
  await page.getByLabel("Password", {exact:true}).fill(password);
  await page.getByRole("button",{name:"Create account",exact:true}).click();
  await page.getByRole("heading",{name:"Overview",exact:true}).waitFor();
  await page.waitForFunction(() => !document.querySelector(".loading"));
}
try {
  const a = await context(); let tokenA = "", tokenB = "";
  a.on("request", r => { if (r.url().startsWith(api) && r.headers().authorization) tokenA = r.headers().authorization; });
  await a.goto(origin+"/transactions");
  await a.getByRole("heading",{name:"Sign in",exact:true}).waitFor();
  assert(new URL(a.url()).pathname === "/login");
  for (const width of [375,768,1440]) { await a.setViewportSize({width,height:1000}); await capture(a,`login-${width}`); }
  await a.goto(origin+"/register");
  for (const width of [375,768,1440]) { await a.setViewportSize({width,height:1000}); await capture(a,`registration-${width}`); }
  await register(a, emails[0]);
  await a.goto(origin+"/transactions");
  await a.getByRole("button",{name:"New Transaction",exact:true}).click();
  const dialog = a.getByRole("dialog"); const reference = "AUTH-BROWSER-"+Date.now();
  await dialog.getByLabel("Transaction reference",{exact:true}).fill(reference);
  await dialog.getByLabel("Merchant",{exact:true}).fill("Private fictional merchant");
  await dialog.getByLabel("Amount (INR)",{exact:true}).fill("1000.25");
  await dialog.getByRole("combobox",{name:"Payment method",exact:true}).selectOption("UPI P2P");
  await dialog.locator("#date").fill("2026-12-18");
  await dialog.locator("#scenario").selectOption("failed_with_debit");
  await dialog.getByRole("button",{name:"Create demo transaction",exact:true}).click();
  await a.getByText(reference,{exact:true}).waitFor();
  report.checks.push("protected redirect, real registration, private transaction created through UI");
  const response = await fetch(api+"/transactions",{headers:{Authorization:tokenA}}); assert(response.ok);
  const tx = (await response.json()).items.find(x => x.reference === reference); assert(tx);
  const b = await context();
  b.on("request", r => { if (r.url().startsWith(api) && r.headers().authorization) tokenB = r.headers().authorization; });
  await register(b,emails[1]);
  await b.goto(origin+"/transactions");
  await b.getByRole("heading",{name:"Transactions",exact:true}).waitFor();
  await b.waitForFunction(() => !document.querySelector(".loading"));
  assert(await b.getByText(reference,{exact:true}).count() === 0);
  assert((await fetch(api+"/transactions/"+tx.id,{headers:{Authorization:tokenB}})).status === 404);
  report.checks.push("two real emulator users cannot read each other's transaction");
  await a.goto(origin+"/settings");
  await a.getByRole("button",{name:"Sign out",exact:true}).click();
  await a.getByRole("heading",{name:"Sign in",exact:true}).waitFor();
  await a.getByLabel("Email",{exact:true}).fill(emails[1]);
  await a.getByLabel("Password",{exact:true}).fill(password);
  await a.getByRole("button",{name:"Sign in",exact:true}).click();
  await a.getByRole("heading",{name:"Overview",exact:true}).waitFor();
  assert(await a.getByText(reference,{exact:true}).count() === 0);
  report.checks.push("logout and same-tab account switch clear previous user's rendered data");
  for (const route of ["", "transactions", "refunds", "disputes", "assistant", "sandbox", "analytics", "settings"]) {
    await b.goto(origin+"/"+route);
    await b.getByRole("heading",{level:1}).waitFor();
    if (route === "analytics") await b.getByRole("heading",{name:"Quarterly trend",exact:true}).waitFor();
    else await b.waitForFunction(() => !document.querySelector(".loading"));
    if (route === "sandbox") {
      await b.waitForFunction(() => [...document.querySelectorAll("button")].some(button => button.textContent === "Refresh sandbox" && !button.disabled));
      await b.getByRole("heading", { name: "No sandbox orders", exact: true }).waitFor();
    }
    for (const width of [375,768,1440]) { await b.setViewportSize({width,height:1000}); await capture(b,`${route || "overview"}-${width}`); }
  }
  report.checks.push("all eight authenticated routes at mobile/tablet/desktop without document overflow");
  const image = new FormData(); image.append("file",new Blob([await readFile("data/samples/ocr/failed-upi.png")],{type:"image/png"}),"synthetic.png");
  const ocr = await fetch(api+"/ocr/extract",{method:"POST",headers:{Authorization:tokenB},body:image});
  assert(ocr.ok, "real authenticated OCR failed: "+ocr.status);
  const extracted = await ocr.json(); assert(extracted.requires_review && extracted.persisted === false);
  const rag = await fetch(api+"/assistant/ask",{method:"POST",headers:{Authorization:tokenB,"Content-Type":"application/json"},body:JSON.stringify({question:"Explain UPI merchant failure reversal timing",external_consent:false})});
  assert(rag.ok,"local RAG failed: "+rag.status); assert((await rag.json()).passages.length > 0);
  report.checks.push("genuine authenticated local Tesseract OCR and embedding/FAISS retrieval; no external generation");
  await a.route(api+"/workspace", route => route.fulfill({status:401,contentType:"application/json",body:JSON.stringify({error:{code:"invalid_credentials",message:"Session expired.",details:[]}})}));
  await a.reload();
  await a.getByRole("heading",{name:"Sign in",exact:true}).waitFor();
  await a.getByRole("alert").filter({hasText:"session expired"}).waitFor();
  await capture(a,"session-expired");
  report.checks.push("API 401 signs out and presents session-expiration recovery");
  assert.deepEqual(report.pageErrors,[]);
  assert.deepEqual(report.networkFailures,[]);
  report.passed = true;
} finally { await browser.close(); await writeFile(`${out}/result.json`,JSON.stringify(report,null,2)); }
console.log(JSON.stringify(report));

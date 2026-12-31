# Phase 1 command record

## Phase 9 additions

Resumed after interruption, 27 December 2026: inspected existing Phase 9 files/evidence and preserved the completed implementation. Copied previous generated evidence to `.tools/phase9-before-resume-20261227-184008`. All services had stopped; the latest verified backup was newer than `.emulator-data`. Executed `npm.cmd run emulators:restore -- .emulator-backups/2026-12-27T11-55-15-644Z`, restarted one-worker Uvicorn on 8000 and Vite on 5173. Exact saved-proof comparisons retained 15 internal transactions and 5 sandbox orders; dataset checksum remained unchanged. No reingestion or fresh download was needed.

Fresh complete verification: backend pytest with explicit emulator/restored-proof variables → **306 passed in 30.91s**; frontend test → **62 passed in 10.52s**, typecheck/lint/build all passed. Executed `backend/.venv/Scripts/python.exe backend/scripts/verify_pulse_sources.py` and `npm.cmd run verify:analytics-browser` successfully. Independently parsed the downloaded CSV again: 31 Karnataka rows, exact count/value precision and full license text. Browser checks used actual data; only deliberate failure-state tests injected failed requests. Services remain running. No application implementation or processed dataset was overwritten; no Phase 10 or Git action.

Read the user's Phase 9 attachment and current architecture/design/agent guidance. Reviewed the official PhonePe GitHub repository, README, data hub, metric definitions and original CDLA-Permissive-2.0 license. Queried the official Git tree, verified it was not truncated, and pinned `1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c`. Used a sparse blob-filtered checkout of the two transaction subtrees only (plus root docs/license); no user/merchant/top-N payloads were fetched.

Executed from root:

```powershell
git clone --filter=blob:none --no-checkout --depth 1 https://github.com/PhonePe/pulse.git .tools/phonepe-source
# Inside that new cache: sparse-checkout set data/aggregated/transaction data/map/transaction
# Then checkout --detach at the pinned revision.
backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py --fetch
backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py
backend/.venv/Scripts/python.exe backend/scripts/verify_pulse_sources.py
npm.cmd run verify:analytics-browser
```

Actual source coverage: 2,590 JSON files / 3,419,800 source bytes; 2018 Q1–2026 Q3 (35 quarters), 36 states/UTs, 28,700 aggregate rows and 3,884 category rows. The offline rebuild was byte-identical; processed SHA-256 `f074e7959d2845eb418170bbe1235bcd6798c3d92a97d8b5479a09e95810659d`. Retrieval time remains the original fetch receipt, not each offline processing time. All 2,590 source hashes were independently checked. National/state/category/district count reconciliation passed. District/state monetary residuals above INR 0.01 occur in 205 state-quarters, maximum INR 0.304378; values were retained and documented.

Complete final backend command from backend: `$env:REFUNDRADAR_TEST_EMULATOR='127.0.0.1:8080'; $env:REFUNDRADAR_RESTORED_PROOF='../.emulator-backups/export-proof.json'; .venv/Scripts/python.exe -m pytest -q` → **306 passed in 57.71s, no skips**. Earlier complete run also passed 306 in 34.92s; the final run includes the comparison national-ID rejection check. From frontend, `npm.cmd run test; npm.cmd run typecheck; npm.cmd run lint; npm.cmd run build` → **62 passed in 11.09s; typecheck, lint and build passed**. Initial new-test Escape/selector typing failures were corrected before success.

Actual headless Chrome used real processed data/APIs, with only intentional error-state request failures injected. Verified displayed source statistics, year/quarter/state/metric changes, all historical points, tooltips/focus/Escape, comparison validation, sorting/pagination, CSV/license downloads and 375/768/1024/1440px rendered screenshots. Fixed a mobile grid min-content overflow; no document overflow or page exceptions remain. CSV independently parsed to 31 Karnataka districts and exact source totals/decimals/license. Public analytics works during an injected workspace-only outage. Internal workspace and all genuine sandbox records remained unchanged. Browser requests for analytics were localhost-only; no external Gemini or payment API was triggered.

Versions inspected locally: Python 3.14.3, FastAPI 0.168.3, Pydantic 2.14.4, Uvicorn 0.58.0, requests 2.34.2, Firestore client 2.34.3, Node 24.14.1 and npm 11.11.0. Existing frontend React/TypeScript/Vite/Tailwind/Router and Playwright were reused. No new dependency or system software was installed and dependency locks were unchanged. Documentation lists precise frontend versions and files. Restarted the existing one-worker backend after code/data changes; kept Vite, backend and Firestore Emulator running. No billing, deployment, commit/push or Phase 10 work.

## Phase 8 additions

Genuine completion supersedes the earlier no-credential state below. Checked only configuration booleans/prefixes, enabled the existing private Test configuration and restarted one-worker Uvicorn. Headless Chrome used real Standard Checkout and Razorpay's official Test Mode mock bank (Success/Failure), without request interception or callback replacement. Executed `node scripts/verify-sandbox-live.mjs`, the explicit --test-balance-only / --resume-success=LOCAL_ORDER_ID / --full-only paths, and `backend/.venv/Scripts/python.exe backend/scripts/verify_sandbox_records.py`. Actual result: three API-confirmed processed refunds (₹3 + ₹7, separate full ₹10), genuine captured/failed payments, repeated order/refund UUIDs, invalid signatures and duplicate/older signed local replay checked. Fresh Firestore reads and backend restart retained five sandbox orders, receipts and the unchanged 15-transaction internal snapshot. No genuine internet webhook delivery is claimed.

Fixed live-discovered native dialog interception of hosted checkout and pending-inclusive amount_refunded double-counting; added regressions. Latest full suite with explicit emulator/restored proof: **284 backend passed in 49.78s, no skips**. An earlier concurrent run had 283 passed/one emulator RPC deadline failure; the final isolated rerun passed. Frontend: **54 passed in 12.70s; typecheck/lint/build passed**. Ran `npm.cmd run verify:sandbox-browser` against an isolated fake-provider/real-Firestore fixture: all flows/four widths passed, separately labelled from genuine evidence. Re-rendered all eight normal app routes and processed refund details at desktop/mobile; no page exceptions. The final screenshot check initially had a PowerShell Unicode pipe selector mismatch; an ASCII regex corrected the verification script without changing UI copy.

Executed `npm.cmd run emulators:export`: exit 0, verified metadata at `.emulator-backups/2026-12-27T11-55-15-644Z`. Normal services remain running; isolated mock-browser fixture data was removed. Genuine evidence is ignored under `.tools/phase8-live/`. Secrets remain backend-only; no live keys, billing, paid credits, bank account, commit/push or Phase 9.

Final exact-secret scan: 179 source/docs/log/build/evidence files checked, zero configured secret leaks; .env ignore rules and Test key prefix verified. Final localhost checks: frontend HTTP 200, backend health OK, storage available, sandbox enabled/credentials configured/test_mode_only=true; ports 5173, 8000, 8080 and emulator UI 4000 listening.

Implemented with existing requests 2.34.2, now explicitly declared in requirements.in; no new payment SDK/UI/system dependency. Ran uv pip compile backend/requirements.in -o backend/requirements.txt and uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt. Lock synchronized, 85 packages checked.

Final complete backend run from backend: `$env:REFUNDRADAR_TEST_EMULATOR='127.0.0.1:8080'; $env:REFUNDRADAR_RESTORED_PROOF='../.emulator-backups/export-proof.json'; .venv/Scripts/python.exe -m pytest -q` → **282 passed in 28.25s, no skips**. An earlier run used the wrong restored-proof variable and reported 277 passed/1 skipped; corrected before the final run.

From frontend: npm.cmd run test; npm.cmd run typecheck; npm.cmd run lint; npm.cmd run build → **53 passed in 12.16s; typecheck/lint/build passed**. Initial new-test selector/type errors were fixed before these results.

Ran backend/.venv/Scripts/python.exe backend/tests/sandbox_browser_fixture.py (isolated loopback 8001 test workspace), then node scripts/verify-sandbox-browser.mjs: actual Chrome/React/FastAPI/Firestore, mocked provider/hosted checkout, partial/full/excessive refunds, failed payment, signed replay duplicates/older event and four responsive widths passed. Inspected rendered screenshots. Evidence: ignored .tools/phase8-browser/report.json. This is not genuine Razorpay verification. Main development services remain on 5173/8000/8080; genuine provider credentials are pending personal setup. No live/payment/bank/billing/Git action.

## Phase 7 additions

Final live-completion commands: authenticated SDK model metadata lookup (name/actions only, no key output); backend stop/start with its existing private environment; backend/.venv/Scripts/python.exe backend/scripts/verify_gemini.py; npm.cmd run verify:assistant-live; full backend pytest with emulator/restored-proof opt-in; frontend test/typecheck/lint/build; exact-secret audit and localhost service checks. **243 backend passed in 22.01s, no skips; 47 frontend passed in 12.42s; typecheck/lint/build passed.** The live browser used no Gemini fixtures: three successful provider responses with six validated citations, followed by a local limiter refusal without dispatch. The SDK verifier separately succeeded with two validated citations. Initial schema failures are documented rather than counted as successes. A final 120-artifact secret scan found no leaked key values; .env stays ignored. No billing/credit changes or Phase 8 work.

Genuine completion follow-up: the user privately configured the backend key and confirmed Free tier/no billing. Restarted Uvicorn, checked authenticated model metadata, fixed the live-discovered response_schema conversion problem by using response_json_schema, and executed backend/.venv/Scripts/python.exe backend/scripts/verify_gemini.py successfully (two validated citations). Executed npm.cmd run verify:assistant-live: three genuine browser-generated responses / six validated citations; fourth request locally blocked with evidence/assessment/draft retained; full Firestore snapshot unchanged. No paid model/tools/billing action. Private-key exact-value scans report only booleans/file names, never key content. Earlier no-key statements below are historical, superseded by this follow-up.

Final checks: **243 backend passed in 26.09s, no skips; 47 frontend passed in 11.88s; typecheck, lint and build passed.** The credential-gated genuine verifier refused to call Gemini, as expected with no configured key. Its code is backend/scripts/verify_gemini.py. No external AI success is claimed.

Consulted current official Gemini documentation, pricing, key flow, SDK/structured output, Sentence Transformers installation/model card and PyPI wheel metadata. Confirmed Windows AMD64/Python 3.14 wheels before adding official google-genai 3.12.0, sentence-transformers 6.3.0 and faiss-cpu 1.16.1. The lock resolved PyTorch 2.16.0 CPU-compatible Windows wheels and Transformers 5.27.1. No system-level install, credentials, paid/billing action or model API request was performed.

Executed from root:

```powershell
uv pip compile backend/requirements.in -o backend/requirements.txt
uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt
backend/.venv/Scripts/python.exe backend/scripts/build_rag.py --download-model
backend/.venv/Scripts/python.exe backend/scripts/evaluate_rag.py
npm.cmd run verify:assistant-browser
```

The pinned public safetensors model downloaded successfully, 22 reviewed catalog-paraphrase chunks were embedded locally, and FAISS retrieval ran on CPU. Real labelled evaluation: 10 answerable and 5 unsupported cases; Hit@1=0.90, Hit@4/Recall@4=1.00, MRR@4=0.95. These small scoped metrics and source/interval citation checks do not establish Gemini factual correctness. Initial full suite: 240 backend / 47 frontend tests passed, including original tests. Further SDK-boundary tests/final counts are recorded in AI-RAG.md. Run frontend test/typecheck/lint/build and backend pytest with the same explicit emulator/proof settings shown below. The separate headless Chrome Assistant test used real retrieval/FastAPI/Firestore, no Gemini fixture or external opt-in; copy handling was isolated from the user's clipboard. All four widths passed overflow checks; the entire workspace snapshot stayed unchanged. Gemini remains unconfigured/disabled, so live generation is not claimed. No Phase 8, commit or push.

## Phase 6 additions

Added pytesseract, opencv-python-headless, Pillow and python-multipart; compiled/synchronized backend/requirements.txt with uv. Downloaded/hashed the official installer; the user completed installation manually. Verified C:\Program Files\Tesseract-OCR\tesseract.exe --version and --list-langs, configured its absolute path in ignored backend/.env and restarted Uvicorn. No PATH modification or reinstall. Generated the original synthetic image dataset, ran its 24-case real evaluation, installed root dev-only Playwright and ran headless installed Chrome without touching the user's active browser. Backend restart/full snapshot equality and direct Firestore verification passed. Exported a verified local backup (exit 0). See OCR-PIPELINE.md for results and limitations.

Executed from root (or the specified directory):

```powershell
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --version
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --list-langs
backend/.venv/Scripts/python.exe data/samples/ocr/generate.py
backend/.venv/Scripts/python.exe backend/scripts/evaluate_ocr.py
npm.cmd install --save-dev playwright
npm.cmd run verify:ocr-browser
npm.cmd run emulators:export
# backend directory; proof is an already exported/imported isolated Phase 5 workspace
$env:REFUNDRADAR_TEST_EMULATOR='127.0.0.1:8080'
$env:REFUNDRADAR_RESTORED_PROOF=(Resolve-Path '../.emulator-backups/export-proof.json').Path
.venv/Scripts/python.exe -m pytest -q
# frontend directory
npm.cmd run test
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
```

Full backend: 218 passed, no skips. Frontend: 42 passed. Typecheck, lint and build passed. Root tooling retains the previously documented seven moderate transitive Firebase CLI audit findings; no forced breaking downgrade was applied. Vite, FastAPI and the emulator remain running. No Git mutations, paid/cloud activation or Phase 7 work.

Current Phase 5 commands, dependencies, test results and actual restart/export/import evidence are in [FIRESTORE.md](FIRESTORE.md). Executed root npm install/audit, uv pip compile/sync, emulator start/export/restore, actual Ctrl+C export-on-exit/import, backend pytest with explicit emulator/proof variables and frontend test/typecheck/lint/build. Backend process restart and full snapshot comparisons were performed. The first raw CLI export hit a Windows shutdown assertion after completion; its data was independently imported and verified. The corrected Promise-based backup helper subsequently exited 0. No live cloud or Git mutation commands were run.

Run from the repository root unless a working directory is specified. File creation and template edits were performed with a Python pathlib script piped from a PowerShell here-string into `backend/.venv/Scripts/python.exe -`.

## Inspection

```powershell
Get-Location
Get-ChildItem -Force
rg --files -g AGENTS.md
python --version
node --version
npm --version
npm.cmd --version
git --version
py --version
py -c "import sys; print(sys.version); print(sys.executable)"
py list
uv --version
Get-Command python,py,uv -ErrorAction SilentlyContinue
Get-NetTCPConnection -LocalPort 5173,8000 -ErrorAction SilentlyContinue
```

`python` failed through the Store alias, `npm` was blocked by execution policy, and `py -3.14` could not select the uv-managed runtime. No existing files or agent instructions were found. Used the virtual environment executable after creating it with uv.

## Scaffold and dependencies

```powershell
npm.cmd create vite@latest frontend -- --template react-ts --no-interactive
uv venv --python 3.14 backend/.venv
# frontend working directory
npm.cmd install react-router-dom tailwindcss @tailwindcss/vite
npm.cmd install
# repository root
uv pip compile backend/requirements.in -o backend/requirements.txt
uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements.txt
uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt
```

The first compile attempt preceded successful file creation and reported a missing requirements.in; it was rerun after creating files. The initial backend test run passed with an upstream warning about httpx. The test dependency was updated to the installed Starlette version's preferred httpx2, then requirements were recompiled and synchronized.

## Checks and local servers

For the current Phase 4 command record and executed results, see [PHASE4-VERIFICATION.md](PHASE4-VERIFICATION.md). The command history below is retained from Phase 1.

```powershell
# backend
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run dev
# repository root, with servers running
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/info
Invoke-WebRequest http://localhost:8000/api/v1/health -Headers @{Origin='http://localhost:5173'} -UseBasicParsing
Invoke-WebRequest http://localhost:5173 -UseBasicParsing
```

Additional reads inspected generated template/configuration files, installed dependency versions and Starlette's TestClient import behavior. A browser verification attempt failed because the browser access host was unavailable. No Git mutation commands were executed.

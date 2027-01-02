# Local screenshot OCR — Phase 6

## Current acceptance status

Phase 13B follow-up: OCRService runs preprocessing and recognition as sequential disposable processes under one total deadline; the first exits before Tesseract starts, so native image buffers cannot remain resident alongside recognition. Upload admission bounds multipart buffering, and OCR/RAG share a native-work semaphore with retryable 429 responses. RGB/alpha/grayscale buffers are tiled; still WebP uses existing OpenCV after validation to avoid a retained animation canvas, with reliable EXIF and alpha preserved. Standard WebP headers are dimension-checked before allocation. Accepted formats, 4 MiB/12 MP limits, review and deadlines are preserved. Six-layout reevaluation remains 35/43 auto fields with zero false positives. See [Railway readiness](RAILWAY-DEPLOYMENT.md) for the stronger authenticated maximum-input measurements and pending Linux cgroup gate. Native Tesseract/private configuration were not changed.

Phase 6 is complete, verified on 27 December 2026 with real Tesseract, local Firestore and a separate headless Chrome process. Uploads remain editable drafts until explicit confirmation. No fabricated recognition or production fallback is used. All services remain local and Phase 7 is not started.

## Flow and architecture

New Transaction → choose/drop fictional image → preview → Extract details → review candidate fields and uncertainty → Use extracted fields → correct the form → explicitly choose payment outcome/account debit and optional failure facts → confirm review → existing POST /api/v1/transactions.

The upload endpoint does not call the ledger or Firestore. Extraction cannot create a transaction. The existing atomic repository, independent payment/refund/dispute states, integer-paise amounts, idempotency receipts and regulatory engine remain authoritative. The browser confirmation is a workflow guard, not an authentication boundary: this local prototype's normal transaction API remains available directly.

Modules: app/api/v1/ocr.py (HTTP), app/core/upload_limit.py (multipart body cap), app/services/ocr.py (bounded worker lifecycle), ocr_worker.py (private JSON protocol), ocr_pipeline.py (decoding/preprocessing/Tesseract), ocr_parser.py (labelled-text parsing), app/models/ocr.py (response schemas). Frontend ScreenshotUpload.tsx and NewTransaction.tsx share src/lib/api.ts. No extra frontend library was added.

Change inventory: backend requirements/configuration/main/system metadata and additive ledger reported_time; the OCR modules above; backend/tests/test_ocr.py and additive-schema restore proof normalization; frontend models/ocr.ts, ScreenshotUpload.tsx, ocr.test.tsx, NewTransaction.tsx, TransactionDetails.tsx, API client, transaction types/adapters, workspace interaction tests and CSS; original data/samples/ocr images/generator/labels/evaluation.json; backend/scripts/evaluate_ocr.py; root scripts/verify-ocr-browser.mjs and Playwright package/lock; .gitignore, .env.example, README.md, PROJECT.md, ARCHITECTURE.md, ROADMAP.md, AGENTS.md, DESIGN.md and COMMANDS.md. The Firestore adapter contention correction is described below. Ignored .tools scripts/screenshots are local verification evidence, not runtime dependencies.

## Software and Windows configuration

Python virtualenv packages: pytesseract 0.3.13, opencv-python-headless 5.1.0.95, Pillow 13.0.0, python-multipart 0.0.37 and transitive NumPy 2.5.5; exact pins are in backend/requirements.txt. Tesseract is separate software, not installed by pip.

Follow the [official installation documentation](https://tesseract-ocr.github.io/tessdoc/Installation.html) and its [linked Windows maintainer page](https://github.com/stweil/tesseract/wiki). Install English traineddata; no PATH change is required. The downloaded official Windows asset is ignored under .tools/tesseract-installer.exe. Its SHA256 matched the GitHub release digest: 094084a2c183be3b2d834ae5e15a942ebb85695ea164b1364e50d650c931d7e8. Windows reports it as unsigned. The user completed installation manually; no reinstall was performed. Do not bypass Windows approval prompts.

Verified executable: C:\Program Files\Tesseract-OCR\tesseract.exe. Version: tesseract v5.5.6.20261219 / Leptonica 1.87.0. --list-langs reports eng and osd; C:\Program Files\Tesseract-OCR\tessdata\eng.traineddata exists (4,113,088 bytes). The ignored backend/.env uses this exact executable; system PATH was not modified.

Set backend/.env (never VITE_):

```dotenv
REFUNDRADAR_TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe
REFUNDRADAR_OCR_TIMEOUT_SECONDS=12
```

The default executable path is ../.tools/tesseract/tesseract.exe relative to backend. An absolute path or the literal tesseract (resolved from existing PATH) also works. Restart the backend after changing .env. Verify:

```powershell
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --version
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --list-langs
Invoke-RestMethod http://localhost:8000/api/v1/ocr/status
```

Keep the existing three terminals: root npm.cmd run emulators, backend .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000, frontend npm.cmd run dev -- --host localhost --port 5173. No billing, credentials, cloud OCR or production Firestore.

## API and bounds

- GET /api/v1/ocr/status: local executable/English model availability and version; independent of /health and /storage.
- POST /api/v1/ocr/extract: multipart file plus optional strategy auto/original/contrast/threshold. Returns text, per-line confidence, structured fields, attempt metrics, dimensions/format, selected strategy, warnings, requires_review=true and persisted=false.
- 4 MiB image bytes; total multipart request capped at 4 MiB + 64 KiB before parsing, including streamed bodies. The route reads at most image limit + one byte and closes the upload.
- Actual Pillow format must be PNG/JPEG/WebP regardless of filename/MIME. Still images only, at least 100×80, maximum 5000 per edge and 12 million pixels. Corrupt/truncated/decompression-bomb/unsupported images fail explicitly.
- One admitted OCR upload, one shared OCR/RAG native-work slot and one Uvicorn worker. Preprocessing exits before the recognition worker starts. Each Tesseract pass has a four-second timeout; both worker phases share a configurable 12-second total default limit, including startup. Parent-owned scratch and process trees are cleaned on timeout. Excess concurrency returns 429; invalid images 422, unsupported 415, oversized 413, unavailable engine 503 and timeout 504.
- Browser OCR requests allow 20 seconds; normal API requests retain their five-second timeout. Multipart Content-Type is set by the browser, including its boundary.

## Preprocessing and parsing

The original pass normalizes reliable EXIF orientation and composites alpha onto white. Contrast mode converts to grayscale, enlarges small images at most 2× toward 1400px width within the pixel budget, applies CLAHE (clip limit 2, 8×8 tiles), then a 3px median filter. Threshold mode adds Otsu binarization. Auto compares original and contrast using recognized field coverage, then mean line confidence. Different plausible readings across passes are withheld as ambiguous, not silently selected. Arbitrary deskew/rotation is not guessed. See [OpenCV thresholding](https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html) and [pytesseract usage/timeout documentation](https://pypi.org/project/pytesseract/).

The parser supports explicit labelled amount, currency, reference/UTR/RRN, merchant/recipient, method, date/time and payment status. Money uses validated decimal strings and integer arithmetic; no floating-point rounding or currency conversion. Unconfirmed/non-INR currency withholds the amount. ISO/named-month dates are preferred; numeric day/month alternatives are ambiguous when both are valid. Generic UPI or Card does not establish its subtype. Conflicts, missing fields and recognition below 75 are labelled separately. Scores describe OCR recognition, not correctness or evidence strength. Unlabelled/unsupported layouts may require entirely manual entry.

The form always requires an explicit simulation outcome after applying OCR; it never infers debit or eligibility. Unknown failure facts stay unknown. Optional reported_time is validated HH:MM:SS metadata without an assumed timezone; it is displayed as unverified and does not drive events, the simulator clock or regulatory calculations. Existing records default to null; no migration is required.

## Dataset and evaluation

data/samples/ocr contains six original fictional images: successful UPI, failed UPI, debit card, blur, low contrast and missing details; invalid-image.png deliberately contains text. No customer receipt or proprietary interface was copied. generate.py uses locally available Segoe UI with Pillow. labels.json contains 43 expected fields across six images; absent fields are checked for false positives.

Run from the root after configuring Tesseract:

```powershell
backend/.venv/Scripts/python.exe data/samples/ocr/generate.py
backend/.venv/Scripts/python.exe backend/scripts/evaluate_ocr.py
```

The evaluator runs original, contrast, threshold and auto (24 image/strategy cases), writes evaluation.json with expected/actual/state/outcome per field, correct/incorrect/missing counts, false positives and processing durations. Missing or ambiguous values count against accuracy; failed images count as missing and are excluded from timing averages. It exits 2 when the engine is unavailable and writes no invented metrics. Six controlled layouts cannot establish real-world accuracy. Preprocessing is not assumed to improve every image.

Measured results (43 labelled fields per strategy):

| Strategy | Correct | Incorrect | Missing/withheld | Exact field accuracy | Mean processing time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 34 | 0 | 9 | 79.07% | 1,440 ms |
| Contrast | 35 | 0 | 8 | 81.40% | 1,489 ms |
| Threshold | 35 | 0 | 8 | 81.40% | 1,498 ms |
| Auto | 35 | 0 | 8 | 81.40% | 1,892 ms |

No false-positive fields on the missing-details image; no image-processing failures in the 24 evaluation cases. The blurred image yielded text fragments but none of its eight labelled fields in any strategy. Original mode also missed the low-contrast image's method; contrast/threshold recovered that field. All other labelled fields were recovered. Threshold provided no additional field gain over contrast here. Auto does two recognition passes, so its extra time is expected. This small clean-layout dataset does not imply zero real-world error or broad accuracy; confidence is not factual verification. Full per-image/per-field results and exact durations are in [evaluation.json](../data/samples/ocr/evaluation.json).

## Privacy and limitations

Processing stays local; no telemetry/cloud upload. Neither images nor raw text are added to Firestore, operation receipts or application logs. Browser object URLs are revoked on replacement/unmount. Multipart spooling and pytesseract temporary files may exist during processing and are cleaned by their libraries on normal exit; forced process termination may leave OS temporary artifacts. This is not a guarantee of forensic erasure. Use synthetic images only. HTTP endpoints are unauthenticated local development endpoints; do not expose them publicly.

English printed screenshots only. No fraud verification, bank confirmation, handwriting guarantee, general receipt understanding or automatic regulatory evidence. Deliberately conservative parsing can miss common unlabelled layouts. EXIF orientation does not fix arbitrary rotation. Local server/browser limits protect this portfolio prototype but do not make it a production document-processing service.

## Verification record

Final rerun after the typed OCR status response: 218 backend tests passed in 19.51s, no skips. Final live multipart API checks also returned 200 for the JPEG and WebP samples and 422 for corrupt bytes; the complete workspace snapshot stayed unchanged at 15 records. The backend was restarted with the final code and its health/info/OCR availability rechecked. Frontend final typecheck/lint/build passed after the checkbox alignment and table overflow fixes.

Full backend suite with REFUNDRADAR_TEST_EMULATOR=127.0.0.1:8080 and the existing exported-workspace proof: 218 passed in 20.07s, no skips. Real-engine recognition and real multipart OCR → reviewed/corrected creation → direct Firestore document → reopened repository → regulatory assessment are included. Streamed oversized requests without Content-Length also fail with 413. Existing restore proof is normalized through the current model to allow the additive nullable reported_time field while checking prior values. Frontend: 42 tests passed in 12.08s, including drop validation, pending processing, ambiguous/missing/low-confidence presentation, explicit apply, confirmation reset after editing, upload cancellation and preview cleanup. Typecheck, lint (no warnings) and production build pass.

An existing emulator read-to-write contention failure surfaced during the full suite. The adapter now shares an in-process workspace lock across repository instances, consistent with the one-worker local scope; Firestore's transactional guard remains authoritative across processes. A commit deadline permits one fresh transaction with the same receipt. This prevents duplicate outcomes after an uncertain commit without an unbounded retry loop. The full concurrency and persistence suite passed after this change.

Initial native Chrome review before installation verified missing-engine and corrupt-image feedback; a broken preview icon was removed. After the user's background-only preference, all browser actions used Playwright 1.66.1 and a separate headless installed Chrome 159.0.8154.108 profile. No active Chrome window, mouse or keyboard was controlled. No browser download was needed. Playwright is a root dev dependency, not a frontend runtime dependency. See [Playwright CLI documentation](https://playwright.dev/docs/test-cli).

Executed npm.cmd run verify:ocr-browser against actual localhost services without OCR/API fixtures. Uploaded failed-upi.png, extracted INR 2099.00, corrected it to INR 2100.25 and a unique reference, explicitly declared failed-with-debit and failure facts, verified edits clear confirmation, confirmed and saved. The details dialog rendered supported regulatory assessment, 19 December deadline, INR 100 modelled compensation and a separate INR 2100.25 principal. Those are synthetic declared-fact estimates, not OCR evidence or guaranteed awards. Reload preserved the record. Corrupt bytes returned 422 with a visible error and no apply/save result. No page exceptions or unexpected failed requests were observed.

Browser proof record: OCR-BROWSER-1798343308709 / transaction 7121b625-5a08-4c37-91f8-dae1c641478f. Direct Firestore inspection confirmed amount_paise=210025, reported_time=14:32:00 and separately declared failure facts, with no screenshot or raw OCR text fields. An actual Uvicorn stop/restart preserved the entire workspace snapshot exactly (15 records). Two synthetic review records were created across verification attempts; no existing records were removed or reset. A verified emulator backup was exported to .emulator-backups/2026-12-27T03-50-53-894Z (exit 0).

Rendered result/confirmation screenshots were reviewed at 375, 768, 1024 and 1440px. All seven routes were separately captured after workspace content loaded. A hidden table-header accessibility span caused document-level mobile overflow; positioning the existing table scroll region now contains it without hiding page overflow. Review checkbox and text align in one row with a clickable label. Dialogs remain vertically scrollable; no horizontal overflow was detected at those widths. Screenshots/report.json/persistence-proof.json are ignored local evidence under .tools/phase6-browser/. Automated rendering is not a screen-reader or physical-device accessibility certification.

The reusable headless check requires the three running services and installed Chrome. Run npm.cmd run verify:ocr-browser from root. It adds one uniquely referenced synthetic transaction to the currently configured local workspace; it never resets existing data. It closes its own browser process and leaves the app servers running. Its screenshots and report are ignored. Tests use fresh browser profiles, not the user's Chrome profile.

Mocked recognition is used only in named automated interaction/error tests; it is never a production fallback. Firestore tests require explicit emulator opt-in and use isolated test workspaces.

No Phase 7 work, Gemini/RAG, real payments, paid services, deployment, commit or push.

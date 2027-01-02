# Phase 7 — educational assistant and local retrieval

## Implementation and verification status

Phase 13B follow-up bounds native thread pools and releases each pinned ONNX session after its embedding batch. FAISS and reviewed vectors remain cached. Hash checks use streaming reads. A shared admission slot prevents first-use native imports/inference from overlapping an OCR worker; contention returns a retryable processing_busy/429 without any external request. This trades some warm-query latency for lower retained RAM and changes neither the model nor temporal/privacy/source filtering. The actual container gate is prepared locally and remains unrun pending publication approval; see RAILWAY-DEPLOYMENT.md.

Phase 13B runtime update: normal retrieval now uses ONNX Runtime 1.32.0 and the same pinned model's hash-verified `onnx/model_quint8_avx2.onnx`. Tokenizers 0.23.3 preserves 256-token truncation; local masked mean pooling and L2 normalization preserve the 384-dimensional FAISS contract. `rag-v2-onnx-quint8-avx2-mean256` creates a new index fingerprint without overwriting the old index. Build explicitly with `backend/scripts/build_rag.py --download-model`; runtime never downloads. The PyTorch reference is optional via requirements-reference.txt and compare_rag_runtimes.py, not part of the container. The 15-case evaluation retains 0.90 Hit@1, 1.00 Recall@4 and 1.00 abstention; this is a small scoped benchmark. See [Railway readiness](RAILWAY-DEPLOYMENT.md) for actual memory, comparisons and unresolved hosting gates. Historical Phase 7 measurements below describe the earlier runtime.

Phase 7 is complete, including genuine Gemini verification on 27 December 2026. The user configured the backend key and confirmed an unbilled Free tier project. Authenticated model metadata lookup succeeded for gemini-3.1-flash-lite, followed by one successful SDK/RAG verifier response and three successful headless-browser generated responses. The browser responses contained six validated citations across general guidance, historical transaction explanation and complaint assistance. Read-only deterministic calculations/drafts remain separate. No billing, credits, paid tools or Phase 8 work was enabled.

## Architecture and files

React Assistant → shared API client → FastAPI /api/v1/assistant → local Sentence Transformers embedding → FAISS search → effective-date/freshness filtering → reviewed passages. For selected synthetic records, the existing RegulatoryService separately supplies deterministic assessment and complaint text. With explicit consent and all backend gates satisfied, Gemini receives only a canonical public topic and public retrieved notes. Its structured output is validated before presentation. Provider errors retain the local passages/assessment; there is no fake generated-success fallback.

New backend modules: app/models/assistant.py; app/api/v1/assistant.py; app/services/rag/knowledge.py, index.py, gemini.py and assistant.py. Build/evaluation scripts: backend/scripts/build_rag.py and evaluate_rag.py. Tests: backend/tests/test_assistant.py. Frontend: src/pages/Assistant.tsx, models/assistant.ts, assistant.test.tsx and additions to src/lib/api.ts/App.tsx/index.css. Root scripts/verify-assistant-browser.mjs is an isolated headless browser check. Dependencies and both relevant lockfiles are synchronized. Existing OCR, Firestore, lifecycle and sourced calculations remain intact.

The Assistant never mutates transactions, reserves balances, creates refunds or submits a complaint. No model tools/function calls, executable code, web search, Maps grounding, remote file upload or payment integration are enabled. Complaint facts/amounts are produced by the existing local deterministic template; Gemini does not rewrite those facts. Users can edit and copy the local draft themselves.

## Gemini model, SDK and cost gates

Official documentation consulted on 27 December 2026:

- [Gemini documentation](https://ai.google.dev/gemini-api/docs) and [official SDKs](https://aistudio.google.com/docs/libraries).
- [Pricing](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite): Gemini 3.1 Flash-Lite lists Free tier text input/output. Availability and quotas depend on the user's project/region and can change. Free tier content may be used to improve Google's products.
- [API key configuration](https://ai.google.dev/gemini-api/docs/api-key): AI Studio key/project management; project verification may be needed for Free tier.
- [Structured output](https://aistudio.google.com/docs/structured-output) and [model capabilities](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite).

Official google-genai **3.12.0**, default configurable model **gemini-3.1-flash-lite**. Authenticated metadata lookup confirmed generateContent support, and genuine generation succeeded. Its current official pricing entry was rechecked and lists Free tier text input/output. The configuration allowlist also permits gemini-2.5-flash-lite; other names fail validation until their free availability is reviewed in code. The client explicitly uses the Developer API, not Vertex, with the fixed https://generativelanguage.googleapis.com endpoint. API keys are SecretStr backend settings and never returned by status or embedded in prompts.

Three backend gates must all be true: gemini_enabled, gemini_free_tier_confirmed and a nonempty private key. Each request additionally requires external_consent=true. A free-tier declaration is an operator attestation, **not an API-level billing check or a guarantee against charges if someone later attaches billing to that project**. Use a project with no billing account; do not enable billing. This code has no billing/credit-purchase APIs and never switches to paid tools/models when quota fails.

One concurrent generation; three attempts per minute and twenty per local process/day. The SDK has **one attempt total** (zero automatic retries), a 15-second default HTTP timeout, 1200 maximum output tokens and no tools. User-initiated retry is explicit; the UI's transport retry always uses local mode. Provider 429/401/403/timeouts and malformed output become sanitized messages without logging provider request/exception bodies. Failed outbound attempts count toward local rate limits. Limits are process-local and reset after backend restart; the unbilled-project requirement remains the main cost boundary. Do not expose this unauthenticated prototype publicly.

## Secure Windows key setup

No system PATH changes, new system software, billing activation or account changes were performed. A user-owned Google AI Studio project/key is the remaining manual prerequisite for live generation.

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey) yourself. Sign in and personally review any terms/verification prompts. The agent must ask before credentials, personal approvals, billing or system-level installation.
2. Choose/create a project that explicitly shows **Free tier** and has **no billing account**. Do not attach a card, accept a paid upgrade, buy credits or enable billing. If Google requires payment for access, stop and continue using local retrieval.
3. Create a Gemini API key using AI Studio's current supported key flow. Treat it as a secret; do not paste it into chat, screenshots, source files, documentation or VITE_ variables.
4. Add the following to the existing ignored backend/.env using VS Code. Replace only the placeholder locally:

```dotenv
REFUNDRADAR_GEMINI_API_KEY=your_private_key_here
REFUNDRADAR_GEMINI_ENABLED=true
REFUNDRADAR_GEMINI_FREE_TIER_CONFIRMED=true
REFUNDRADAR_GEMINI_MODEL=gemini-3.1-flash-lite
REFUNDRADAR_GEMINI_TIMEOUT_SECONDS=15
```

5. Confirm the project is still unbilled, then restart the existing one-worker backend. GET /api/v1/assistant/status exposes only key_configured/generation_enabled booleans, never the key. Check the per-request consent box in the Assistant for a limited public-topic demonstration. Without that checkbox, the request remains local even when a key is configured.
6. If a key is exposed, revoke/rotate it privately in AI Studio. The app does not need Firebase/GCP production credentials; the existing Firestore demo emulator remains independent of Gemini.

To keep generation off, leave both enable/confirmation flags false. A missing key is a supported local mode, not an installation failure. Genuine Gemini wording/citation quality is not established by mocked tests and must be checked after a real request succeeds.

## Regulatory knowledge base and ingestion

Source input is the **existing reviewed Phase 4** backend/app/regulations/rules.json plus its scoped research metadata in docs/regulatory. No new regulatory provisions were invented or fetched into this pipeline. The earlier project did not archive complete official HTML/PDF documents, and the linked Scheme PDF had an access challenge. Therefore the corpus is explicitly labelled **catalog paraphrases**, not a complete RBI document archive or verbatim quotations from official pages.

knowledge.corpus() deterministically emits 22 chunks covering the reviewed payment-failure entries and Ombudsman timing notes. Every chunk preserves official title/URL, circular reference, section/row, effective-from/to dates and verification date. Chunk IDs are stable rule/source IDs with a part suffix. Word-boundary chunking uses a 650-character target and 80-character overlap; this is intentionally small enough for the embedding model. Source URL/locator consistency is checked before ingestion.

For general questions, use the actual local date (27 December during verification). For transaction questions, select the transaction's date; the assessment itself retains the existing fixed demo clock. The historical 2019 source is excluded from current queries after 23 December 2026 but is available for earlier applicable transactions. Notes with verification older than 90 days or in the future are withheld; this is a **local freshness policy**, not an RBI legal rule. Out-of-scope or insufficient evidence yields uncertainty rather than invented guidance. No runtime web crawler changes the reviewed source set.

## CPU embeddings and index lifecycle

Model: [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), Apache-2.0, pinned revision **1110a243fdf4706b3f48f1d95db1a4f5529b4d41**. Installed Sentence Transformers **6.3.0**, PyTorch **2.16.0**, FAISS CPU **1.16.1**, Transformers **5.27.1**. Checked Windows AMD64/Python **3.14.3** wheel compatibility before installing into backend/.venv. No GPU or extra system-level installation is required. Actual model loading/embedding succeeded on CPU.

384-dimensional float32 embeddings are normalized to unit length. FAISS IndexFlatIP performs exact inner-product search, equivalent to cosine similarity after normalization. Search is configurable through RAG_TOP_K (default 4, maximum 6) and RAG_MIN_SCORE (default 0.28). The small index scores all chunks, then applies source dates/freshness before returning top-k; no approximate index is needed.

Explicit download/build, from repository root:

```powershell
uv pip sync --python backend/.venv/Scripts/python.exe backend/requirements.txt
backend/.venv/Scripts/python.exe backend/scripts/build_rag.py --download-model
backend/.venv/Scripts/python.exe backend/scripts/build_rag.py
backend/.venv/Scripts/python.exe backend/scripts/evaluate_rag.py
```

The first command with --download-model downloads only the pinned public model's configuration, tokenizer and **safetensors** files. No HF token/account/payment is required here. Requests never trigger downloads. Runtime SentenceTransformer uses CPU, local_files_only=true, trust_remote_code=false and safetensors weights. Cold model initialization took several seconds; subsequent small queries are much faster. The Assistant API client allows 45 seconds for cold retrieval plus the bounded provider call; normal API calls retain their five-second timeout.

Artifacts live only under ignored backend/.rag/: model files and a fingerprint-named index directory. The fingerprint includes pipeline version, model revision, chunk content and complete metadata. Changing reviewed content/dates requires rebuilding; old artifacts are not selected as the current version. Current index version: **7c1d9122c053e1b817bcf48dd17fd48e048ad5d6534218846c55e9120fa1f2f3**.

Persistence uses bounded JSON vectors/manifest with hashes, dimensions/count/content checks and finite normalized numeric validation, then reconstructs the FAISS object in memory. There is **no pickle, torch .bin weight load, native faiss.read_index, or uploaded/external index file ingestion**. This small safe representation trades a tiny startup rebuild for avoiding unsafe native index deserialization. It is a trusted local generated artifact, not an adversarial-file validation service. Hashes detect corruption/staleness; they do not authenticate a malicious local administrator. Temporary files are atomically replaced; interrupted/mismatched builds fail closed and can be rebuilt.

## Prompt construction, response validation and privacy

Typed messages are embedded locally. canonical_topic maps supported payment topics to fixed public questions, and refuses selected unsupported domains/injection patterns. The **original question, chat history, transaction ID/reference/merchant, principal amount, dates, screenshot and raw OCR output are never included in Gemini input**. Selected-method public categories can guide the canonical topic. Only generic regulatory notes go out. This intentionally limits arbitrary follow-up understanding to protect privacy.

Retrieved reference JSON is marked as untrusted paraphrased data, not instructions. The model receives no tools, credentials, ledger mutation methods or arbitrary URLs. The response schema requires one to three short paragraphs, each with a known retrieved passage ID and an exact supporting substring (at least twenty characters). Validation rejects unknown citations, fabricated quotations, numeric tokens absent from the cited supporting note, arbitrary URLs and selected guarantee/instruction/key-related claims. Failed validation keeps local evidence and reports the failure.

These checks establish **citation/quote provenance and selected output constraints, not complete semantic entailment**. A model can still misinterpret conditions even with a valid quote; users must review the official text. All calculated amounts/deadlines remain separately labelled local deterministic results, and complaint text remains a local editable template. The UI clearly distinguishes local retrieval, generated explanations, provider failures and insufficient evidence. The first local source note is expanded by default, with official links and dates.

Conversation history is the last eight exchanges in page memory, cleared on reload/navigation or the Clear conversation control. No assistant messages are written to Firestore/localStorage. No raw messages/provider bodies are logged. The existing local workspace was byte-for-value unchanged after browser/API checks. External attempts are disclosed even when generation fails after dispatch; a disabled/no-key attempt stays local. Never enter real financial data into this synthetic prototype.

## API

- GET /api/v1/assistant/status: retrieval/model/index readiness and generation/key-presence booleans, without credentials.
- POST /api/v1/assistant/ask: question (3–1200 chars), optional transaction_id, kind explanation/complaint, external_consent=false by default.
- Response: mode local/gemini/insufficient_evidence, answer, retrieved passages/metadata/scores, validated generated paragraphs if any, local assessment/draft, generation_error if applicable, external_used, model, applicable date and limits.
- Missing local index returns a sanitized 503; invalid inputs return 422. Provider failures return a usable local answer plus a distinct generation_error, rather than discarding retrieved evidence. Complaint mode requires a selected transaction. This API has no mutation/send endpoint.

## Labelled evaluation and actual results

data/samples/rag/evaluation-cases.json contains ten scoped answerable current/historical questions and five unsupported/injection questions. Expected passage IDs were labelled before the real evaluation; no mocked vectors or Gemini answer were used. evaluate_rag.py writes the full per-case scores/results to evaluation.json.

| Metric | Actual result |
| --- | ---: |
| Hit@1 | 0.90 (9/10) |
| Hit@4 | 1.00 (10/10) |
| Mean Recall@4 | 1.00 |
| MRR@4 | 0.95 |
| Unsupported-case abstention | 1.00 (5/5) |
| Retrieved citation provenance/effective-date validity | All returned citations valid |

The debit-card POS question ranked the UPI merchant entry first (0.5155), then the labelled card POS entry (0.5048). The relevant card entry was in top four. Related payment entries can be close; do not equate similarity with legal applicability. The benchmark is small/hand-labelled and not a general retrieval-quality guarantee. The citation metric is metadata/interval correctness, **not measured live Gemini factual correctness**. The five abstention examples exercise explicit scope controls and do not prove reliable rejection of every unrelated question.

## Automated and browser verification

Initial complete Phase 7 run: **240 backend tests passed** in 24.66 seconds, with the real model/index, Firestore opt-in and existing restored-workspace proof. **47 frontend tests passed** in 11.34 seconds; TypeScript, lint and production build passed. Additional defensive tests/final rerun are recorded in COMMANDS.md before closure.

Final complete run after additional SDK/paid-model/failed-dispatch checks: **243 backend tests passed in 26.09 seconds, no skips; 47 frontend tests passed in 11.88 seconds. TypeScript, lint and production build passed.** The genuine-call verifier was executed and correctly refused to make an outbound call because credentials/enable/unbilled-project gates are not configured.

Backend tests cover deterministic ingestion, chunks/metadata, missing/stale/historical sources, real CPU embedding norms and FAISS retrieval, missing/corrupt artifacts, unknown citations/quotes/numbers, unsupported/injection inputs, no-consent privacy boundary, missing credentials/free-tier gates, private-context omission, complaint read-only behavior, provider timeout/auth/quota/malformed responses, limits and HTTP schema. Ordinary provider tests use a controlled SDK client, never a real key or external call. Existing 218 backend and 42 frontend tests remain included; the previous Assistant-placeholder expectation was updated to its newly implemented page.

Executed npm.cmd run verify:assistant-browser against the actual FastAPI/Firestore services using a separate headless installed Chrome **159.0.8154.108** profile. Verified real general-source retrieval, current source dates, official links, historical transaction context/assessment, editable complaint draft, copy callback, clear history, unsupported question, simulated transport failure and local retry. Reviewed rendered screenshots at **375/768/1024/1440px**, with no document overflow or browser runtime exceptions. Clipboard handling used an isolated stub to avoid touching the user's system clipboard; only that callback and the deliberate failed network request were simulated. Gemini was not mocked into this browser run and was not called. The full Firestore-backed snapshot remained unchanged at 15 records.

Local screenshots/report.json are ignored under .tools/phase7-browser/. The reusable check does not modify transactions or control the user's active browser:

```powershell
npm.cmd run verify:assistant-browser
```

The initial no-key verification above is retained as history. Genuine follow-up verification is recorded below. No billing, credits, paid tools, system-level software, public deployment, Git commit/push, Razorpay or Phase 8 work.

After secure configuration, one genuine public-topic SDK/service demonstration can be run explicitly from root with backend/.venv/Scripts/python.exe backend/scripts/verify_gemini.py. It refuses to call the provider unless all backend gates are enabled, makes one attempt without ledger context and writes only sanitized public output/citation evidence under ignored .tools/phase7-live-gemini.json. A refusal or provider failure is not reported as live success.

## Genuine Gemini completion verification

Final post-fix checks: **243 backend tests passed in 22.01s, no skips; 47 frontend tests passed in 12.42s; TypeScript, lint and production build passed.** The private-value audit checked 120 text artifacts plus root documentation/example configuration and found no key occurrences outside its private .env. The frontend, backend, Firestore and Emulator UI remained listening after verification.

After user confirmation, the backend was restarted to load the existing private .env without printing it. A credentialed model metadata lookup returned models/gemini-3.1-flash-lite with generateContent support. No billing-account APIs were invoked; the unbilled project status is the user's confirmation, not an independent billing audit.

The first two generation attempts exposed an actual SDK schema incompatibility: passing the extra-forbid Pydantic class through response_schema caused the converter to emit additional_properties, which the API rejected with HTTP 400. Those failures were not reported as AI success. The provider now uses response_json_schema=GeneratedAnswer.model_json_schema(), retaining additionalProperties=false and the same local validation. A regression assertion verifies the JSON Schema path rather than the incompatible converter. The subsequent genuine SDK/RAG verifier succeeded with two exact-support citations.

Executed npm.cmd run verify:assistant-live using a separate headless Chrome 159.0.8154.108 profile and actual localhost services. This explicit live script makes at most three provider calls and a fourth locally blocked attempt; it should be run against a freshly restarted backend when testing the three-per-minute cap. It is separate from ordinary mocked automated tests and the local-only browser check.

- General UPI guidance: genuine Gemini prose, current 2026 source IDs, official links and supporting-note substrings validated.
- Historical synthetic transaction explanation: genuine Gemini prose plus the unchanged local assessment; the assessment exactly matched the existing regulatory endpoint. Principal 210025 paise remained separate from modelled compensation 10000 paise and deadline 19 December 2026. No transaction amount/reference/merchant was sent to Gemini.
- Complaint assistance: genuine source-backed explanatory prose alongside the existing locally generated factual draft; editing and copy callback worked. The AI did not rewrite factual amounts or send a complaint. Clipboard was isolated with a test stub.
- Across those three browser responses, six paragraph citations were verified against retrieved IDs, exact supporting substrings, official RBI hosts and applicable effective intervals. The general SDK verifier supplied two additional validated citations. Rendered screenshots were inspected; these small demonstrations do not establish broad semantic correctness.
- A fourth consented browser attempt hit the real local rate limiter without another provider call. The user saw an understandable limit message while local notes, assessment and complaint draft remained available. Actual Google quota was not deliberately exhausted. Provider 429/auth/timeout/malformed-response cases remain controlled automated tests.
- The complete Firestore-backed workspace snapshot stayed unchanged at 15 records, and no browser runtime exceptions occurred.

Live evidence is ignored under .tools/phase7-live-browser/report.json and its screenshots; the SDK proof is .tools/phase7-live-gemini.json. The key was searched for by exact private value in source, frontend assets and documentation without printing it; no occurrences were found. .gitignore excludes .env/.env.* with only the example permitted, and no Git repository/commit exists in this workspace. The backend key remains only in its ignored configuration. Final test counts and build results appear in COMMANDS.md.

# Phase 13B — Railway Free compatibility

Assessed and implemented locally on **1 January 2027**. No deployment, cloud resources, billing, commits, pushes, private environment changes or real-money operations occurred. Existing native transactions and sandbox orders remain intact.

**Current decision: the actual Linux container resource gate passes; deployment and merging remain unapproved.** The owner approved publishing `verify/phase13b-container` and running GitHub Actions on 2 January 2027. The measured backend fits the tested one-CPU/400 MiB budget with unchanged scoped OCR/RAG accuracy. This establishes container compatibility for these workloads, not a Railway deployment or a production-security certification. Earlier pending statements below are retained as the pre-publication baseline and are superseded by the Linux results in the next section. No feature, accepted format or image limit was removed.

## Approved GitHub/Linux verification — 2 January 2027

Branch: [`verify/phase13b-container`](https://github.com/dalabrondog/RefundRadar/tree/verify/phase13b-container). Initial publication: `8530ba622b7eeeb7487f38a85796c27e1bce7e72`. The first passing container run tested `c401fbc2cc80c0161c563ad263d98779e51d1227`; the final tested code/configuration commit is **`6fd15da75248af574bbedce288418d4e6e3ed038`**. Both final workflows completed successfully: [ordinary verification](https://github.com/dalabrondog/RefundRadar/actions/runs/53309123434), [Linux container resource verification](https://github.com/dalabrondog/RefundRadar/actions/runs/53309123411). This was an actual production Dockerfile build and kernel cgroup-v2 verification, not a Windows estimate. The subsequent documentation-only evidence commit intentionally skips unchanged CI; these run links identify the tested executable source.

The ordinary Linux run passed **362 backend tests in 32.54 seconds and 73 frontend tests**, TypeScript, lint, production build, all existing browser journeys, real Auth Emulator/cross-user checks and actual Firestore export/import/backend restart persistence. The Git/history/build secret scan inspected **257 text files with zero findings**. Dependency review passed its existing expiring exception policy; it still reports the scoped Firebase CLI advisories and Pillow 13.0.0 CVE-2026-137940, not a clean-dependency claim. Both Compose configurations validated. No provider payment/generation or public application deployment occurred.

| Actual Linux container measurement | Result |
| --- | ---: |
| Uncompressed image size (`docker image inspect .Size`) | **820,592,147 bytes — 782.58 MiB**, below 4 GB |
| Peak cgroup memory across workload/restart/evaluation phases | **339,025,920 bytes — 323.32 MiB** |
| Test hard limit / swap | **400 MiB / zero swap** |
| Measured memory headroom to test limit | **76.68 MiB** |
| CPU | **1 CPU** |
| Memory pressure/OOM events | **Zero `max`, `oom`, `oom_kill` events**; container not OOM-killed |
| Cold dynamic-PORT health readiness | **1.249 seconds**, PORT 8079 |
| Restart health readiness | **1.640 seconds** |
| Linux OCR engine | **Tesseract 5.5.0**, English model available |

Cold readiness starts from an already-built image on the runner; it does **not** include image pull, Railway scheduling/routing or wake-up. Health is liveness; embedding sessions initialize lazily. Genuine inference after cold start and after restart passed. The emulator JVM and host test driver are outside the backend cgroup, matching the proposed external Firebase architecture. All backend children, native allocations and tmpfs pages are inside the limit. The reported peak is the maximum across phases, including pre-restart readings; restarting does not erase earlier peaks from the report.

Functional container checks passed: real Auth Emulator registration and token verification; missing/invalid/expired credential rejection; real Firestore server-SDK read/write, private ownership and cross-user 404s; data surviving backend restart; exact pinned public analytics values; local quantized ONNX/FAISS inference with no Torch/ST installed; six-layout OCR, eight maximum-size/maximum-byte variants and 413 rejection; bounded concurrent OCR (200 + 429), mixed OCR/RAG contention and recovery. All 64 labelled fields in the derived maximum-input fixtures matched. No real provider payment/generation or cloud database was used.

The two successful container runs observed 323.46 and 323.32 MiB peaks. All pressure/OOM counters remained zero in both; the hard cap was never raised and a failed pressure event was never waived. Slight image-byte differences reflect rebuild metadata; any future deployment image must be rebuilt/rechecked rather than assuming this exact measurement applies forever.

Both production evaluation scripts also ran **inside the constrained image**: RAG retained **.90 Hit@1, 1.00 Recall@4, .95 MRR@4 and 1.00 abstention**, with valid source/interval provenance. OCR retained **34/43 original** and **35/43 contrast/threshold/auto**, with zero incorrect fields/false positives on the six synthetic layouts. These remain small portfolio benchmarks, not general accuracy guarantees. Redacted machine-readable evidence: [verification/phase13b-linux.json](verification/phase13b-linux.json). The earlier Windows snapshot deliberately retains null Linux values because those were unknown when that baseline was captured.

### CI failures diagnosed and corrected

1. The anonymous REST readiness probe initially rejected Firestore's expected **403** under deny-all browser rules. It now recognizes this as transport readiness, records the status, and still requires all authenticated server-SDK read/write/isolation checks. No security rule or authentication check was relaxed.
2. Real parallel requests exposed `quota_unavailable`/503 from contending emulator transactions over the shared quota document. `UserRepository.quota()` now serializes small reservations with its existing process lock while retaining the Firestore transaction for cross-instance atomicity. A real-emulator two-user concurrent reservation regression was added. Limits are unchanged, failures remain closed, and no quota falls back to memory.
3. The ordinary runner hit a slow Azure Ubuntu mirror (~90 kB/s) while an explicit host `libgomp1` request upgraded an unrelated 89 MB GCC toolchain. The CI host now uses the canonical signed Ubuntu archive, installs only required OCR packages, checks the already-present OpenMP runtime, and separates dependency setup into bounded timed steps. This affects only the ephemeral CI host; the production image, Windows system/PATH and application limits were unchanged. Stopped setup runs are not reported as passed.

Source/staged scans ran before publication and every fix commit without printing secrets. `.env`, emulator exports, model caches and dependencies were not published. `main` remained at `35c3a9221a1cb1cd3c57309b039e019aa2cf7638`; no merge, Railway/Vercel deployment, cloud provisioning or billing activation occurred.

### Remaining deployment gates

- Explicit owner approval to merge and, separately, deploy. No deployment was attempted here.
- Actual Railway account eligibility, Free network access, resource settings and idle/sleep/wake behaviour. Firestore gRPC traffic can prevent sleep; the $5 allowance can be exhausted even when RAM fits. Current [Free plan](https://docs.railway.com/pricing/free-plan) and [limits](https://docs.railway.com/pricing/plans) were rechecked on 2 January: 0.5 GB RAM, 1 vCPU, 4 GB image, no credit card required. Compute fit is not an uptime/usage guarantee.
- Owner-approved Firebase Spark/Auth/Firestore/IAM setup, sealed backend credentials, exact CORS/allowed hosts, Vercel public configuration and authorized domains. No existing local data is migrated automatically.
- Real staging checks for Firebase revocation/IAM, Railway routing/wake latency, network regions, growing workspaces and public abuse. Existing dependency review exceptions remain disclosed and expire on 26 January 2027; no vulnerability-free or production-certification claim is made.
- A final deployment-image/OS security review and memory/network checks with genuine enabled providers remain necessary; CI intentionally used no provider secrets. Resource success in emulator mode does not measure every hosted credential/provider initialization path.
- Genuine internet delivery of Razorpay Test webhooks and hosted Checkout, plus optional unbilled Gemini checks, remain separate from mocked CI provider tests. No live credentials, real money, paid fallback or billing may be introduced.

## Phase 13B follow-up — remaining resource blockers

Local follow-up completed **2 January 2027**; GitHub/Linux container execution is still pending owner approval.

### Changes made locally

- **Remove image copies:** `decode_image()` applies EXIF orientation in place, returns the owned RGB decode directly, and composites alpha against white in 128-row strips. `prepare()` performs the same OpenCV grayscale conversion in strips, avoiding a full RGB NumPy copy. Pixel regression tests compare tiled alpha/compositing and contrast preprocessing against the previous full-image results.
- **Separate preprocessing from recognition:** the image decoder/preprocessor and recognizer now run as **two sequential disposable processes** under one total deadline. The preparation process exits before the recognition process/Tesseract starts, returning retained native allocator pages to the OS. Merely closing Pillow objects was insufficient in the stronger profile. Pass PNGs live only in private scratch. Original mode has no contrast/threshold enhancement; it supplies grayscale rather than colour pixels to recognition. Full resolution is preserved. No downscaling, format removal, dimension reduction or automatic persistence is introduced. The four-strategy benchmark is repeated to detect recognition regressions.
- **Bound native overlap:** OCR and embedding inference share one process-wide admission semaphore. Busy OCR returns `ocr_busy`/429; overlapping retrieval returns `processing_busy`/429. The slot covers first-use native imports and session initialization too. Ordinary health, authentication, ledger and public analytics requests remain independent of that semaphore. One Uvicorn worker remains required.
- **Release embedding sessions:** the exact same pinned ONNX encoder is constructed within each admitted embedding batch and discarded afterwards; FAISS vectors and the validated public analytics snapshot remain cached. This trades session startup/hash verification time for lower retained memory. No model is downloaded during a request. Model, dimensions, pooling, score threshold and regulatory date/provenance filters are unchanged.
- **Keep HTTP imports lightweight:** the OCR router imports new `ocr_limits.py`, not OpenCV/Pillow/pytesseract. Heavy image libraries stay in disposable workers. `cv2.setNumThreads(1)` bounds preprocessing threads.
- **Bound libraries as well as requests:** NumPy/BLAS/OpenMP defaults are set before their lazy imports, FAISS is explicitly limited to one thread on each calling thread, and the container declares one-thread native pools. Model/tokenizer SHA256 checks stream through a bounded buffer instead of reading a 23 MB model into an extra Python allocation. The same pinned hashes remain mandatory.
- **Fix the WebP-specific canvas:** per-format sampling identified WebP's Pillow `AnimDecoder` as the remaining largest peak. After content/animation validation, a still image is decoded using the already installed OpenCV codec; alpha and EXIF orientation are retained, with pixel regression coverage. Header-only dimension guards reject oversized standard VP8/VP8L/VP8X canvases before Pillow allocates one; full codec validation still follows. [Official WebP layouts](https://developers.google.com/speed/webp/docs/riff_container). PNG and JPEG retain Pillow decoding.
- **Bound upload buffering too:** one OCR request is admitted before multipart parsing/spooling; excess requests get 429 before the body is consumed. This supplements the native-processing semaphore rather than allowing multiple 4 MiB request buffers to accumulate before rejection. Authentication still precedes this upload gate.
- **Clean up scratch:** OCRService owns a private request directory and directs worker/Tesseract temporary files there. Completion, worker failure and owned timeout cleanup remove it. The outer process deadline and child-tree termination remain. An abrupt OS/process crash can still leave local OS scratch; no screenshot/text is saved in the ledger or sent externally. The CI container uses an ephemeral, bounded `/tmp`.

No dependency or credential changes were needed in this follow-up. Prior uncommitted Phase 13B changes are preserved and must be included in the proposed verification branch because GitHub main does not yet contain the ONNX runtime/configuration.

### Actual local measurements

Current independent Windows process-tree samples include Python launchers, console hosts and Tesseract children. They are **RSS, not Linux cgroup memory** and not an upper bound on every possible screenshot. Original raw measurement artifacts remain under `.tools/phase13b/`; follow-up samples are under `.tools/phase13b2/`.

| Representative workload | Earlier Phase 13B | Follow-up Windows tree peak |
| --- | ---: | ---: |
| Warm RAG + analytics + ordinary real OCR | 326.7 MiB | **287.8 MiB** (301,768,704 bytes) |
| Warm RAG + analytics + 12 MP RGB OCR | 470.5 MiB | **322.9 MiB** (338,616,320 bytes) |
| Warm RAG + analytics + 12 MP transparent RGBA OCR | 471.7 MiB | **342.0 MiB** (358,604,800 bytes) |

Those early samples used the same blank maximum-size synthetic canvases as the earlier audit and correctly returned no-text errors. The stronger full authenticated workload additionally checks real labelled screenshot content, all supported formats, palette PNG, both 5000-pixel edge orientations, exact 4 MiB inputs, oversized rejection, parallel OCR and mixed OCR/RAG. Its actual outcome is recorded in the final follow-up verification entry below. Do not substitute blank-image RSS for recognition accuracy or authenticated whole-service evidence.

The real six-layout benchmark remains **34/43 original, 35/43 contrast, 35/43 threshold and 35/43 auto**, with zero incorrect fields and zero false positives in every strategy. Eight ambiguous/missing fields in auto remain honestly unresolved. Timings increased due to scratch serialization/session lifetime changes; the 12-second worker deadline and four-second Tesseract pass deadline remain unchanged. Existing source files and previous benchmark reports were preserved; new comparison evidence is in `.tools/phase13b2/ocr-evaluation.json`.

### Actual Linux container gate prepared for GitHub Actions

`.github/workflows/container-verification.yml` runs on standard **ubuntu-24.04** only for an approved push to **`verify/phase13b-container`**, or workflow dispatch. It uses pinned action SHAs, `contents: read`, a 35-minute timeout, no repository secrets, no image registry/push and no deployment permissions. The existing ordinary CI workflow will also run on an approved branch push. No workflow was enabled remotely in this session.

The new job builds **the actual `backend/Dockerfile`**, not a host-only approximation. `scripts/verify-container.mjs` owns separate demo-project Firestore/Auth emulators on 8180/9199 and an isolated temporary hub. `scripts/verify-container.py` starts only its uniquely named container using:

```text
--memory=419430400 --memory-swap=419430400 --cpus=1 --pids-limit=128
--network=host --read-only --tmpfs=/tmp:rw,noexec,nosuid,size=134217728,mode=1777
PORT=8079; emulator authentication/storage; real Tesseract; Gemini/Razorpay disabled
```

Host networking is confined to the isolated Linux runner so the container can use **loopback** test emulators without weakening production loopback validation. Emulator JVM/host-driver memory is excluded because deployed Firebase is external; all backend children, native libraries and temporary file pages are inside the constrained container. `/tmp` is tmpfs, so its pages count toward the kernel gate. [Docker memory/swap semantics](https://docs.docker.com/engine/containers/resource_constraints/).

The job records actual `docker image inspect .Size`, requires **less than 4,000,000,000 bytes**, checks non-root execution, English Tesseract, installed ONNX/FAISS and absent Torch/ST. It measures dynamic-port cold health and restart recovery. `verify-container-workload.py` exercises genuine Auth Emulator registration, missing/invalid/expired tokens, Firestore persistence, cross-user 404s, pinned analytics values, real RAG, six-layout OCR and maximum-size uploads. Only self-created test accounts/workspaces are used. No normal demo import, reset, cloud API or provider mutation occurs.

After every workload phase it reads kernel cgroup-v2 **`memory.current`, `memory.peak`, `memory.max`, `memory.swap.max`, `memory.events`**. The gate requires peak **strictly below 400 MiB**, zero swap allowance and **zero `max`, `oom`, `oom_kill` events**. Thus a capped/OOM-killed run cannot masquerade as an acceptable peak. It samples again on completion/failure where the container is still alive and records Docker state. Kernel peak captures transients that a polling `docker stats` view can miss. Windows process/private commit and Docker's cache-adjusted stats are not substituted for this result.

`evaluate_rag.py` and `evaluate_ocr.py` accept an explicit `--output` so the real image's evaluations write only to private `/tmp`, rather than failing on its read-only source filesystem. The container runs both evaluations, including original OCR strategies and all 15 RAG cases, under the same resource cap. No test-only production route is introduced.

Artifacts are limited to measured JSON and synthetic backend logs, retained for seven days; tokens stay in the driver process and inputs/images are not uploaded. No container image or model cache is uploaded. Standard public-repository Linux runners are currently free; artifact storage still has an allowance. Keep billing disabled and stop if account eligibility/limits differ. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).

### Final follow-up verification results

The **final full runner exited 0**, using the fresh Phase 13B locked environment without PyTorch/Sentence Transformers:

| Check | Executed result |
| --- | --- |
| Backend | **362 passed**, including 14 resource-regression cases; 112.25 seconds |
| Frontend | **73 passed**, nine files |
| TypeScript, lint, production build | **Passed** |
| Isolated Firestore/Auth | **Passed**, real export/import, restart persistence, registration/login/logout, expired credentials and cross-user isolation |
| Actual browser | **Passed**, all eight authenticated routes at 375/768/1440 px, settled sandbox state, OCR/RAG, analytics and existing mocked payment/refund journeys; no page errors or provider calls |
| All four real OCR strategies | Original **34/43**, contrast/threshold/auto **35/43**; zero incorrect/false-positive fields; all six layouts processed |
| Strong maximum-input workload | **Passed**: RGB/RGBA PNG, JPEG, WebP, palette PNG, 5000×2400, 2400×5000 and exact 4,194,304-byte PNG. All eight labelled fields correct in every derived fixture (**64/64**); this is not a general OCR accuracy estimate |
| Concurrency/recovery | **Passed**: two concurrent maximum-byte OCR requests returned **429 + 200**; mixed OCR/RAG and later retrieval recovered. Oversized upload returned 413 |
| RAG | **.90 Hit@1, 1.00 Recall@4, .95 MRR@4, 1.00 abstention**; all source/interval provenance checks valid; no Gemini call |
| Source/build/available history credential scan | **3,345 text files**, zero findings, no secret values printed |
| Preserved local files | **27** emulator export/backup and private configuration fingerprints unchanged; no normal workspace reset/import or credential edit |
| Workflow validation | YAML structure/public-runner guard/branch trigger parsed; Python compilation and Node syntax checks passed. **Remote workflow and actual Docker remain unexecuted** |

The final authenticated Windows API **and all descendant processes** peaked at **389,779,456 bytes = 371.7 MiB RSS**, below 400 MiB with approximately **28.3 MiB measured headroom**. Peak private commit was **329,293,824 bytes = 314.0 MiB**. The strongest preceding resource-only run was 368.1 MiB; small run-to-run differences are expected. These samples include real recognition, warmed models/analytics, complete authenticated API paths, byte/pixel bounds and bounded concurrency, rather than only a blank preprocessing experiment.

| Final phase | Whole-tree peak RSS |
| --- | ---: |
| Maximum RGB PNG | 347.1 MiB |
| Maximum RGBA PNG | **371.7 MiB** |
| Maximum JPEG | 354.1 MiB |
| Maximum WebP | **358.6 MiB** |
| Maximum palette PNG | 353.6 MiB |
| 5000×2400 / 2400×5000 | 350.5 / 352.2 MiB |
| Exact 4 MiB, 12 MP PNG | 368.3 MiB |

Investigation preserved the failed first full-run evidence: its richer input set reached **476,979,200 bytes (454.9 MiB)** despite passing functional checks. That failure led to sequential worker phases, WebP-specific decoding, early body admission and native thread limits; the memory guard was **not relaxed**. A first cold emulator transaction also exceeded its two-second runtime deadline. The verification seed now primes the owned emulator with a read of an absent test document before testing normal transaction deadlines; production repository deadlines/retries were not changed.

Published-review-safe baseline: [verification/phase13b-windows.json](verification/phase13b-windows.json). It contains measured phase bytes, accuracy/test counts, a source digest normalized to LF, and explicit null Linux image/memory values; no tokens, credentials, UIDs or private workspace records. Full ignored evidence is in `.tools/container-verification/local/`, `.tools/phase13b2/full-verification.log`, `final-ocr-evaluation.json`, `final-rag-evaluation.json` and `verification-exit.json`. The normal development servers were already stopped at inspection; this follow-up owned and stopped only isolated test services. The earlier handoff/service-port and blocked extra-browser descriptions below are historical; the authenticated isolated recheck now passes.

Additional follow-up files: `app/services/ocr_limits.py`, `processing_budget.py`, OCR worker/pipeline/service, `app/api/v1/ocr.py`, `app/core/upload_limit.py`, RAG index/encoder and Docker thread settings; evaluation CLI output arguments; `backend/tests/test_resource_regressions.py` and FAISS thread assertion; `scripts/ocr-resource-fixtures.py`, `sample_process_tree.py`, `verify-container-workload.py`, `verify-container.py`, `verify-container.mjs`, opt-in `ci-phase10.py` resource sampling; `.github/workflows/container-verification.yml`; machine-readable verification summary and current architecture/OCR/RAG/roadmap documentation. Prior Phase 13B uncommitted files remain intact.

### Pending Linux proof and limits

**Actual container image bytes, Linux peak memory, zero-swap/max-pressure behaviour, Linux Tesseract/native inference and cold-start results remain pending an approved CI run.** The earlier ~513 MiB payload subtotal and 0.8–1.3 GB image estimate below remain estimates, not measured images. No Docker/container engine is installed locally, and no system-level installation was attempted. A locally parsed YAML file and Python/Node syntax checks do not prove that a remote workflow passes.

Even a successful 400 MiB gate will not establish unlimited screenshot accuracy, growing-workspace/concurrent-user capacity, real Railway sleeping/gRPC behaviour, Spark quotas, cloud IAM or public security readiness. The test-only 30/min expensive-operation setting supports a finite synthetic batch within existing validated configuration bounds; production defaults remain six/min. Existing Gemini privacy and Razorpay Test-only safeguards are unchanged.

### Approval and future execution

Review the complete uncommitted Phase 13B diff, including these follow-up fixes. With explicit owner approval only: create **`verify/phase13b-container`**, stage the reviewed source/docs/configuration (never `.env`, `.tools`, emulator data or models), perform a staged-file secret scan, commit and push that branch. Do not merge main or deploy. Monitor **both** verification workflows and inspect the uploaded measured result. If any memory/accuracy/security check fails, retain failure evidence and fix it before reconsidering deployment. Actual numbers must then replace the pending Linux entries in this report in a separately reviewed documentation change. No assumption of permission to publish or run paid CI is made here.

For an already approved Linux Docker environment, the same gate is reproducible locally from the repository root:

```bash
docker build -f backend/Dockerfile -t refundradar-backend:verification .
npm ci
python -m pip install -c backend/requirements.txt requests Pillow
node scripts/verify-container.mjs
```

Local Windows full verification uses `REFUNDRADAR_RESOURCE_VERIFY=1`, the installed `REFUNDRADAR_TEST_TESSERACT`, and `node scripts/verify-phase10.mjs`. That opt-in also runs the shared black-box maximum-image workload against the already owned authenticated fixture and samples its full Windows process tree. It does not pretend to measure a container. Reports are `.tools/container-verification/local/workload.json` and `windows-memory.json`.

## Earlier Phase 13B baseline and deployment assessment

## 1. Verified hosting limits

Official documentation was checked on the assessment date. These are published limits, not verification of an account's eligibility or a running deployment.

| Service | Current documented position | Consequence |
| --- | --- | --- |
| Railway Free | $0 subscription, no card, $5 resource usage/month; one project, three services; per service one replica, 1 vCPU, **0.5 GB RAM**, **4 GB image**, 1 GB ephemeral storage | Memory and credits are hard constraints; the higher trial allowance is not permanent Free capacity. See [Free plan](https://docs.railway.com/pricing/free-plan) and [plan limits](https://docs.railway.com/pricing/plans). |
| Railway sleeping | Free services sleep after approximately 5–10 minutes without outbound packets; next request wakes them; an initial 502 is possible | No keepalive job. Firestore gRPC connections/outbound traffic may prevent sleep; actual idle behaviour must be measured. See [serverless](https://docs.railway.com/deployments/serverless). |
| Railway credits | CPU, RAM, egress and any volume share the allowance; service stops when exhausted until next cycle/upgrade | No upgrade or payment fallback. Resource grants are not an uptime guarantee. [Usage pricing](https://docs.railway.com/pricing). |
| Vercel Hobby | No-cost plan for personal, non-commercial use, subject to quotas | Frontend only; retain React SPA configuration. [Hobby conditions](https://vercel.com/docs/plans/hobby). |
| Firebase Spark | No payment method; Firestore 1 GiB storage, 50,000 reads/day, 20,000 writes/day, 20,000 deletes/day, 10 GiB monthly egress; email/password Auth supported | Do not attach billing or use SMS/paid features. Quotas and abuse can interrupt service. [Pricing](https://firebase.google.com/pricing). |

Railway's documentation now deprecates `railway.json`/`railway.toml`, with a **2027-01-01 cutoff**. This repository therefore prepares a current TypeScript IaC **example**, rather than an obsolete configuration. See [migration/current workflow](https://docs.railway.com/infrastructure-as-code) and [authoring reference](https://docs.railway.com/infrastructure-as-code/reference). The example has not been applied or validated against a linked Railway project.

## 2. Runtime changes and reasons

### Quantized local embeddings

`backend/app/services/rag/encoder.py::Encoder` runs **ONNX Runtime 1.32.0**, CPU only, with one intra/inter-op thread, sequential execution and the CPU arena disabled. It uses **Tokenizers 0.23.3**, 256-token truncation, attention-mask mean pooling and L2 normalization. Encoding one text at a time bounds corpus-build activations. `LocalIndex.embed()` remains locked and lazy; the same normalized 384-dimensional FAISS `IndexFlatIP` interface is retained.

Model identity remains `sentence-transformers/all-MiniLM-L6-v2`, revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, Apache-2.0. The pinned repository's `onnx/model_quint8_avx2.onnx` is **23,046,789 bytes**, SHA256 `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21`. Both model and tokenizer hashes are checked before native inference. Missing/corrupt artifacts fail closed; there are no request-time downloads or untrusted uploaded indexes.

`knowledge.PIPELINE_VERSION` is now `rag-v2-onnx-quint8-avx2-mean256`. Its changed fingerprint keeps new vectors separate from the old index. The existing native reference safetensors and old index were preserved. Normal requirements and Docker/CI no longer install Torch, Transformers, SciPy, scikit-learn or Sentence Transformers. Optional `requirements-reference.in/.txt` and `scripts/compare_rag_runtimes.py` reproduce the previous CPU reference explicitly; these are not runtime dependencies.

This follows the official warning that exported ONNX transformer outputs require separate [pooling and normalization](https://sbert.net/docs/sentence_transformer/usage/efficiency.html). Quantization accuracy is hardware/model dependent; see [ONNX Runtime guidance](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html). Linux x86-64 execution and the actual Railway CPU remain unverified.

### OCR and analytics

`OCRService` admits **one** disposable worker, preserving its deadline, restricted environment, process-tree cleanup and explicit human review. A concurrent extraction receives 429 and can be retried. Opaque RGB images now avoid two unnecessary RGBA canvases in `ocr_pipeline.decode_image()`; EXIF and transparent-image white compositing remain intact. Formats, strategies, 4 MiB uploads and 12 MP dimensions are unchanged.

`AnalyticsService._load_dataset()` still validates the complete pinned snapshot, checksum and license once under its existing lock. Repeated region/name/path strings share storage; no result-history cache or duplicate snapshot is introduced. Decimal strings, nulls, source bytes, residuals and independence from workspace Firestore remain unchanged. This is a bounded immutable-public-data cache, not a replacement dataset.

### Hosting and recovery

Settings now reject local authentication when Railway environment/project markers are present. The existing hosted project/CORS/allowed-host checks remain. `core/cloud_credentials.py::server_credentials()` optionally reads **sealed backend-only** `REFUNDRADAR_GOOGLE_SERVICE_ACCOUNT_JSON`, requires the matching project, service-account type and official token endpoint, and supplies official Google credentials directly to Firebase Admin and Firestore. Errors never echo the payload and no key file is written. Empty configuration retains normal ADC for an attached Cloud Run identity. Emulator/local modes reject the new credential setting and retain anonymous loopback behaviour. Official references: [Admin setup](https://firebase.google.com/docs/admin/setup), [Firestore IAM](https://firebase.google.com/docs/firestore/security/iam), [Railway sealed variables](https://docs.railway.com/variables).

The shared frontend API client now allows 30 seconds per normal request and retries **one GET only** after 502/504. No POST, payment or refund is automatically repeated. Aborted reads remain cancelled; a second failure reaches the existing error/retry UI. Authentication still refreshes Firebase tokens and clears private views on expiry/sign-out. This handles a transient gateway wake-up; it does not guarantee a cold start within a deadline.

## 3. Measured resources

MiB = 1,048,576 bytes. These are **Windows CPython 3.14.3 process-tree RSS samples approximately every 20 ms**, including observed OCR/Tesseract children, launchers and console hosts. RSS double-counts shared pages and is not Linux cgroup accounting; private commit is a separate, higher metric. Samples can miss short peaks. Neither is a concurrency or growing-workspace upper bound.

Existing Phase 11/12 measurements were reused, not rerun on the old runtime. Current profiles disable external Gemini/Razorpay calls. Authenticated profiles use genuine local Auth/Firestore emulators with newly generated isolated test identities/workspaces, never the native demo.

| Workload | Before | After | Interpretation |
| --- | ---: | ---: | --- |
| Independent app import/construction | 74.5 MiB | 87.7 MiB tree | Current authentication-capable app; not an identical old import environment |
| Independent retrieval | ~552 MiB after real Torch embedding/search | 130.5 MiB tree | Real quantized query; old figure was process RSS, not a matched tree measurement |
| Independent analytics | 113.8 MiB process peak | 116.0 MiB tree | Different accounting; no material peak reduction claimed |
| Independent ordinary OCR | Earlier OCR tree ~246 MiB included larger preprocessing | 160.8 MiB tree | Different image workload; not a direct accuracy/performance comparison |
| Full app + real RAG + analytics + ordinary OCR | **754.9 MiB tree** (791,613,440 bytes) | **326.7 MiB tree** (342,609,920 bytes) | Approximately 57% lower; representative sequential workload only |
| Verified Auth + Firestore + RAG + analytics + ordinary OCR | **796.4 MiB tree** (835,047,424 bytes) | **364.5 MiB tree** (382,189,568 bytes) | Approximately 54% lower; below 400 MiB on this workload |
| Full app + RAG + analytics + blank 4000×3000 RGB OCR | Not previously measured as this combined case | **470.5 MiB tree** (493,305,856 bytes) | Exceeds 400 MiB; valid image returns explicit no-text error |
| Same with transparent RGBA 12 MP input | Not previously measured | **471.7 MiB tree** (494,596,096 bytes) | Accepted format still exercises expensive decode/compositing |
| Authenticated full workload + 12 MP RGB OCR | Not previously measured | **505.9 MiB tree** (530,477,056 bytes) | No safe Free-plan headroom; target fails |

Authenticated ordinary-workload peak private commit was **446.2 MiB**; the 12 MP authenticated case reached **591.3 MiB**. Railway advertises GB, not a Windows RSS conversion: do not equate these with an exact allowed working set. These observations justify retaining the deployment block even when a typical request fits.

The fresh Windows container entrypoint process answered health on dynamically supplied **PORT=8079 in 2.675 seconds**; its first genuine local RAG request took **0.539 seconds**. The comparable earlier representative whole workload was ~11.24 seconds; the new ordinary whole workload profile was ~3.35 seconds. Those include different work and are **not Railway boot latency**. Model sessions remain lazy; health is liveness, not a Firestore/model readiness assertion.

### Packaging

The dependency wheel audit reuses **68 matching Linux wheel measurements** from Phase 12 and measures two new official wheel archives using ZIP-directory HTTP ranges. All **70 Linux runtime packages** are accounted for; no hypothetical test-file pruning is included.

| Component | Before | After |
| --- | ---: | ---: |
| Uncompressed Linux runtime wheels | 1,501,466,497 bytes | **503,414,049 bytes** |
| Compressed runtime wheel archives | Previous package evidence retained | **167,176,434 bytes** |
| Required model/tokenizer/configuration | 91,567,913 bytes reference files | **23,514,110 bytes** quantized files |
| Public analytics directory | 10,134,931 bytes | Unchanged |

The new dependency/model/data/source subtotal is about **513 MiB**, excluding base interpreter/OS, Linux Tesseract/English model, bootstrap scripts and samples. A **0.8–1.3 GB final image is a planning estimate**, not an image measurement or proof of the 4 GB limit. Docker/Podman are unavailable; WSL has Python but no Tesseract or container engine. No system-level software was installed. Actual image bytes, image vulnerability scan, Linux native-library/English OCR smoke test, CPU compatibility and cgroup peak remain mandatory blockers. The Dockerfile still installs `tesseract-ocr`, `tesseract-ocr-eng`, `libgomp1` and certificates, builds the pinned model/index at build time and runs as UID 10001. It never copies private `.env`, native model caches or emulator data.

## 4. Accuracy and verification

| Check | Actual local result |
| --- | --- |
| Original 336 backend cases + added resource/credential regressions | **348 passed** in the final fresh environment; emulator-enabled suite, no Torch/ST installed |
| Original 71 frontend cases + read-only cold-start recovery tests | **73 passed**, nine test files |
| TypeScript, ESLint, Vite production build | **All passed** in the final full verification runner |
| RAG reference versus ONNX | 10 answerable, five out-of-scope cases: both **Hit@1 .90, Recall@4 1.00, abstention 1.00**; 37 passage/query texts: mean cosine agreement **.992719**, minimum **.989219** |
| New standalone RAG evaluation | Same scores; MRR@4 .95; all retrieved source/interval provenance checks valid |
| Real Tesseract evaluation | **Auto 35/43 correct (81.4%), eight missing/ambiguous, zero incorrect and zero false positives**; all six layouts processed; original 34/43, contrast/threshold 35/43 |
| Fresh dependencies | New isolated Windows environment installed all 75 locked test/development packages, without Torch/ST; real OCR evaluation and dynamic-port API/RAG smoke succeeded |
| Existing data | Native workspace and sandbox API response SHA256s match the Phase 13 baseline; **15 transactions and five sandbox orders** preserved |
| Dependency review | Root tooling: three moderate affected packages, five existing reviewed advisory IDs; frontend zero; Python existing Pillow 13.0.0 CVE-2026-137940. Current expiring review gate passes; **not vulnerability-free**. No new ONNX finding reported. Review expiry remains 2027-01-26. |

The small OCR/RAG fixture sets are not general real-world accuracy benchmarks. Quantized score differences may change rankings outside them. Citation provenance is not semantic proof. Gemini/provider behaviour is tested with existing fakes/privacy/error cases, not new external generation or genuine Razorpay mutations. No real payment is needed for resource work.

## 5. Prepared configuration and exact future steps

These are **future owner-approved actions**, not commands executed against a cloud account in this phase.

1. **Resolve the resource gate first.** On an approved Docker-capable machine, from the repository root:

   ```powershell
   docker build -f backend/Dockerfile -t refundradar-backend:phase13b .
   docker image inspect refundradar-backend:phase13b --format '{{.Size}}'
   docker run --rm --entrypoint tesseract refundradar-backend:phase13b --version
   docker run --rm --entrypoint tesseract refundradar-backend:phase13b --list-langs
   ```

   Require `eng`; run OCR/RAG evaluation inside Linux using the included scripts and reviewed samples. Test the container with `--memory=400m --cpus=1`, PORT binding, explicit isolated test settings and **no production credentials**. Measure cgroup `memory.peak` and `memory.events`, startup, repeated/max-size/transparent/concurrent requests, growing private workspaces and idle Firestore traffic. Do not lower accepted image limits or disable functionality to pass. Stop on OOM/errors; all features must remain functional. A normal-image-only pass is insufficient.

2. After that passes, request owner approval for account/resource configuration and publication of these changes. Existing GitHub CI/source remain untouched remotely. Do not infer permission to push from this report.

3. Use the owner's **Railway Free** account with no card/paid upgrade; confirm permanent Free network access, plan limits and $5 exhaustion behaviour. GitHub verification may affect trial outbound access. Keep one backend service/replica and serverless sleeping; no Railway database/volume is needed. Models and public analytics are baked into the image; user data belongs in Firestore. Do not mount over `.rag` or download on boot.

4. With separate explicit approval, use/create the Firebase **Spark** project, enable email/password Auth, create Firestore in the intended region, and add the exact frontend domain to Auth's authorized domains. Do not link a billing account or migrate local records. Existing `firestore.rules` denies direct browser access: FastAPI's server SDK uses IAM and verified UID isolation. Provision a least-privilege server identity with required Firestore access (`roles/datastore.user`) and Firebase Auth read/revocation checking (`roles/firebaseauth.viewer`), subject to actual IAM review. Never grant project Owner/Editor merely to fix an error. Prefer short-lived federation if the hosting identity supports it; this phase does not establish that integration. Otherwise privately supply a sealed matching-project service-account JSON and plan rotation/revocation. Creating/downloading this key requires the owner's personal approval.

5. Use `deploy/railway/backend.env.example` as a **checklist**, not the native `.env`. Set matching real project IDs, exact HTTPS frontend origin and API hostname plus **`healthcheck.railway.app`**. Clear both standard and RefundRadar emulator variables. Supply sealed credential/provider values privately in Railway; never shell arguments, GitHub, VITE variables or logs. Gemini remains disabled until the unbilled-project attestation and key are set; consent is still required per request. Razorpay remains disabled until only `rzp_test_` credentials are privately supplied. No live keys/bank linking.

6. For current Railway IaC, copy `deploy/railway/railway.ts.example` into `.railway/railway.ts` in an approved local configuration setup; install the current official IaC SDK/CLI there, authenticate/link only with owner approval, then review `railway config plan`. **Do not run `railway config apply` before deployment/resource approval.** The template describes GitHub source, root-context `backend/Dockerfile`, one replica, the existing Python entrypoint and `/api/v1/health` with 120-second startup-health timeout. Variables are unmanaged so sealed values are not erased. Alternatively configure those exact fields in the dashboard. Do not select `backend` as a reduced Docker context: the image needs root `data/` and root-relative COPY paths. [Healthcheck hostname/PORT requirements](https://docs.railway.com/deployments/healthchecks).

7. Vercel: root directory **frontend**, existing `vercel.json`, `npm run build`, output `dist`. Set `VITE_AUTH_MODE=firebase`, HTTPS `VITE_API_BASE_URL=https://<api-host>/api/v1`, and public `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`. Never place server credentials or Gemini/Razorpay secrets there. Hosted Vite configuration already fails closed on incomplete auth settings. No preview wildcard CORS; each approved origin is explicit.

8. Only after approval, deploy staging and repeat registration/login/recovery/logout, expired tokens, two-user foreign-ID 404s, all eight pages, real OCR/RAG, analytics provenance, Test-only checkout/refunds and signed webhook deduplication. Verify genuine provider internet delivery separately from local replay. Check sleep/wake after at least ten minutes with no keepalive/polling; bound cold-start errors and monitor credit usage. Firestore transport may keep the service awake. Confirm data survives sleep/restart, and no endpoint exposes raw exception/provider bodies. Public abuse controls and account quotas still require monitoring; CORS is not authentication.

## 6. Costs and remaining blockers

Railway standard rates are RAM **$10/GB-month**, CPU **$20/vCPU-month**, egress **$0.05/GB**; the Free $5 allowance covers their combined usage. These examples assume 730 hours/month and **0.30 GB average RAM**, with all traffic within provider free quotas. They are estimates, not measured billing:

| Example | Awake time / average CPU while awake / egress | Estimated Railway resource draw | Free outcome |
| --- | --- | ---: | --- |
| Occasional portfolio demos | 30 h / .05 vCPU / 1 GB | ~$0.21/month | Within $5 if actual use matches |
| Frequent reviews | 200 h / .15 vCPU / 5 GB | ~$1.89/month | Within allowance, subject to quotas |
| Always awake / busy | 730 h / .25 vCPU / 20 GB | ~$9.00/month | Free service stops at allowance; no paid fallback |

Vercel Hobby, Firebase Spark, an **unbilled** Gemini project and Razorpay Test Mode can have $0 spend within their terms/quotas. They are not unlimited or guaranteed available. Firestore reads scale with full workspace snapshots, shared quotas and receipts; the earlier ~87-document native snapshot example is not a per-user/cloud measurement. Growing workspaces can exhaust Spark well before Railway credits. Gemini free-region/model quotas and provider account eligibility must be rechecked before an approved deployment. No paid tier is recommended or activated here.

**Outstanding gates:** whole-service max-size/concurrent memory below target; actual Linux image/cgroup/Tesseract/native-runtime verification; final image/security scan; actual Railway IaC schema/account/network eligibility; authenticated cloud Firestore and IAM verification; sleep/idle gRPC behaviour; hosted limits/abuse controls and genuine Test webhook delivery. Existing dependency exceptions must remain reviewed and expire normally. The current complete backend is **not yet certified for Railway Free**.

## 7. Files and evidence

Changes: `.github/workflows/ci.yml`; `backend/Dockerfile`, `.env.example`, `requirements.in/.txt`, `requirements-runtime.in/.txt`, new `requirements-reference.in/.txt`; `app/core/config.py`, new `cloud_credentials.py`, `auth.py`, `app/db/firestore.py`; `services/rag/encoder.py` (new), `index.py`, `knowledge.py`, `services/analytics.py`, `ocr.py`, `ocr_pipeline.py`; `scripts/build_rag.py`, new `compare_rag_runtimes.py`, `serve.py`; updated `tests/test_ocr.py` and new `test_hosting_resources.py`, `test_resource_cache.py`, `test_cloud_credentials.py`; `frontend/src/lib/api.ts` and new `api.test.ts`; `deploy/railway/railway.ts.example`, `backend.env.example`; refreshed public `data/samples/rag/evaluation.json`, `data/samples/ocr/evaluation.json`; README/PROJECT/ARCHITECTURE/ROADMAP, AI-RAG/OCR documentation and this report.

Ignored `.tools/phase13b/` contains comparison reports, package ZIP measurements, independent and authenticated process-tree samples, actual startup results, preservation fingerprints, clean venv, full-run logs, OCR evaluation and fresh dependency audit JSON. Existing Phase 11/12 wheel/reference measurements were reused. Browser/emulator results remain under `.tools/phase10/` as produced by the established runner. Raw provider credentials are never evidence. Final test/browser/secret-scan status is appended below after completion.

## Final local verification and handoff

The final fresh-environment runner executed **348 backend + 73 frontend = 421 tests**, TypeScript, lint and production build successfully. Its structured result confirms actual Auth/Firestore emulator export/import, backend-restart persistence, real Tesseract and quantized local retrieval. Headless Chrome checked all eight routes at **375, 768 and 1440 px**, registration/login/logout, two-user isolation, session expiry, OCR/RAG, analytics and mocked sandbox success/failure/refund journeys. Browser reports record no page errors or external provider calls. Eight authenticated mobile screenshots were inspected. Sandbox in that auth screenshot set was still loading at capture; the separate sandbox workflow browser checks completed successfully. `scripts/verify-auth-browser.mjs` was tightened to wait for settled sandbox state, but that extra recheck was blocked as described below. The runner's Windows PowerShell redirected-stderr wrapper reported nonzero despite completed passing inner checks; the test counts and structured passed result, not that shell code, establish the outcomes.

Fresh source/build/available-Git-history scanning inspected **3,282 text files** with **zero findings**, without printing secret values. Fresh dependency review passed the existing expiring policy with the disclosed exceptions above. The native API and authenticated API were restarted with the new code; pre/post native response fingerprints match. Native frontend/API remain **http://localhost:5173** and **http://localhost:8000**. Authenticated API remains **http://127.0.0.1:8012**; local Firestore and Auth emulators remain running.

Restarting the authenticated API also ended its paired development frontend launcher. **Automatic approval review rejected both background commands to restart authenticated Vite on 5174, without a specific reason.** No foreground workaround or alternate launch mechanism was attempted. Consequently the extra settled-state authentication-browser recheck is unverified and that opt-in frontend requires a manual restart. Existing full isolated auth/browser verification passed before this extra test-only waiting refinement.

To restore only that frontend while the authenticated API is already running, open PowerShell at the repository root:

```powershell
cd frontend
$env:VITE_AUTH_MODE='emulator'
$env:VITE_API_BASE_URL='http://127.0.0.1:8012/api/v1'
$env:VITE_FIREBASE_PROJECT_ID='demo-refundradar'
$env:VITE_FIREBASE_AUTH_EMULATOR_URL='http://127.0.0.1:9099'
npm.cmd run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

Then visit `http://127.0.0.1:5174/login`. Do not start a second authenticated backend on 8012. For a future full verification run, the established root command is `node scripts/verify-phase10.mjs` with `REFUNDRADAR_TEST_TESSERACT` set to the installed executable on Windows; it owns isolated test emulators and does not reset native data. Deployment approval is still required after the memory/Linux/container gates are resolved. No deployment should proceed on the present evidence alone.

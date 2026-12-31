# Phase 13A — GitHub publication readiness

> Historical prepublication audit. The owner approved public source publication on 31 December 2026. See the [repository](https://github.com/dalabrondog/RefundRadar) and [Actions](https://github.com/dalabrondog/RefundRadar/actions) for the published revision and current CI status. Deployment and billing remain unauthorized.


Completed 29 December 2026 following work begun on 28 December. Proposed repository: **`dalabrondog/RefundRadar`**. The owner explicitly selected MIT for application source.

**Ready for owner review before source publication, subject to the limitations below.** No remote repository, root Git repository, commit, push, deployment, billing activation or cloud resource creation occurred. Original application data remains unchanged. Source publication is separate from public deployment.

## Scope and changes

Reviewed the source/configuration tree, current requirements/architecture/roadmap, all Markdown phase reports and Phase 10–12 evidence. Historical reports retain their original dates. The root README and documentation index now describe current authentication rather than presenting the Phase 10 unauthenticated state as the whole application.

| File | Change |
| --- | --- |
| `.gitignore` | Additional private environment/credential, model, cache, Vercel-local and temporary-file exclusions |
| `.gitattributes` | Portable source text endings; exact dataset/license bytes across platforms |
| `LICENSE` | Owner-approved MIT source license, attributed to the supplied `dalabrondog` handle |
| `README.md` | Problem, screenshots, features, complete stack, diagram, setup, authentication/security, tests, sources and limitations |
| `docs/README.md`, `docs/DOCKER.md` | Current report links, model-build/volume behavior and port-conflict documentation |
| `scripts/publication-audit.py` | Isolated Git-index candidate, ignore/content checks, pack size and clean checkout |
| `.github/workflows/ci.yml` | Current verification naming and Auth browser evidence upload |
| `scripts/verify-phase10.mjs`, `scripts/ci-phase10.py` | Owned Firestore/Auth emulators, full opt-in tests and authenticated browser fixtures |
| `backend/tests/auth_browser_fixture.py` | Explicit test endpoints; no credentials or test-control HTTP routes |
| `scripts/verify-auth-browser.mjs` | Configurable isolated browser/API/output locations |
| `scripts/verify-analytics-browser.mjs` | Removed hidden native-server dependency; asserts configured API origin |
| `docs/PUBLICATION-READINESS.md` | This report |

No production application route, financial/regulatory rule, dataset, auth policy or private `.env` changed. No original workspace was reset. New account activity occurred only in isolated local Auth emulators.

## Actual publication candidate

There is no root `.git`, so no application commit history or staged diff exists. The audit uses ignored `.tools/phase13/publication-preview.git` for a separate index and blobs/trees/pack, **without creating commits or a remote**.

| Measurement | Result |
| --- | ---: |
| Included files | 247 |
| Included working-file bytes | 13053769 bytes |
| Git blob bytes after line-ending rules | 13025587 bytes |
| Local compressed Git blob/tree pack | Approximately 2.4 MiB |
| Largest file | `data/phonepe/pulse.json`, 10,131,206 bytes (~9.66 MiB) |
| Files above 50 MiB / 100 MiB | **0 / 0** |

These are source/data sizes, not the installed backend footprint. Dependencies, Tesseract, model weights and emulator data are not uploaded. No Git LFS is needed. GitHub warns above 50 MiB/file, blocks ordinary Git files above 100 MiB and limits browser file uploads to 25 MiB. [Official size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

The pack is an actual local measurement, **not an actual network push**: future commit objects, protocol/negotiation and compression can change transfer size. Exact pack bytes and per-file measurements are in ignored `.tools/phase13/publication-size.json`. Repeat after any source edit:

```powershell
backend/.venv/Scripts/python.exe scripts/publication-audit.py
```

Only the preview index is staged. Preview metadata/packs and temporary clean-copy evidence must not themselves be published.

## Ignore rules and secret checks

Actual Git exclusion probes passed for private backend/frontend `.env` variants, `backend/private.env`, secret JSON, virtual environments, node_modules, the local model, generic model artifacts, `.tools`, private Firestore/Auth exports, frontend builds, `.vercel`, temporary files and private keys. `.envrc` and credential/PEM/KEY/P12/PFX/JKS patterns are excluded too.

Both public `.env.example` files, the processed public dataset/license, test fixtures and setup scripts remain included. Content scanning is still required: no ignore list can identify every possible secret filename, and ignores do not remove already tracked files in a future repository.

The candidate audit scans **exact indexed text blobs**, checking patterns and exact configured private provider values loaded privately from the existing backend environment. Values are never printed. It found **zero secrets**. The source/build scanner also passed in the clean checkout. Root Git history is unavailable because no application repository has been initialized.

## Clean-checkout reproduction — executed

A clean source copy was materialized from the preview Git index into a new OS temporary directory outside this project. This is a **clean Git-index checkout simulation**, not a clone from a nonexistent remote. It initially contained no `.env`, venv, node_modules, models/index or emulator data. Included dataset/license/manifest bytes matched exactly after Git checkout.

Child processes had private provider/project variables and Python/Node source-path overrides removed. Package-manager public caches could be reused, but no installed source environment or working model directory was copied. The pinned public model setup used no Hugging Face token or paid service.

| Check | Actual result |
| --- | --- |
| Fresh Python 3.14.3 environment / locked `uv pip sync` | Passed; installation about 17 s |
| Root / frontend `npm ci` | Passed; about 10 s / 14 s |
| Pinned public safetensors model/index setup | Passed; about 51 s; 22 passages, 384 dimensions |
| Complete isolated verification runner | Passed; about 130 s |
| Backend suite | **336 passed, no skips**, including real export/import proof |
| Frontend suite | **71 passed across eight files** |
| TypeScript / Oxlint / production build | Passed |
| Feature browser journeys | Real OCR, local RAG/citations/drafts, regulatory/lifecycle flows, mocked Test payments/refunds/signatures, analytics/outage recovery passed |
| Auth browser | Real emulator registration/login/logout/account switch, cross-user denial, protected/session-expiry states, OCR/RAG and responsive views passed |
| Persistence | Real export/stop/import and backend restart checks passed |
| Clean source/build secret scan | Passed; private `.env` remained absent |

The runner owns emulators **8180/9199**, native fixtures **8002/5175** and authenticated fixtures **8013/5176**. It does not substitute the existing development services. The analytics verifier's former hard-coded `localhost:5173` dependency was corrected and an API-origin assertion added. All normal workspace/sandbox response fingerprints still match the initial baseline: **15 original transactions and five original sandbox orders preserved**.

Evidence: `.tools/phase13/clean-copy-result.json`, installation logs and the clean copy's browser/persistence results. MIT/license and final report wording were subsequently finalized; they do not alter tested application or verification code. There were no genuine Gemini/Razorpay network calls in this verification; provider behavior was mocked, while local OCR/retrieval and emulator storage/authentication were real.

## GitHub Actions

The YAML, triggers, read-only permissions, timeouts, referenced files and provider-free configuration were reviewed. All five pinned commit SHAs were checked against the official release tags using read-only `git ls-remote`:

| Action | Verified tag |
| --- | --- |
| `actions/checkout` | `v7.0.1` |
| `actions/setup-node` | `v7.2.0` |
| `actions/setup-python` | `v7.1.0` |
| `actions/setup-java` | `v6.3.0` |
| `actions/upload-artifact` | `v7.0.2` |

The job uses `contents: read`, no persisted checkout credentials/provider secrets, a 35-minute timeout, concurrency cancellation and seven-day synthetic artifact retention. CPU Torch, English Tesseract, Java and Chromium are explicitly installed; current Auth isolation/browser checks are now included. [Workflow reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).

**Remote GitHub-hosted execution remains unverified.** Local reproduction used Windows/Chrome; the workflow targets Ubuntu 24.04/Chromium. Docker/Compose CLI and actionlint are unavailable. Static checks and a successful local runner are not a remote Linux pass. No workflow was enabled or dispatched remotely.

Push/PR/manual triggers remain: an approved first push may start CI if Actions is enabled. Review this before publication. Standard GitHub-hosted public-repository runners have free compute; private/larger-runner and artifact/cache allowances differ. No account budgets/payment settings changed. [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Fresh dependency review

Fresh `npm audit` and `pip-audit` passed the existing expiring reviewed-findings policy:

| Scope | Findings |
| --- | --- |
| Frontend | **0** |
| Root development tooling | **7 moderate**, across three reviewed Firebase CLI transitive advisories |
| Python lock | **1** reviewed Pillow finding |
| Candidate / clean source secret scans | **0** |

Remaining advisories: `GHSA-3g3m-2fjr-6pw4`, `GHSA-g3hv-75wg-m249`, `GHSA-c859-jr93-m5j4`, and Pillow `CVE-2026-137940` / `GHSA-rr9w-vmjp-9cg9`. Review expires **26 January 2027**. No high/critical root finding was reported. Pillow's review records TIFF rejection, no affected ImageMath operations and bounded workers; mitigation does not mean zero risk. No unsafe forced downgrade or broad upgrade was applied. Keep disclosures and re-review before public hosting/image distribution.

## Reproducibility and licensing

- **PhonePe:** snapshot, pinned revision, processed/per-source hashes and original CDLA-Permissive-2.0 license are included. It runs without the ignored raw-source cache. Explicit rebuilding remains `backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py --fetch`.
- The dataset license has CRLF endings and a runtime checksum. `.gitattributes` sets `data/phonepe/** -text` to preserve bytes across platforms; the clean-checkout check passed.
- **AI model:** weights are excluded. `build_rag.py --download-model` reproduces pinned safetensors/configuration at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`; no request-time downloads or uploaded pickle index. [Official Apache-2.0 model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41).
- **Application source:** owner-approved MIT license is present. It does not replace dataset/model/dependency licenses. [Standard MIT text](https://opensource.org/license/mit).

## Deployment configuration review

| Target | Checked locally | Remaining gate |
| --- | --- | --- |
| Vercel frontend | Manifest/SPA/header settings and applicable vendor schema rules; missing hosted inputs reject build; synthetic public hosted inputs build successfully | Actual deployment, domain routing and real Firebase/Checkout integration |
| Cloud Run | YAML/template, pinned nonroot Linux preparation, CPU runtime dependencies, OCR/model/analytics inclusion, `0.0.0.0:$PORT`, one worker and bounded scaling/timeouts | Docker build/runtime, Linux RAM/cold starts, real image size, service/IAM/region |
| Cloud Firebase | Explicit cloud mode, matching projects/ADC construction contract, emulator-token rejection and UID isolation tests | Real project/Auth providers/domains/IAM/database/backups |
| Local Compose | Base and secret overlay pass current official Compose schema | Actual Compose CLI/container execution |

The current Vercel vendor schema declares draft-04 but fails strict meta-validation in an unused service extension. Applicable manifest rules pass, as do local build guards; complete vendor-schema certification is not claimed. Hosted-style builds used synthetic public configuration only, not real keys or resources. [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite).

Cloud templates intentionally contain placeholders. Hosted mode requires explicit real projects, HTTPS origins and exact hosts, refusing emulator configuration. Server Firestore SDKs bypass browser rules: retain server IAM, backend ownership and deny-all client database access. [Cloud Run contract](https://docs.cloud.google.com/run/docs/container-contract), [Firestore server access](https://firebase.google.com/docs/firestore/client/libraries).

No cloud connection/provisioning was performed. Source publication does not authorize container software installation, identity/resource creation, migration or billing. Local Compose's port 5174 conflicts with authenticated Vite; this is documented rather than changing running services.

## Costs and outstanding limits

No paid service was activated. A normal public GitHub source repository and standard public-runner compute can be free; review account/Actions/storage settings before first push. No paid Git LFS/model hosting is required for this source candidate.

Cloud Run **requires billing even within free quotas**. The Phase 11 illustrative 1-vCPU/2-GiB compute scenarios remain approximately **$0 / $0.10 / $28.78 monthly** at 10k / 100k / 1m API calls, excluding cold starts, images/builds/storage/network/logging/database charges. Auth/revocation/quota checks add overhead; these are assumptions, not bills. Spark can stop serving at its database quotas. [Cloud Run pricing](https://cloud.google.com/run/pricing), [detailed scenarios](DEPLOYMENT-FEASIBILITY.md).

Gemini remains free-project-only, Razorpay Test-only. A future billed compute project need not automatically be the existing unbilled Firebase/Gemini project; deliberate identity/project design needs separate approval. Alerts/maximum instances are not zero-spend guarantees.

Before public deployment, remaining work includes Linux/container and remote CI proof, real cloud IAM/Auth/domain checks, internet Test webhooks, dependency/image/license re-review, load/abuse/quota testing, backup/retention and complete accessibility review. Aggregate workspace reads/receipts/root indexes still limit scale. These do not disappear because local source reproduction passed.

## Approval and manual actions

1. Review README, MIT attribution, this report and known advisories. Confirm **public/private visibility**, GitHub account ownership and availability of `dalabrondog/RefundRadar`; none was assumed or changed.
2. Explicitly approve repository creation, initial local Git commit and push. Review whether push-triggered Actions should run immediately or remain disabled pending Linux review. Until approval, no root repository/commit/remote/push is created.
3. Immediately before an approved commit, rerun the candidate/secret/dependency checks and inspect the actual staged file list. Preserve secret/model/emulator exclusions; ignored files already tracked in a future repository still need explicit removal.
4. After a separately approved first push, review actual Linux CI, visibility, branch protection, available secret/push protection, Actions permissions and allowances. Keep provider secrets out of CI.
5. Treat deployment as separate approval: no billing, cloud resources, image publication, live credentials, bank integrations or native-data uploads accompany source publication.

**Phase 13A is complete. Publication is paused for explicit owner approval. The working application and original data are preserved.**

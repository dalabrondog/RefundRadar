# Phase 14 — cloud deployment status

Started **2 January 2027** with owner approval to merge the verified branch and deploy using free plans only. **Cloud deployment is stopped because the actual deployment-image security gate failed.** This report distinguishes completed GitHub verification from cloud work. **No verified live website URL exists yet.** Do not substitute a guessed Vercel/Railway URL.

## Authorization and stop conditions

- Merge `verify/phase13b-container` into `main`, run CI and review the deployment image before cloud provisioning.
- Firebase Spark, Railway Free and Vercel Hobby only. No billing activation, payment method, subscription, real payments or local-data migration.
- Owner assistance is required for sign-ins, new credentials, IAM grants and security approvals. Never paste secrets into chat, GitHub, screenshots, logs or frontend variables.
- Stop cloud work if a service requires payment or a security check fails. A previously accepted local-development advisory is not an automatic public-hosting exception.

## Completed changes

1. Merged the verified branch with an explicit merge commit: `3769dd07c036f4acfddb39c08ccf742a2ccbf896`. Both parents/history are retained; `main` was pushed without rewriting history.
2. Added `.github/workflows/deployment-image-security.yml`: public-repository Linux runner, read-only GitHub permissions, pinned checkout/upload actions, checksum-verified Trivy **0.77.0**, actual production Dockerfile build and current OS/Python/image-secret scan. It does not push an image or deploy an application. No provider credentials are supplied to CI.
3. Added `scripts/review-image-security.py`: rejects incomplete OS/Python scan evidence and blocks any reported vulnerability or secret. It writes only sanitized package/advisory metadata and a secret **count**; raw secret matches and image configuration are never uploaded. Development advisory exceptions are not applied.
4. Added this report. Existing application code, native `.env`, emulator exports and user data are unchanged.

The scanner binary SHA-256 was obtained from the official release API: `c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6`. Installation occurs only on the disposable GitHub runner, not the owner's Windows system. The scanner needs an up-to-date vulnerability database; inability to download/complete analysis must not be reported as a clean scan.

## Verification record

Local checks of the review script executed successfully for clean evidence, a vulnerable image, redaction of a synthetic secret match and rejection of incomplete evidence. These are tests of the gate, not results for the deployment image.

Main's [functional CI](https://github.com/dalabrondog/RefundRadar/actions/runs/53311596922) **passed** on `d4d34b09517bfec41437ebfb36fc14e48e61989b`: **362 backend tests in 34.14 seconds, 73 frontend tests across nine files**, TypeScript, lint, production build, real headless browser journeys, Auth/Firestore isolation and export/import/restart checks. The Git/history/build scan inspected **260 text files with zero findings**. The existing dependency review policy passed with its disclosed expiring development exceptions; that policy success does not override the failed full-image deployment gate. Both Compose configurations validated. The original merge's earlier CI was superseded by this later main push, not reported as independently passed. The report/evidence-only commit following this tested source changes no executable code or dependencies.

The actual [deployment-image scan](https://github.com/dalabrondog/RefundRadar/actions/runs/53311596948) completed on main commit **`d4d34b09517bfec41437ebfb36fc14e48e61989b`**. The Docker build and checksum-verified scanner installation succeeded. The review gate **failed as designed**, with **zero secret findings and 869 vulnerability entries**, covering **477 unique advisory IDs and 86 affected package names**. Entries can repeat an advisory for different binary packages; they are not 869 independently exploitable application bugs. **344 entries list a fixed version**; absence of a listed fix does not establish safety.

| Trivy-reported severity | Entries |
| --- | ---: |
| Critical | 7 |
| High | 169 |
| Medium | 388 |
| Low | 277 |
| Unknown | 28 |

Affected groups include the pinned Debian base's OpenSSL/Perl/SQLite/system libraries and OCR's native dependencies, plus Pillow and the image's pip tooling. The Dockerfile installs OCR dependencies but does not generally upgrade every pre-existing package in the digest-pinned base. Pulling the **same digest** does not refresh that base's packages. This explains why a fresh successful build and a small memory footprint can coexist with stale vulnerable components. It is a remediation hypothesis supported by installed-version evidence, not proof that every listed advisory is reachable through the app.

Representative findings and vendor checks:

| Component | Installed / scanner fix | Finding and qualification |
| --- | --- | --- |
| OpenSSL binary packages | `3.5.5-1~deb13u1` / `3.5.5-1~deb13u2` | `CVE-2026-31789`, Trivy Critical. [Debian's description](https://security-tracker.debian.org/tracker/CVE-2026-31789) identifies a 32-bit issue and low upstream severity; the tested image is x86-64. This is **not evidence of an exploitable Critical in this application**. Current Debian releases list newer fixes. Do not blindly equate scanner priority with reachability. |
| `libxml2` | `2.12.7+dfsg+really2.9.14-2.1+deb13u3` / none listed | `CVE-2026-6653`, Trivy Critical. [Debian](https://security-tracker.debian.org/tracker/CVE-2026-6653) lists trixie as vulnerable but calls it a minor issue/no-DSA. App reachability is not yet established. |
| `perl-base` | `5.40.1-6` / `5.40.1-6+deb13u1` | `CVE-2026-13221` (and two other scanner-Critical IDs). [Debian](https://security-tracker.debian.org/tracker/CVE-2026-13221) confirms the trixie fix. No app exposure claim is made. |
| Pillow | `13.0.0` / none listed | `CVE-2026-137940`, Medium; [upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). Existing ImageMath exclusion/TIFF rejection/process limits remain; the local-development exception was **not** silently expanded into hosting approval. |

Compact permanent evidence is in [verification/phase14-image-security.json](verification/phase14-image-security.json). The complete **sanitized** package/advisory list is [workflow artifact 18470877761](https://github.com/dalabrondog/RefundRadar/actions/runs/53311596948/artifacts/18470877761), retained until **9 January 2027**. Raw secret-match output/image configuration is not uploaded. Re-run the workflow for fresh evidence after artifact expiry or image changes.

No image/package remediation, allowlist expansion or security bypass was performed after this failure. Per the owner's explicit stop condition, cloud account/resource setup is paused. The next work should refresh/rebuild the base and available patched dependencies, assess remaining findings against vendor advisories and actual reachability, document narrowly scoped decisions for owner security review, and repeat security plus full resource/OCR/RAG/auth/persistence regression checks. Do not remove features to make a scanner pass. A blanket severity suppression or `--ignore-unfixed` is not a fix.

Previous Phase 13B measurements remain valid for their tested source/image: **782.58 MiB image, 323.32 MiB peak cgroup RAM, 400 MiB cap, zero swap/pressure/OOM events, 1.249 s cold health readiness**. They are not Railway-hosted measurements. See [the measured report](RAILWAY-DEPLOYMENT.md) and [source evidence](verification/phase13b-linux.json).

## Security remediation on `verify/phase14-image-security`

Local preparation and verification on **2 January 2027**. The branch starts at main `df54622f5ed2fc40f31b9c05388268bb3945bbff`. The owner explicitly approved verification-branch commits, pushes and CI; merging and cloud deployment remain unapproved. Docker is unavailable on this Windows host; Linux rebuild/scan/resource results must come from GitHub Actions, not be inferred from the local checks below. No cloud deployment or billing action is authorized by a verification run.

### Prepared remediation

- `backend/Dockerfile` now uses official **Python 3.14.11 slim-trixie**, digest `sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0`. The official Docker library entry and registry tag were checked; the amd64 child digest is `sha256:8548aabd3961a19911cca28aabb3791b9301a018a99af27e5105b49db1b15b12`. [Python's release page](https://www.python.org/downloads/release/python-31411/) identifies it as a supported 3.14 maintenance release. This changes only container Python; the original Windows 3.14.3 environment is preserved.
- The build runs `apt-get update` and `apt-get upgrade -y --no-install-recommends` before installing Tesseract English and required native libraries. This is **prepared build logic**, not evidence that a new image has already received those updates. Package versions will be captured from the actual image. Repository updates intentionally refresh the OS security state; identical Dockerfile text alone does not promise bit-for-bit identical future apt output.
- All normal/runtime/reference locks now use **Pillow 13.1.0**; input requirements enforce `>=13.1.0,<14`. [The upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) now lists 13.1.0 as patched. No other locked package version changed; optional reference Torch remains CPU-only. The Pillow 13.0.0 development exception was removed from `security/reviewed-findings.json`, so accidentally reintroducing it must fail audit policy. The five existing Firebase CLI advisory IDs and expiry are unchanged.
- The finished image removes pip and the ensurepip bundled installer **after** dependency installation and the explicit public model build. Neither is needed to serve requests; model/package installation during requests remains forbidden. Tesseract, English data, ONNX/FAISS, image codecs, analytics and application functionality remain. Required transitive OCR libraries are not blindly deleted to lower the finding count.
- The security workflow and container workflow recognize this verification branch. The strict gate still blocks **every** reported vulnerability/secret, including unknown/low severity and unfixed findings. No ignore file, broad exception, `--ignore-unfixed` or severity bypass was added. Resource verification remains independent so a security failure does not prevent collecting memory/accuracy evidence.
- `scripts/image-inventory.py` captures image ID/size, Python and installed OS/Python package versions using containers with networking disabled. It never dumps environment values. `review-image-security.py` now retains source-package/vendor-status/severity metadata without publishing raw secret matches. Both workflows remain read-only public-repository CI and never push a container image or deploy a service.
- `backend/tests/test_image_security_review.py` adds **11 cases** for complete evidence, all five severity classes without fixed versions, secret/environment redaction and rejection of incomplete scans. `verify-container.py` additionally checks patched Python/Pillow and absence of pip/ensurepip in the actual finished runtime.

### Complete retained report and individual review preparation

The first approved rebuilt-image run (`d3e1b52`) completed [ordinary verification](https://github.com/dalabrondog/RefundRadar/actions/runs/53331891709) and [400 MiB container verification](https://github.com/dalabrondog/RefundRadar/actions/runs/53331891693) successfully. Its [security scan](https://github.com/dalabrondog/RefundRadar/actions/runs/53331891733) remained failed: **524 entries / 338 unique IDs**, **zero secrets**, zero listed Debian fixes; severity counts were 1 Critical, 95 High, 224 Medium, 178 Low and 26 Unknown. This is an intermediate result, not final approval. The security image measured **823,018,641 bytes** and Python 3.14.11. Refreshing the base, OS patches and Pillow/removing pip resolved available fixes but did not eliminate unfixed native-library findings.

The next candidate builds **Tesseract 5.5.7** from the official tag in a separate compiler stage, SHA-256 **`0894a9a2082a6053a765843bf99802536e3640c8cc859711ae5d4c51bc0b821e`**. Debian stable still ships 5.5.0; [upstream releases](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.7) and [compile documentation](https://tesseract-ocr.github.io/tessdoc/Compiling.html) support the newer version. Recognition, legacy engine, image codecs, archive/curl support and the same Debian English traineddata remain; unused training/test tools, compilers and development headers are excluded from the finished image. CPU-native build tuning is disabled for portability. No Windows software is installed or upgraded.

Source-built Tesseract is explicitly recorded in `security/tesseract-component.json` and captured by image inventory; it is **not assumed covered by Trivy's dpkg catalog**. `scripts/review-tesseract-upstream.py` adds a mandatory current official upstream-advisory check, fails on unsupported ranges/incomplete evidence/network failure, and never creates a vulnerability exception. A local review of all **29** published advisories found 5.5.7 outside their affected ranges; the individual range/source evidence is in [verification/phase14-tesseract-upstream.json](verification/phase14-tesseract-upstream.json). Five extra boundary/fail-closed tests passed; the full final candidate must still run in CI. Unknown/unpublished issues and transitive library advisories remain separate risks. Final memory/accuracy/scan numbers below must be updated only from the completed candidate, not this earlier passing image.

Reviewed the complete retained sanitized list of **869 package/advisory entries** from the original scan, not just the critical examples. The original raw scanner JSON was deliberately not published because it could contain secret matches/image configuration; it is not available as a retained artifact. The sanitized list does retain every vulnerability ID, package, installed/fixed version and scanner severity.

An explicit offline official [Debian tracker JSON snapshot](https://security-tracker.debian.org/tracker/data/json) was downloaded once for version/status comparison (SHA-256 `787cc05b277f777851661cd91423e5c1ff43a7c6494ff17c249f10ce96d61c79`). **476 of 477** baseline unique advisory IDs matched Debian source-package records. Matching an ID does not establish affectedness of a different package/version: notably, Debian's Pillow package is separate from the PyPI Pillow installed here. Upstream/PyPI evidence governs that upgrade.

`scripts/triage-image-findings.py` creates a separate owner-review row for **every remaining package/advisory**, with installed/fixed versions, vendor trixie status/urgency/no-DSA note, official source link, preliminary application-exposure statement and an explicit **UNAPPROVED** decision. It cannot change scan results or approve an exception. The baseline run produced 869 rows in ignored `.tools/phase14/before-owner-review.csv`; a **post-remediation** owner-review register must be generated from the actual new Linux scan. Preliminary dependency/exposure classifications are not per-advisory exploitability proof.

For example, Debian currently still marks `libxml2`/`CVE-2026-6653` open in trixie with a minor-issue/no-DSA note. It is a transitive OCR library; accepted uploads are PNG/JPEG/WebP and Tesseract receives generated PNG, not arbitrary original documents. That narrows input paths but does not justify asserting every libxml2 issue unreachable. Shared native/TLS dependencies and base utilities likewise require advisory-specific review. These are **baseline risks to recheck**, not a claim that the refreshed image has the same findings. No remaining issue is automatically accepted because a vendor labels it minor or has not published a patch.

### Actual local results and pending Linux evidence

| Check | Before | Remediation-branch result |
| --- | --- | --- |
| Linux image Trivy vulnerabilities | 869 entries / 477 IDs | **Pending actual rebuild/scan** |
| Linux image secret findings | 0 | **Pending actual scan** |
| Locked Python dependency audit | Pillow advisory present | **0 known vulnerabilities**, fresh pip-audit against all pinned normal dependencies |
| Frontend dependency audit | 0 | **0** |
| Root tooling audit | Five reviewed advisory IDs | Same five reviewed IDs; policy passes, expiry unchanged |
| Automated test suite | 362 backend + 73 frontend = 435 | **373 backend + 73 frontend = 446 passed**; all 435 existing cases plus 11 gate cases |
| Type checking / lint / production build | Passed | **Passed**, executed by the full isolated runner |
| Native headless browser / auth / persistence | Passed | **Passed** with Pillow 13.1.0; real Auth Emulator registration/login/logout/401 recovery and cross-user isolation, all eight authenticated routes at 375/768/1440px, actual Firestore export/import and backend restart persistence |
| Linux peak memory / hard cap | 323.32 MiB / 400 MiB | **Pending actual cgroup verification**; old measurement is not substituted |
| Linux image bytes | 820,592,147 | **Pending actual image measurement** |
| Container OCR/RAG evaluation and cold startup | Previous scoped baselines passed | **Pending actual rebuilt-container execution** |

The full isolated native runner exited **0**; backend tests took **52.32 seconds**. It used a new `.tools/phase14/test-venv` with the updated locks, preserving `backend/.venv` and private `.env`. It exercised genuine local Tesseract/ONNX/FAISS, mocked payment providers and consented-generation fixtures, with **zero new genuine Gemini/Razorpay calls**. Standalone native evaluation retained **34/43 original, 35/43 contrast/threshold/auto**, zero incorrect fields/false positives/failed images; RAG retained **.90 Hit@1, 1.00 Recall@4, .95 MRR@4, 1.00 abstention** and valid provenance. These small synthetic evaluations are not general accuracy guarantees or Linux-image evidence. Existing transactions/sandbox orders were not imported into a cloud project. Full log and machine-readable local results remain in ignored `.tools/phase14/`; they are not public raw datasets or secret-bearing reports.

Commands executed include `uv pip compile` for all three locks (CPU reference retained), isolated `uv venv`/`uv pip install`, `node scripts/verify-phase10.mjs` with the new interpreter, pinned pip-audit via an isolated uv tool environment, both npm audits, audit-policy validation and targeted security/resource tests. CI definitions are prepared for the three independent jobs: ordinary full verification, actual-image security review, and 400 MiB/one-CPU/zero-swap container workload. Once branch publication is approved, monitor all three, investigate every remaining entry, and record actual before/after results here. **Do not merge or begin cloud setup until the owner reviews those results and approves proceeding.**

## Cloud setup sequence after the security gate passes

These are future steps, not resources created by this session. Recheck account-specific plan availability before each creation; stop at any payment/upgrade requirement.

1. **Owner sign-in and account confirmation.** Confirm personal Vercel Hobby, Railway Free eligibility/full outbound network access, and a Firebase Spark project with no linked billing account. Do not select Hobby on Railway (that is a paid plan), Blaze on Firebase, or Pro on Vercel. Accept account terms personally. Do not buy a domain.
2. **Firebase.** Create a separate empty project, skip Google Analytics unless explicitly needed, enable email/password Authentication only, and create one Standard/native Firestore `(default)` database in an agreed region. Choose production/locked rules; publish the repository's deny-all browser rules and required indexes to this explicit cloud project. Never use a CLI command that accidentally targets `demo-refundradar`; do not change local emulator aliases or import local exports.
3. **Identity and IAM approval.** Create a dedicated backend service account. Grant Firestore data access (`roles/datastore.user`, scoped as narrowly as supported) and only the Firebase Auth user-read permission needed by `verify_id_token(check_revoked=True)`, normally a custom role containing `firebaseauth.users.get`. Review any additional permission request individually. Do not grant Owner, Editor, broad Firebase Admin, or Token Creator by default. Server Firestore SDKs bypass browser rules: IAM plus verified-UID repository ownership is the security boundary. The owner must approve credential creation. Prefer a supported keyless federation path if available; otherwise privately create/download a dedicated service-account JSON, insert it directly into Railway as a **sealed** `REFUNDRADAR_GOOGLE_SERVICE_ACCOUNT_JSON`, restrict local access and plan rotation/revocation. Never commit the JSON or transfer it through chat.
4. **Reserve hosts without exposing an unconfigured service.** Create the backend service without an initial automatic Git deployment if the dashboard permits; select the exact main commit, repository root build context and `backend/Dockerfile`. Create/select the Vercel frontend project with root `frontend`. Obtain exact assigned HTTPS domains before completing CORS/Auth settings; do not invent them. Pause automatic Git deployments until both services are configured.
5. **Railway.** Follow [deploy/railway/backend.env.example](../deploy/railway/backend.env.example). Set production/Firebase/cloud modes, matching real project IDs, exact HTTPS CORS origin and allowed backend hosts including the provider healthcheck host. Remove all emulator variables. Configure one replica/worker, dynamic `PORT`, `/api/v1/health`, Serverless/sleeping and the Free resource limits. No model volume, database add-on or paid build setting. The image already includes Tesseract English, pinned ONNX/FAISS model/index and public analytics snapshot; it never downloads these during requests. Keep Gemini/Razorpay enable flags false until private credentials and free/Test restrictions are verified; their implemented functionality is retained.
6. **Vercel.** Use `frontend/vercel.json` and set `VITE_AUTH_MODE=firebase`, the real HTTPS backend `/api/v1` URL, and the Firebase **public web** project ID/API key/auth domain. Only these public identifiers belong in frontend config. Never add service-account, Gemini or Razorpay secrets. Set the exact assigned frontend domain in Firebase Authentication's authorized domains. Restrict the public Firebase web key to required APIs and supported website restrictions, then verify password/refresh/recovery requests still work. Do not wildcard all preview origins in backend CORS.
7. **Deploy and stage-test.** Only after configuration/security checks pass, deploy the reviewed backend and frontend versions. Create two owner-approved synthetic test accounts. Verify registration/login/logout/recovery, missing/expired/revoked credentials, all eight routes and no cross-user transaction/refund/dispute/complaint/sandbox access. Use synthetic screenshots; explicitly review OCR before save. Check real local RAG/citations/date filters, exact analytics values and persistence after restart/redeployment. No original local workspace is uploaded. Clean up only the newly created test records/accounts if approved.
8. **Provider verification.** Privately configure backend-only Gemini free/unbilled key and explicit free-tier confirmation; recheck the chosen model's current free availability and quotas. Exercise genuine consented public-context generation, sanitized quota errors, citations and complaint drafts without sending ledger facts. Privately configure only `rzp_test_` keys and a dedicated Test webhook secret. Verify genuine Test Checkout success/failure, signature validation, partial/full refunds, deduplication and Internet Test webhook delivery; never activate Live Mode, bank linking or real payments.
9. **Resource observation.** Record Railway's actual memory/CPU/egress/credits and container version. Repeat maximum-format OCR, mixed OCR/RAG and bounded concurrency. Stop periodic probes, wait at least the provider's idle interval and record actual sleep/wake latency/recovery without automatic mutation retries. Firestore gRPC traffic can prevent sleep. Health latency after an already-built image start is not an end-to-end wake measurement. Stop or suspend the service before exhausting free resources; never upgrade automatically.
10. **Publish evidence.** Update README with the actual browser-verified HTTPS website URL only after hosted checks pass. Record actual provider settings, costs, version/CI links and limitations here without secrets or personal account details.

## Free plans and limitations checked against official documentation

| Service | Free allowance / boundary | Verification still needed |
| --- | --- | --- |
| Railway Free | $0 plan; currently $5 usage/month, no credit card; up to 1 vCPU, 0.5 GB RAM/service and a 4 GB image | Actual account eligibility/outbound access, dashboard limits, credits and sleeping. A 24/7 guarantee is not implied. Stop instead of purchasing more usage. |
| Firebase Spark | No payment method; Firestore 1 GiB storage, 50K reads/day, 20K writes/day, 20K deletes/day, 10 GiB egress/month; email/password Auth is included | Real IAM/token verification, regional latency, quota overhead from shared request limits and account recovery limits. No SMS/phone authentication or Blaze features. |
| Vercel Hobby | Free personal/non-commercial portfolio hosting; capped usage | Account/HTTPS domain/build and SPA/auth headers; pause at free caps rather than upgrade. |
| Gemini | Only explicitly unbilled/free model usage and bounded consented requests | Actual model availability and provider quota; never paid fallback. |
| Razorpay | Test Mode only; no real money | Account-specific Test access and genuine hosted Test integrations. |

Expected owner charge is **$0 while all services remain on the above free plans and within their caps**. This is a conditional plan, not a measured monthly bill or a promise of continuous availability. Resource exhaustion may require pausing the portfolio application. Cloud Run/Blaze, paid Railway Hobby, Vercel Pro, credit purchases and domains are outside authorization.

Official sources checked on 2 January 2027:

- [Railway Free](https://docs.railway.com/pricing/free-plan), [plans](https://docs.railway.com/pricing/plans), [Serverless/sleeping](https://docs.railway.com/deployments/serverless), [sealed variables](https://docs.railway.com/variables).
- [Firebase pricing](https://firebase.google.com/pricing), [Firestore IAM](https://firebase.google.com/docs/firestore/security/iam).
- [Vercel Hobby](https://vercel.com/docs/plans/hobby), [personal/non-commercial restriction](https://vercel.com/legal/terms).
- [Trivy official release](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0), [container vulnerability/secret scanning](https://trivy.dev/docs/latest/target/container_image/).

## Hosted results and remaining limitations

No cloud sign-in, credential creation, IAM grant, Firebase database, Railway/Vercel resource, application deployment, genuine hosted provider call, billing action or local-data migration has been performed. Hosted authentication/isolation/OCR/RAG/analytics/persistence, sleep/wake, Railway usage and the live URL therefore remain **unverified**. Security gate results determine whether setup may proceed.

All **27** recorded original local export/backup/private-configuration fingerprints match the previous preservation baseline. Native development servers and the original workspace were not reset or modified. No credentials were requested or exposed because setup stopped before cloud provisioning. The README deliberately retains its truthful no-hosted-application status and links here.

**Next action:** remediate/review the deployment image and repeat both security and resource/functional gates. Account sign-in/credential/IAM assistance should be requested only when this blocker is resolved; no payment or broad risk acceptance is requested here.

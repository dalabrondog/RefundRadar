# Ten-phase roadmap

## Phase 14 — cloud deployment paused at security review

Owner approved merging the verified Phase 13B branch and free-only cloud deployment on 2 January 2027. The branch was merged into main (`3769dd0`). A new actual-image OS/Python/secret review on `d4d34b0` completed and blocked deployment: 869 scanner entries across 477 advisory IDs/86 packages, zero secret findings. Scanner severity is not proof of application exploitability; vendor differences and remaining remediation require review. No security exception was widened, cloud resource created, billing enabled, provider call made or local data migrated. Account setup and hosted verification remain paused under the owner's stop condition. See [LIVE-DEPLOYMENT.md](docs/LIVE-DEPLOYMENT.md) for CI results, evidence, free-plan limits and the future setup sequence.

## Phase 13B — Railway Free compatibility

Verified on the owner-approved `verify/phase13b-container` branch: 362 backend and 73 frontend tests, browser/Auth/Firestore restore journeys, security review gates and actual Linux container checks passed. The image measured 782.58 MiB; peak cgroup RAM was 323.32 MiB under a one-CPU, 400 MiB, zero-swap limit, with unchanged OCR/RAG accuracy. Sequential OCR phases, bounded uploads/native pools, WebP canvas reduction and serialized atomic quota reservations preserve all features. Cold health readiness was 1.249 seconds; restart 1.640 seconds. Source/CI fixes and measured evidence were pushed only to the verification branch. No merge, application deployment, cloud provisioning or billing activation occurred. Actual Railway/Firebase setup, staging/provider/security review and separate deployment approval remain later gates. See docs/RAILWAY-DEPLOYMENT.md and docs/verification/phase13b-linux.json.

## Phase 12 — hosting readiness and security

Implemented locally: Firebase Auth integration and Auth Emulator flows, protected routes, verified-identity workspace isolation, explicit cloud adapter preparation, admin-only reset/replay, request/processing quotas, Vercel frontend configuration and full-feature Linux container preparation. See docs/HOSTING-READINESS.md for actual checks, measurements and remaining blockers. No cloud resources, billing, migration, deployment, commit or push occurred. Stop after Phase 12; deployment requires separate approval. The original ten-phase roadmap below remains historical.

The ten authorized phases are delivered as a local portfolio prototype. Final native verification passed **320 backend tests and 62 frontend tests**, type checking, linting, production build and actual headless browser workflows. The normal Firestore workspace and five sandbox orders remain unchanged. Docker and GitHub workflow files are prepared; **container execution and remote CI execution remain unverified**. See [the final technical audit](docs/FINAL-TECHNICAL-AUDIT.md) for measured evidence, known advisories and limitations. Stop after Phase 10 and await owner review.

| Phase | Verified status | Focus and evidence |
| --- | --- | --- |
| 1 | Complete | Local React/TypeScript/FastAPI foundation, health/info endpoints, environment settings and tests |
| 2 | Complete; browser regression checked in Phase 10 | Operations shell, synthetic data, transaction/refund/dispute UI and design system; React deduplication/prebundling preserves the earlier blank-screen fix |
| 3 | Complete; isolated API/browser lifecycle checks pass | Backend simulator, independent state machines, integer-paise balances, atomic reservations/events/receipts; [PHASE3.md](docs/PHASE3.md) |
| 4 | Complete; deterministic and browser checks pass | Versioned sourced RBI rules, India calendar dates, educational compensation, editable drafts and limited escalation timing; [RBI-RULE-ENGINE.md](docs/RBI-RULE-ENGINE.md) |
| 5 | Complete; real export/stop/import and backend restart verified | Loopback-only Firestore, consistent snapshots, persisted receipts, backup/restore and failure diagnostics; [FIRESTORE.md](docs/FIRESTORE.md) |
| 6 | Complete; real English OCR and Firestore/browser review verified | Tesseract/OpenCV extraction, bounded local processing, uncertain fields and mandatory human review; [OCR-PIPELINE.md](docs/OCR-PIPELINE.md) |
| 7 | Complete; local RAG reverified, genuine Gemini evidence retained | Pinned CPU Sentence Transformers/FAISS, dated citations, local facts and opt-in unbilled Gemini; no new external calls in Phase 10; [AI-RAG.md](docs/AI-RAG.md) |
| 8 | Complete; mocked E2E reverified, genuine Test API evidence retained | Standard Checkout, signatures, durable intents/reservations, partial/full refunds and deduplication; genuine internet webhook delivery remains unconfigured; [RAZORPAY-SANDBOX.md](docs/RAZORPAY-SANDBOX.md) |
| 9 | Complete; source/offline and browser checks pass | Pinned PhonePe Pulse ETL, Decimal INR, 35 quarters/36 states, calendar growth, public charts/tables/CSV/license separate from workspace totals; [PAYMENT-ANALYTICS.md](docs/PAYMENT-ANALYTICS.md) |
| 10 | Complete for available native environment; runtime limitations recorded | Isolated tests/browser review, security fixes/scans, prepared optional Docker/CI, complete technical inventory, current README, screenshots and demo; Docker absent and remote CI not run |

Individual transaction records remain synthetic. Public analytics uses one official published aggregate release and never estimates failure/refund rates or compensation. No real money, bank integration, billing activation, paid fallback, deployment, commit or push is authorized. New development requires owner review and explicit scope.

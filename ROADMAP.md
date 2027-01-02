# Ten-phase roadmap

## Phase 13B — Railway Free compatibility

Local implementation and verification: quantized pinned ONNX embeddings with unchanged scoped retrieval metrics, sequential OCR worker phases, bounded uploads/native thread pools, WebP canvas reduction, shared analytics labels, Railway hosted-mode guards, sealed Firebase server credentials, Railway IaC preparation, container/runtime locks and safe read-only cold-start retry. Final verification passed 362 backend and 73 frontend tests; the authenticated maximum-input workload peaked at 371.7 MiB Windows RSS with unchanged accuracy. The actual Linux Docker/cgroup workflow is prepared locally; image size and Linux peak remain unmeasured pending approval to commit/push `verify/phase13b-container`. No deployment, cloud resources, billing or Git changes were published. Deployment approval remains a separate later gate. See docs/RAILWAY-DEPLOYMENT.md.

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

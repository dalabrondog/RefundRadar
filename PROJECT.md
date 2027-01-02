# Project requirements and scope

## Phase 13B scope

Prepare Railway Free compatibility without deploying, creating resources, enabling billing, changing private configuration/data, removing features or committing/pushing. Preserve the native emulator workflow. Quantized retrieval must meet the existing evaluation before replacing the runtime. Complete workload memory, Linux container verification and free-credit limits remain explicit deployment gates; ordinary-workload results alone do not prove hosted feasibility. See docs/RAILWAY-DEPLOYMENT.md.

## Phase 12 current scope

Phase 12 adds opt-in Firebase Auth Emulator development, email/password authentication, protected React routes, backend Firebase ID-token verification, private UID-scoped workspaces, explicit cloud Firestore preparation, rate limits and deployment configuration. Native local mode and existing records remain intact. No cloud project, billing, public deployment, migration or Git publication is authorized. See docs/HOSTING-READINESS.md for verification and remaining gates. Earlier phase scopes below are historical.

## Final authorized scope

Phase 10 supersedes historical phase stop instructions below. Preserve all Phases 1-9; the current delivery adds local security hardening, reproducible isolated verification, optional Docker packaging, prepared CI and portfolio documentation. Native Windows is the measured environment. Docker and remote CI execution remain unverified; no deployment, billing, commit or push is authorized. See [the final audit](docs/FINAL-TECHNICAL-AUDIT.md) and [current setup](README.md). Stop after Phase 10 and await owner review. Historical sections below explain implementation decisions rather than current authorization.


## Phase 9 current scope

Phase 9 is approved: official pinned PhonePe Pulse transaction ingestion, local processed public data, typed read-only analytics APIs and the existing Payment Analytics route with coherent quarter/state/metric filters, trends, categories, rankings, comparisons and CSV. Preserve all prior features. Published aggregates are explicitly permitted here and never merged with synthetic workspace or Razorpay Test records. No failure/refund rates, compensation, real individual financial data, paid services, map/boundary bundle, public deployment or Phase 10. See docs/PAYMENT-ANALYTICS.md for actual provenance, metric definitions and verification. Earlier scopes below remain history.

## Phase 8 current scope

User-approved Razorpay Test Mode integration supersedes the historical Phase 7 stop instruction below. Phase 8 is complete: separate provider orders/payments/refunds, Standard Checkout, server signature/API verification, durable intents/reservations, webhook deduplication, Firestore persistence and responsive UI. Genuine hosted success/failure and processed partial/full refunds passed using privately configured Test credentials. Backend restart preserved provider records; the internal ledger remained unchanged. Genuine webhook internet delivery is not configured; local signed replay is separately labelled. No live activation, bank linking, billing, public tunnel or Phase 9. See docs/RAZORPAY-SANDBOX.md. Prior scope sections remain history.

Phase 7 is complete: scoped RBI catalog ingestion, pinned local CPU embeddings/FAISS, source-backed Assistant UI, read-only deterministic context/drafts and opt-in official Gemini SDK integration. Genuine Gemini responses and headless browser workflows passed with the user's secure backend key and confirmed unbilled Free tier project. Preserve Phases 1–6. Stop after Phase 7; Phase 8 requires approval. See docs/AI-RAG.md for actual metrics, privacy boundaries and limitations. Historical phase scopes below remain implementation history.

RefundRadar is an AI-powered application vision focused on Indian digital payment disputes, refund tracking and financial awareness. Its purpose is to demonstrate full-stack development, backend engineering, cloud database concepts, AI integration, rule engines and automated testing as a student portfolio project.

## Phase 1 acceptance criteria

- Separate React/TypeScript frontend and modular FastAPI backend.
- Vite, Tailwind CSS and React Router configured; polished landing page with checking, online and offline backend status, plus manual retry.
- Reusable API client; GET /api/v1/health and GET /api/v1/info with typed response schemas.
- Local CORS allowlist, environment settings and secret-free .env.example files.
- Backend virtual environment, endpoint tests, frontend type checking, lint and production build.
- Documentation, agent instructions, ignore rules and reserved sample-data directory.

## Constraints

Local prototype only. Synthetic data only. No real financial transactions, bank-account integrations, paid services, billing activation or public deployment. Never hardcode credentials. Never commit or push without explicit permission. Explain important implementation choices in beginner-friendly language.

## Deferred scope

No dashboard, authentication, persistent database, rule engine, AI model, RAG, OCR, payment sandbox, analytics, Docker or CI integration in Phase 1. Planned technologies are candidates for later approved phases, not currently implemented capabilities.

Further phases require user approval. The ten-phase breakdown in ROADMAP.md is a proposed sequence because only Phase 1 was specified in detail.

## Phase 2 authorized scope

The user approved a frontend operations workspace, shared synthetic data, transaction management UI, refund/dispute timelines, design system and interaction tests. These features are implemented locally in memory. This supersedes the Phase 1 deferred-dashboard statement for frontend work only. Backend transaction simulation, persistence and later integrations remain deferred. Expected dates are synthetic; regulatory calculations belong to the later rules phase. See docs/PHASE2.md for verification limitations.

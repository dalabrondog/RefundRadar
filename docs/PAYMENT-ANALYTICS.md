# Phase 9 — Payment Analytics and Data Engineering

Phase 9 implements a read-only PhonePe Pulse analytics dashboard at `/analytics`. Published platform statistics are separate from the synthetic workspace and Razorpay Test Mode records. Phase 10 is not authorized.

## Resumption verification — 27 December 2026

After the interrupted session, inspection found the Phase 9 implementation, processed dataset, documentation and previous passing verification evidence intact. No missing feature or unfinished implementation was found; the remaining work was restoring stopped services and completing a fresh verification/handoff. Application source and the processed dataset were preserved without reimplementation or downloading a new release. Previous generated evidence was copied to `.tools/phase9-before-resume-20261227-184008` before rerunning the verifiers.

All services were stopped. The default `.emulator-data` export was older than the verified Phase 8 backup, so Firestore was started through the existing restore script with `.emulator-backups/2026-12-27T11-55-15-644Z`. Exact comparison with the saved proof confirmed all **15 internal transactions and 5 sandbox orders** were retained. The backend and Vite were restarted. On a future restart before a graceful emulator export, use that verified restore path rather than the older default save.

Fresh results: **306 backend tests passed in 30.91s**, including explicit emulator and restored-export proof; **62 frontend tests passed in 10.52s**; TypeScript, lint and production build passed. The independent raw-source verifier checked all **2,590 file hashes** and source/API statistics. The actual headless browser verifier passed filters, metrics, historical points, tooltips, comparisons, sorting, pagination, CSV/license downloads, error/retry, workspace-outage separation and all four responsive widths, with no page exceptions or external browser requests. Rendered screenshots were inspected. Independent CSV parsing again confirmed all 31 Karnataka districts, exact source values and included license text.

The processed checksum remains `f074e7959d2845eb418170bbe1235bcd6798c3d92a97d8b5479a09e95810659d`. The prior byte-identical offline rebuild evidence remains valid; rebuilding or fetching again was unnecessary. Services remain on frontend 5173, backend 8000, Firestore 8080 and Emulator UI 4000. No Phase 10 work, dependency installation, live payment/provider mutation, billing change or Git commit/push was performed.

## Official source, provenance and license

- Repository: https://github.com/PhonePe/pulse
- Data hub: https://www.phonepe.com/pulse/data/
- Definitions: https://www.phonepe.com/pulse/metric-definitions/
- Pinned revision: `1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c` (Q3 2026 release).
- Source retrieved/revalidated: **2026-12-27T12:32:45.637626+00:00**. The fetch receipt is kept separately from the source checkout; offline rebuilding preserves that timestamp rather than pretending to download again.
- License: **Community Data License Agreement – Permissive 2.0**. The original agreement is included in `data/phonepe/LICENSE`, exposed through the API and downloadable from the dashboard. CSV exports contain its pinned URL and full agreement text in the first row's license column, applying to all rows. Attribution is explicit; there is no PhonePe endorsement claim.

Coverage comes from the actual retrieved files, not today's quarter:

| Coverage | Actual snapshot |
| --- | --- |
| Periods | 2018 Q1 through 2026 Q3, 35 calendar quarters |
| State/UT identifiers | 36 |
| Relevant JSON source files | 2,590; 3,419,800 bytes |
| Normalized aggregates | 28,700: 35 national, 1,260 state/UT, 27,405 district rows |
| Category rows | 3,884; actual labels retained as `P2P`, `Retail`, `Utility` |
| Processed JSON size | About 10.1 MB, including row provenance and all source hashes |
| Missing calendar periods | None in this snapshot; 2026 Q4 is not available |

This is one restated source release. Do not join it to earlier repository revisions: source definitions and historical figures changed. Category amounts are absent in this release and remain null; they are never estimated from counts. Some source files contain fewer categories; omitted records are not fabricated as zeros.

PhonePe's published metrics describe successful payments initiated by its customers or received by its registered merchants. This is not an all-India/UPI market dataset. No refund or failure denominator, chargeback evidence, compensation eligibility or prediction can be inferred from it.

## Ingestion architecture

`backend/scripts/ingest_pulse.py` explicitly fetches a pinned public Git revision using a sparse, blob-filtered checkout. It retrieves `data/aggregated/transaction` and `data/map/transaction`, plus root documentation/license. It does not download user, merchant or top-N datasets, execute source code, fetch production credentials, or activate services.

`app/services/analytics_ingestion.py` reads and validates JSON, rejects duplicate object keys, checks envelopes/paths/instruments, normalizes geographical IDs, preserves decimal monetary strings, extracts year/quarter and detects duplicate facts. Counts must be nonnegative integers; booleans, strings and nonfinite/negative metrics are invalid. Missing numeric values stay null. A source checkout is checked against its Git inventory, so an accidentally missing local file cannot silently become a zero or disappear.

The normalizer validates national/state category counts against the matching state-map totals, and audits district count/value reconciliation. It writes a validated local snapshot plus checksum manifest and license. Invalid input never replaces the previous good dataset. File replacements are atomic individually; a concurrent read during a multi-file update can fail checksum validation temporarily. Update with services idle, then restart; there is no hot-reload or automatic remote refresh.

`AnalyticsService` lazily validates and caches the processed file under a lock. Request handling makes no network calls and imports no ledger, Firestore, Gemini or Razorpay service. Missing/corrupt data yields a clear 503 while process health still works. Local Firestore failure does not block the analytics page; browser verification injected a workspace-only outage to confirm this separation.

Pandas was not needed for roughly 29,000 normalized records. Standard-library JSON, Decimal, hashes, pathlib and Git keep the pipeline small and reproducible. No new dependency, chart package, system software, paid service or cloud infrastructure was installed.

## Data schema and integrity

`app/models/analytics.py` defines:

- `Aggregate`: year, quarter, level (`national`, `state`, `district`), namespaced region/state IDs, count, INR decimal string, average INR, source path and derived flag.
- `Category`: year/quarter/region, original category label, count, optional value and API-computed count share.
- `Metadata`: revision, retrieval time, license/hash, periods, regions, row/file counts, per-file hashes, methodology, missing periods and reconciliation results.
- Typed summary, growth, trend, ranking and comparison responses.

Geographical identifiers are normalized source labels, **not ISO or official administrative codes**. A district is namespaced by state, e.g. `karnataka:bengaluru-urban-district`. No arbitrary alias merges or boundary conversion is applied. District names/boundaries can change; no constant-boundary district growth is claimed.

Money in this dataset is **INR**, distinct from the simulator's integer paise. JSON numbers are parsed with Decimal, preserving published fractional rupees, including fractions smaller than a paisa. Public API/CSV monetary values are decimal strings. Full currency display uses Indian grouping and exact decimal rounding; chart heights use floating-point projections only for visual scaling. Current published counts fit JavaScript's exact integer range.

All national/state category counts and district counts reconcile in this release. District value sums differ from published state amounts by more than INR 0.01 in **205 state-quarter pairs**; the maximum absolute residual is **INR 0.304378**. These small source residuals are reported rather than redistributed. State/national values use the state-map records; district charts use district records independently. They are never added together.

## Metric definitions

| Metric | Calculation |
| --- | --- |
| National transaction count/value | Sum of state/UT map rows once; never plus categories, districts or top-N rows |
| State/UT count/value | Published national-map record for that region and quarter |
| District count/value | Published district record under its parent state and quarter |
| Average transaction value | Total value / count, displayed to 2 decimals, half-up; no arithmetic mean of regional averages |
| QoQ change | `(current − preceding calendar quarter) / preceding × 100` |
| YoY change | Same calculation against the same quarter one year earlier |
| Category share | Category count / selected region's total count × 100 |
| Rankings | Descending chosen metric; missing values last; deterministic name tie-break |

Average-value growth uses unrounded ratios before final percentage rounding. Missing comparison periods and zero/missing denominators produce null, displayed as **Not comparable**. Missing periods remain labelled gaps in trend responses rather than connecting observations as if consecutive. Shares are rounded independently, so displayed percentages can differ slightly from 100% in other selections.

## API endpoints

All are read-only under `/api/v1/analytics`:

| GET endpoint | Parameters / result |
| --- | --- |
| `/metadata` | Provenance, coverage, limitations, processed checksum and full license; excludes the large per-file hash map |
| `/periods` | Actual available year/quarter pairs |
| `/summary` | `year`, `quarter`, optional normalized `state`; metrics, QoQ/YoY |
| `/trends` | Same filters; all calendar quarters through selection, explicit missing rows |
| `/categories` | Same filters; published categories and count shares |
| `/states` | `year`, `quarter`, `metric=count|value_inr|average_inr` |
| `/districts` | Same plus required `state` |
| `/compare` | Same period/metric plus 2–5 distinct repeated `states` parameters |
| `/license` | Full plain-text original agreement |

Invalid year/quarter/metric filters return 422. Unavailable periods/regions/categories/districts return a specific 404; a missing/invalid snapshot returns 503. No endpoint accepts refund-rate, compensation or synthetic-data mixing parameters.

## Frontend and interaction design

The existing React Router analytics route is active. It uses the shared API client and typed analytics service. Year options come from the dataset; changing years chooses an available quarter and never invents Q4. Summary, trend, categories and district/region results share a coherent filter selection. Previous figures remain explicitly labelled while updating; CSV/old chart actions are disabled. Aborted older requests cannot replace a newer selection.

Charts use native HTML/CSS bars, shared scales and exact-value focus/hover tooltips. A shared provider prevents competing tooltips, with Escape dismissal. Clicking a historical quarter updates the dashboard. Category distribution is count-only because category monetary values are not published. The state comparison is labelled as a same-quarter national benchmark independent of the page's state filter. It rejects duplicate states.

Ranked charts replace an unverified geographic map. Detailed tables, sortable headers with `aria-sort`, contained keyboard-focusable scroll regions and pagination provide alternatives to charts. CSV includes **all filtered rows**, not only the visible page, exact source values, period, scope, source path/revision and license. It protects spreadsheet formula cells. Data license download works separately too.

The public page replaces the synthetic demo-date/New Transaction header with its public scope. Workspace refund metrics and provider sandbox records remain on their own pages, with clear links. Palette, typography, reduced-motion behavior and existing features are preserved. Mobile review found a grid min-content overflow; explicit shrinking tracks fixed it without hiding document overflow.

## Windows reproduction

From the project root, using the existing Python environment:

```powershell
# First fetch/revalidation; only official relevant source subtrees.
backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py --fetch
# Offline rebuild from the pinned local cache, retaining source retrieval time.
backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py
# Restart the backend in its normal terminal afterward.
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Keep the emulator and Vite running as documented in README. No PhonePe API key or external credential is needed. A fresh install can use the checked-in/local processed snapshot without Git/network access at runtime. Git/network is needed only for explicit source fetching; rebuilding requires the existing raw cache and retrieval receipt.

## Verification and evidence

Executed independent source comparison: `backend/.venv/Scripts/python.exe backend/scripts/verify_pulse_sources.py`. It recomputes raw source totals and growth, checks categories/districts, and verifies all **2,590 file hashes** rather than comparing one API response to another. Examples for 2026 Q3:

| Statistic | Independently matched source/API value |
| --- | --- |
| National transaction count | 40,371,005,013 |
| National value (INR, published precision retained) | 45,129,388,368,271.25387287 |
| National average value | INR 1,117.87 |
| Karnataka count | 4,743,862,986 |
| Karnataka value | INR 5,386,018,642,650.922 |
| Bengaluru Urban district count | 2,281,897,410 |
| Karnataka districts | 31 |

Executed `node scripts/verify-analytics-browser.mjs` using actual processed data, FastAPI and separate headless Chrome. Filters, metric changes, 35 historical points, quarter selection, focused/hovered tooltips/Escape, comparison duplicate handling, sorting, pagination, CSV/license downloads, error/retry and 375/768/1024/1440px layouts passed with no page exceptions or external browser requests. Only the intentional error-state checks inject failed requests. Screenshots were inspected. CSV was independently parsed with Python's csv module: 31 district rows, exact source count sum and decimal value retained, full license text included.

The final complete backend suite passed **306 tests in 57.71s**, including explicit Firestore/restored-proof opt-in with no skips. **62 frontend tests passed in 11.09s**, and TypeScript, lint and production build passed. Offline reprocessing produced a byte-identical dataset: SHA-256 `f074e7959d2845eb418170bbe1235bcd6798c3d92a97d8b5479a09e95810659d`. Earlier tooltip/selector/type-check failures were corrected before success; jsdom checks are not treated as visual review. Exact commands are recorded in docs/COMMANDS.md.

## Dependencies and changed files

No dependencies were added. Inspected runtime versions: Python 3.14.3; FastAPI 0.168.3; Pydantic 2.14.4; Uvicorn 0.58.0; requests 2.34.2; Firestore client 2.34.3; Node 24.14.1; npm 11.11.0. Existing frontend versions are React 19.3.1, TypeScript 7.0.2, Vite 8.4.4, Tailwind 4.3.5 and React Router 7.18.8; browser automation uses Playwright 1.66.1. Standard-library JSON/Decimal and native HTML/CSS charts handle Phase 9 without pandas or a chart library. Existing lockfiles remain synchronized.

| Area | Created or updated files |
| --- | --- |
| Public dataset | `data/phonepe/{pulse.json,manifest.json,LICENSE,README.md}` |
| Backend | `app/models/analytics.py`, `app/services/{analytics,analytics_ingestion}.py`, `app/api/v1/analytics.py`; updated `app/main.py`, system router/model/version |
| Pipeline/verification | `backend/scripts/{ingest_pulse,verify_pulse_sources}.py`, `scripts/verify-analytics-browser.mjs`, root npm scripts |
| Frontend | `src/pages/Analytics.tsx`, `src/components/AnalyticsChart.tsx`, `src/models/analytics.ts`, `src/services/analytics.ts`; updated `src/App.tsx` and `src/index.css` |
| Tests | `backend/tests/test_analytics.py`, `frontend/src/analytics.test.tsx`; updated system and workspace navigation compatibility expectations |
| Documentation | README, PROJECT, ARCHITECTURE, ROADMAP, AGENTS, DESIGN, COMMANDS and this report |

Backend/frontend paths are relative to their respective directories unless explicitly prefixed. The normal private `.env` credentials were never printed or changed for analytics. Existing synthetic transaction, refund, dispute, OCR, regulatory, Gemini RAG and provider-test workflows were preserved.

Evidence lives in ignored `.tools/phase9/`: source audit, browser report, rendered screenshots and downloaded public CSV/license. The synthetic workspace and all five genuine Razorpay Test Mode orders remained unchanged during analytics verification. No external AI/provider payment was triggered. No commit, push, billing change, public deployment or Phase 10 work occurred.

## Limits

- The snapshot ends at 2026 Q3; no freshness or future-quarter guarantee. Updates are explicit and pinned, never a request-time download.
- Platform coverage and source methodology limit interpretation; do not extrapolate to the national market or refund/failure outcomes.
- Category values, missing observations and unsupported geographical periods are never manufactured.
- District boundaries can change, and source value residuals remain visible.
- Public data is a small local JSON snapshot, not a distributed warehouse; larger datasets would need a different storage/query plan.
- Browser checks do not certify all screen readers or physical devices. No map/boundary data is bundled.

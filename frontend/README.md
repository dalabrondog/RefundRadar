# RefundRadar frontend

React 19, TypeScript, Vite, Tailwind CSS and React Router provide eight routes: Overview, Transactions, Refund Tracker, Disputes, AI Assistant, Payment Sandbox, Payment Analytics and Settings.

From this directory, run `npm.cmd ci` and `npm.cmd run dev`. The API defaults to http://localhost:8000/api/v1; `VITE_API_BASE_URL` is public configuration and must never contain secrets. All data access goes through `src/lib/api.ts`; FastAPI owns balances, transitions and regulatory calculations. There is no production fixture fallback or direct browser Firestore access.

Checks: `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run build`. Vitest/jsdom checks interactions; actual headless browser evidence comes from the root Phase 10 runner.

See [root setup](../README.md), [design rules](../docs/DESIGN.md), [architecture](../ARCHITECTURE.md), [verification evidence](../docs/FINAL-TECHNICAL-AUDIT.md) and [optional Docker](../docs/DOCKER.md). Firestore preserves backend restarts; emulator persistence requires export/import. Stop after Phase 10 and await review.

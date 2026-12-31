# Phase 1 verification

Current Phase 4 results are in [PHASE4-VERIFICATION.md](PHASE4-VERIFICATION.md). The entries below are historical Phase 1 results.

Executed on 20 December 2026 (Asia/Kolkata).

| Check | Result |
| --- | --- |
| Backend pytest | 5 passed in 0.67 seconds, no warnings |
| Frontend TypeScript check | Passed |
| Frontend Oxlint | Passed |
| Frontend production build | Passed, Vite 8.4.4 |
| npm installation audit | 0 vulnerabilities reported |
| Live health and info endpoints | Expected JSON returned |
| Live CORS request | Allowed localhost:5173 origin |
| Vite localhost:5173 | HTTP 200 |
| Browser visual/interaction checks | Unavailable: browser access host unavailable |

Tests cover exact endpoint responses, allowed and rejected CORS preflights, and environment configuration. The initial run passed with a dependency deprecation warning; switching the test dependency to Starlette's preferred httpx2 removed the warning.

HTTP reachability and CORS were verified with running services. React execution, visual layout and online/offline UI transitions were not observed in a browser.

Manual check: start both services, open http://localhost:5173 and confirm Backend online. Stop FastAPI, click Check connection again and confirm Backend offline. Restart FastAPI and retry to confirm recovery. Also inspect a narrow window and keyboard focus.

Installed frontend dependencies: React/React DOM 19.3.1, React Router DOM 7.18.8, Vite 8.4.4, TypeScript 7.0.2, Tailwind and its Vite plugin 4.3.5, React Vite plugin 6.3.1, Oxlint 1.98.0 and type definitions. Exact versions are in package-lock.json.

Installed backend dependencies: FastAPI 0.168.3, Pydantic 2.14.4, Pydantic Settings 2.16.4, Uvicorn 0.58.0, Pytest 9.2.0 and httpx2 2.18.1. requirements.txt pins all resolved packages. The virtual environment uses Python 3.14.3. No future integrations or cloud services were activated.

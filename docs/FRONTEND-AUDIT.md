# Frontend design, usability and accessibility audit

Completed 27 December 2026 after Phase 4. This is a refinement pass, not Phase 5. Branding, palette, backend contracts, lifecycle rules and regulatory calculations are preserved. No dependencies were added and no commit/push was made.

## Method and coverage

Read docs/DESIGN.md and inspected React routes, shared components, providers, forms, API client, styles and existing tests. Used actual desktop Chrome through native computer use; the browser connector was unavailable. Inspected rendered screenshots and accessibility state. Responsive checks used Chrome's device toolbar, not jsdom. Screenshots were inspected during the tool session; no screenshot archive or automated visual baseline was created.

| Page | Desktop 1536px | Tablet 768px | Mobile 375px | Focus of review |
| --- | --- | --- | --- | --- |
| Overview | Reviewed before/after | Reviewed | Reviewed before/after | Summary density, alert, charts, deadlines, scrolled activity |
| Transactions | Reviewed before/after | Reviewed | Reviewed before/after | Filters, export wrapping, table overflow, empty/recovery states |
| Refund Tracker | Reviewed before/after | Reviewed | Reviewed before/after | Repeated record surfaces, estimates, timeline actions, expanded calculator |
| Disputes | Reviewed before/after | Reviewed | Reviewed before/after | Case hierarchy, date/action alignment, expanded escalation form |
| AI Assistant | Reviewed before/after | Reviewed | Reviewed before/after | Honest unavailable state and useful next action |
| Payment Analytics | Reviewed before/after | Reviewed | Reviewed before/after | Heading wrapping, unavailable state and navigation |
| Settings | Reviewed before/after | Reviewed | Reviewed before/after | Definition list, exports and reset confirmation |

Supplementary screenshots covered Overview at 1024px and 1440px, Settings at 1024px, the missing-route fallback/recovery at desktop, New Transaction at mobile, and transaction details/regulatory assessment/complaint editor at desktop and mobile. Reviewed both initial and selected scrolled content. This matrix does not imply every possible data value, expanded section or interaction was exercised at every width.

## Findings and corrections

| Finding | Correction |
| --- | --- |
| Repeated uppercase prototype/roadmap labels and backend implementation copy competed with financial information | Removed eyebrow headings and Later badges; shortened transaction/refund copy; kept educational and regulatory notices |
| Each refund had its own bordered card and generous vertical spacing | Grouped records in one list surface, reduced padding, retained urgent left rule and clear timeline action |
| Mobile dispute dates squeezed into a very narrow flex remainder | Replaced mobile row layout with explicit two-column grid; reference/merchant span the row, date/status and amount/action align predictably |
| Placeholder pages were oversized and centred with decorative roadmap copy | Compact left-aligned unavailable panels with links to working calculator/overview workflows |
| Mobile export buttons and page actions wrapped awkwardly | Non-wrapping action labels, flexible section headings and responsive page-heading layout |
| Navigation could retain the previous route's scroll position | Reset scroll on pathname changes; retained heading focus for keyboard navigation only |
| Chart used only native hover titles and image semantics around focus targets | Added visible legend/scale, period descriptions and keyboard-focusable groups; visible values remain available without tooltips |
| Tooltip hover and focus could compete | Prefer the focused period; Escape dismisses all tooltips, including mouse-hover details |
| Table filtering replaced the whole table with a large spinner | Keep current rows during requests, expose aria-busy and a short updating/count status |
| Offline state could show duplicate failure panels | One workspace fetch error/retry region; creation stays disabled; shorter actionable connection copy |
| Native Escape could close a dialog even while its callback refused closing during a save | Prevent native cancel; disable the close control while busy, retain Escape when idle |
| Repeated View timeline/Case history buttons had indistinguishable names | Added reference-specific accessible labels |
| Form error location and financial alignment were inconsistent | Focus calculator/escalation error summaries, right-align table amount columns, apply tabular numerals globally and preserve en-IN formatter |
| New long forms risked intrinsic-width overflow | Use minmax grid tracks, wrapping references/citations, readable mobile controls and native form elements |

Existing colour tokens, fonts, icons, routes, health checks, React deduplication, API source of truth, integer-paise calculations and synthetic-only behaviour remain. Regulatory results still distinguish principal, estimates, unsupported cases and simulator dates. No financial logic moved into React.

## Actual browser checks

- Navigated all seven pages and reviewed screenshots at desktop, tablet and mobile widths. Route entry returned to the top after refinement.
- Searched for `NO-MATCH-AUDIT` on mobile: 0 matching transactions and useful empty guidance. Clear restored 12 matching transactions. Table width stayed within its own scroll region with readable columns and a visible scrolling hint.
- Expanded mobile navigation and used real navigation links. Keyboard menu Escape/focus and route-heading focus also have automated coverage.
- Opened New Transaction at mobile width. Single-column native controls and dialog scrolling remained contained.
- Opened IRCTC transaction details on desktop, reviewed lifecycle controls, independent states, ineligible regulatory result and no invented compensation. Generated a complaint draft and reviewed the editor and action layout at desktop and mobile; nothing was sent and no lifecycle state was changed in this audit.
- Expanded the calculator on mobile and inspected field stacking. Expanded escalation at mobile and inspected its date/long-label layout; desktop two-column form also reviewed.
- Opened reset confirmation on desktop and dismissed it. No live demo reset was submitted during this audit. Reset execution remains covered by existing interaction tests.
- Focused a chart period with Tab in Chrome: visible focus ring, period amount tooltip and readable legend. Final Chrome recheck showed one focused tooltip even while the pointer remained over another period; Escape removed both hover/focus tooltips while preserving the focus ring. Automated regression also covers dismissal.
- Set Chrome network emulation to Offline, clicked Reconnect backend and observed disabled New Transaction, one error and retry. Restored No throttling, clicked Try again and observed Backend online and the workspace. No server was stopped for this test.
- Reviewed the console. No application runtime exception was observed in the reviewed state. The deliberate offline test produced expected network-disconnected errors; development/extension messages were also present. Aborted requests during React development effect cleanup were followed by successful requests and were not treated as failed application loads.
- Opened an unknown route, reviewed its recovery panel and used Return to Overview successfully.
- Restored normal connectivity and closed DevTools after inspection. Both development servers remain running.

## Accessibility review

Checked semantic headings, labelled controls, status text independent of colour, table header scopes/sort state, scroll-region naming, repeated-control names, native dialogs, keyboard focus and error/retry presentation. CSS uses no global overflow clipping to hide defects. Short background/border transitions respect prefers-reduced-motion; there are no entry/chart/counting animations.

Calculated contrast from the actual token hex values using WCAG sRGB relative luminance:

| Pair | Ratio |
| --- | --- |
| Pine on white | 14.50:1 |
| Jade on white / white on jade | 6.38:1 |
| Muted text on white | 5.48:1 |
| Warning on warning background | 5.75:1 |
| Danger on danger background | 5.88:1 |
| Jade on success background | 5.75:1 |
| Focus blue on white | 4.72:1 |

These are checks of the listed token combinations, not an exhaustive computed-style audit. Native browser controls and operating-system rendering vary. No automated axe scan, screen-reader session or formal WCAG certification was performed.

## Files changed

- `frontend/src/App.tsx`: route entry, concise shell copy and duplicate offline error prevention.
- `frontend/src/index.css`: typography/numerals, compact surfaces, responsive rows/forms, table hints, tooltips, focus and reduced-motion rules.
- `frontend/src/pages/Overview.tsx`: chart semantics, legend, scale, focus/hover details and dismissal.
- `frontend/src/pages/Transactions.tsx`: concise header and stable updating state.
- `frontend/src/pages/Refunds.tsx`, `Disputes.tsx`, `Unavailable.tsx`: list semantics/layout copy, distinct controls and useful unavailable links.
- `frontend/src/pages/Settings.tsx`: busy confirmation protection.
- `frontend/src/components/UI.tsx`: protected native cancel and focusable form error summaries.
- `frontend/src/components/NewTransaction.tsx`, `TransactionDetails.tsx`: busy close state and concise detail copy.
- `frontend/src/components/TransactionTable.tsx`: scoped headers, numeric column alignment and scroll hint.
- `frontend/src/components/RegulatoryCalculator.tsx`, `EscalationAssessment.tsx`: focused form errors.
- `frontend/src/lib/api.ts`: actionable network error copy; contracts unchanged.
- `frontend/src/workspace.test.tsx`: adapted semantic/name assertions without deleting previous coverage; three additional interaction regressions.
- `docs/DESIGN.md`, `README.md`, this report: design rules, coverage and results.

## Executed validation

Commands: backend `.venv/Scripts/python.exe -m pytest -q`; frontend `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run build`.

- Backend: **164 passed in 10.80 seconds**. No backend source changes were needed.
- Frontend: **34 passed**, including all prior 31 tests and three new regressions. Final rerun: **9.91 seconds**, 2 test files.
- TypeScript, lint and production build: passed. Final Vite build completed in 548ms; JavaScript 322.66 kB (100.46 kB gzip), CSS 31.49 kB (7.57 kB gzip). No dependencies added; existing lockfiles remain unchanged.

## Remaining limitations

This is a scoped engineering/design audit with real Chrome screenshots, not a claim that every control/data combination has passed a manual accessibility certification. Full keyboard-only traversal, screen-reader testing, 200–400% zoom/reflow, forced-colours mode, physical touch devices, other browser engines and a saved visual-regression baseline remain future review work. Native scrolling is intentional inside the wide transaction table and long dialog/editor; observed page layouts did not show unintended document-level horizontal scrolling. Reduced-motion handling was inspected in CSS, not tested by changing the user's OS preference.

Detailed AI/analytics integrations remain unavailable by design. Data remains synthetic in backend memory. Phase 5 has not begun; no cloud services, public deployment or Git commit/push.

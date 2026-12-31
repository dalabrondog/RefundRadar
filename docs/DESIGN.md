# RefundRadar visual system

## Authentication and private accounts

Use the existing canvas, pine/jade palette, native labelled inputs and restrained surfaces. The action (Sign in or Create your account) is the page heading; avoid marketing heroes, decorative badges and security promises. Keep fictional-account guidance visible in emulator mode. Show recoverable network and expired-session errors without provider internals. Password recovery is available before sign-in. Account settings share existing spacing and never display tokens. Clear private views when identity changes; loading and sign-out transitions must not flash another account's data. Reset remains visible but disabled without administrator permission. Review account screens at 375/768/1440px with keyboard focus and reduced motion.

## Phase 9 public analytics

Use public-data framing instead of the synthetic demo date/New Transaction action on analytics. Derive all available periods and filters from the local dataset. Keep public platform statistics separate from workspace/provider-test metrics. Reuse the existing palette, flat metric definition lists, native selectors, sortable tables and contained scrolling. Do not use unverified map boundaries.

Charts show one chosen metric with units/common scale, exact-value shared focus/hover tooltips and table alternatives. Only one tooltip is active; Escape dismisses it. Missing data is labelled rather than drawn as zero. Count-only category coverage must stay explicit even when other charts show value. Loading views label previous figures and disable old-data actions; older requests cannot replace newer selections. Show source revision, coverage, license and reconciliation caveats. Review 375/768/1024/1440px widths without hiding document overflow.

## Phase 8 sandbox presentation

Use a flat orders table, existing native dialogs and definition lists. Always show payment source, TEST MODE, synchronization and readable status words. Label mock-provider and local replay evidence explicitly. Distinguish authorized from captured and refunded from reserved balance. Reuse Indian currency/tabular numeral formatting. Preserve errors and recovery actions; never show confirmed success from a browser callback alone. Internal simulator totals exclude provider records. Retain labelled horizontal scrolling inside dense tables and reduced-motion/keyboard behavior.

When opening a third-party hosted modal, suspend the native dialog first: browser top-layer dialogs outrank provider z-index overlays. Restore the details dialog on completion, failure or dismissal. Verify actual pointer/keyboard interaction in a browser; a mocked widget cannot establish that the hosted modal is usable. Show pending refunds as reserved, not processed, even when the provider's aggregate already includes them.

Phase 7 Assistant uses a compact native form beside a flat conversation list, stacking at narrower widths. No bot avatars, chat bubbles, decorative gradients or fake model replies. Label local retrieval separately from Gemini explanations. Expand the first scoped source note, link official documents and show effective/verification dates. Explain the per-request external consent and privacy boundary. Keep deterministic calculations and editable local complaint drafts visibly separate from generated wording. Conversation history is tab-memory only. Rendered local states were reviewed in headless Chrome at 375/768/1024/1440px; genuine Gemini responses, citations, transaction context, complaint assistance and local-rate-limit feedback were subsequently rendered and inspected in headless Chrome.

Phase 6 screenshot review belongs inside New Transaction: native file input plus drag/drop, a bounded preview and flat labelled extraction rows. Show missing/ambiguous/low-confidence readings in words. Never translate recognition confidence into verified payment evidence. Applying fields must clear outcome/debit defaults and require explicit confirmation; any subsequent edit clears confirmation. Keep the manual form usable when local OCR is unavailable. No dashboard redesign or proprietary receipt layouts.

Give horizontal table scroll regions a positioned containing block so absolutely positioned screen-reader text cannot expand the document. Keep review checkboxes aligned with their label text; the entire label is clickable and has at least 44px height. Phase 6 results/confirmation were rendered and reviewed in separate headless Chrome at 375, 768, 1024 and 1440px; this is browser evidence, not complete accessibility certification.

## Product intent

A financial operations workspace for a student portfolio. Prioritize overdue refunds, expected dates and readable references. All data is explicitly synthetic. Do not use marketing heroes, inflated claims or decorative complexity.

## Identity and palette

The wordmark combines restrained RefundRadar lettering with a small radar line symbol and jade terminal dot. Use Lucide icons at 18px with 1.7px strokes; small contextual icons may use 14-16px. Icons supplement visible text. Do not use emoji icons.

Semantic CSS variables are defined centrally in frontend/src/index.css:

| Token | Value | Purpose |
| --- | --- | --- |
| --pine | #142D30 | Primary text and active navigation |
| --jade | #176B5B | Main action, links and recovered status |
| --canvas | #F7F7F2 | Application canvas |
| --surface | #FFFFFF | Work surfaces |
| --line | #DCE2DC | Restrained separators |
| --muted | #5F6C68 | Secondary text |
| --warning | #89550A | Pending and warning text |
| --warning-bg | #FFF5DE | Warning surfaces |
| --danger | #B02A32 | Failed and overdue text |
| --danger-bg | #FFF0EF | Failure surfaces |
| --success-bg | #EDF5F0 | Recovery surfaces |

Status always includes a word; colour is never the sole signal. Maintain WCAG 2.2 AA text contrast when adding combinations. Avoid gradients, glass effects, glows and large decorative shadows. The modal is the only elevated surface requiring a substantial shadow.

## Type and spacing

Use locally available Aptos, Segoe UI Variable, Segoe UI, then sans-serif. This gives a contemporary Windows-friendly face without a remote font request. Page titles are 27-30px, section titles 15-16px, body text 12-14px and metadata 10-12px. Dense metadata must remain zoomable. Financial values use tabular numerals and Intl.NumberFormat en-IN with INR. References use Consolas or monospace and remain selectable.

Base spacing scale: 4, 8, 12, 16, 20, 24, 32, 40, 48px. Prefer aligned rows, separators and whitespace over nested cards. Section surfaces have an 8px radius; inputs/buttons use 4-5px. Main actions use solid jade with white text. Secondary actions use white with a restrained border. Do not add pill-shaped filler badges.

## Layout and breakpoints

Desktop uses a fixed 226px sidebar and a flexible content area. At 1190px the sidebar narrows; at 1000px dashboard sections stack and summary metrics form two columns. Below 768px the sidebar becomes a compact sticky wordmark with an expandable navigation list. At 1440px content margins expand. Main content has a maximum width. Dense tables scroll inside a labelled, keyboard-focusable region rather than widening the page. Forms and detail fields stack on phones.

Review at 375, 768, 1024 and 1440px. Verify no document-level overflow, clipped controls or intersecting labels. These target widths are a review requirement, not a claim that automated visual review has occurred.

## Components and behavior

- Shared summary metrics come from the backend dashboard response. UI components must not recalculate financial totals.
- Overdue alert precedes metrics; deadline list is ordered earliest first.
- Tables expose sort state through aria-sort and paginate at eight rows.
- Native dialog elements provide modal semantics, Escape handling and browser focus containment. Restore focus to the trigger on close; focus the first invalid field after submission.
- Keep form labels, inline errors, disabled submit states, success notices and retryable errors visible.
- Use a skip link, visible focus outline and semantic landmarks. Navigation uses aria-current; mobile toggle uses aria-expanded. Respect prefers-reduced-motion.
- Do not invent AI responses, regulatory dates, certifications or bank confirmations. Unavailable pages explain their current status without fake controls.

## Demo contract

The demo clock is fixed at 20 December 2026, and all expected dates are sample estimates. Phase 3 payments select an explicit scenario, and refund/dispute controls affect only synthetic FastAPI records. Backend memory is authoritative: browser reload preserves records; backend restart/reset restores samples. Never add a fake-success fallback. Payment, refund and dispute states remain separate. Initial route headings do not receive automatic focus; keyboard navigation retains visible focus.

Automated tests check interactions in jsdom. They do not establish visual conformance, screen-reader behavior or browser layout correctness. Use the manual checklist in PHASE2.md for those checks.

## Phase 4 regulatory presentation

Phase 5 storage diagnostics belong in the existing Settings definition list. Distinguish process liveness from database availability. Keep Settings reachable during workspace failure. Explain that backend restart preserves Firestore records but emulator restart requires export/import. CSV is not a full database backup. Preserve the confirmed reset flow, native controls and existing responsive grids.

Preserve the palette, spacing and existing page structure. Use restrained expandable calculator/source and escalation sections. Display eligibility as text, null compensation as Not estimated, and estimates as educational rather than guaranteed. Keep simulator refund estimates visibly separate from sourced RBI reversal dates. Show principal separately, source links, calculation explanation and stopped-accrual date. Draft editing/copy/download is local; never add automatic send controls or bank-confirmation claims. Unknown failure facts default to unconfirmed. Phase 4 desktop Chrome workflow was observed. The subsequent responsive audit is recorded in FRONTEND-AUDIT.md; screen-reader and physical-device review remain outstanding.

## Refinement rules from the December 2026 audit

- Use sentence case and meaningful section titles. Do not add uppercase eyebrow labels, roadmap badges or repeated implementation explanations. Keep the synthetic-data notice and material regulatory limitations visible.
- Put repeated refunds in one list surface with separators, not individually elevated cards. Keep merchant, reference, amount, state and timeline action in predictable positions. Use a two-column mobile dispute grid so dates never collapse into narrow word columns.
- Right-align amount columns in tables. Use tabular numerals throughout and the shared en-IN currency formatter. Never derive backend financial totals in the UI. Null estimates remain Not estimated, distinct from a supported zero estimate.
- Keep tables at a readable minimum width inside their labelled, keyboard-focusable scroll region. Give a visible sideways-scroll hint at compact widths. Never hide overflow on the entire document to disguise a broken layout.
- Use minmax(0, 1fr) for form/detail grids; stack them on phones. Allow long references and source citations to wrap. Keep native select/date/textarea controls. Mobile controls should have at least 44px height; no clipped focus rings or tiny icon hit areas.
- Reset window scroll on route changes. Focus the page heading after keyboard navigation, and preserve normal pointer entry without a forced focus outline. Keep a working skip link, visible focus, menu Escape handling, native modal containment and trigger-focus restoration.
- Keep dialog cancel/close visibly disabled while an operation is busy. Prevent the native cancel event from dismissing a busy form. Explain reset consequences and offer a safe Keep workspace action.
- Chart values and period labels must be visible without hover. Include a text legend, currency scale and accessible period descriptions. Tooltips must work on focus, remain hoverable, dismiss with Escape, and avoid competing hover/focus tooltips. Do not put interactive focus targets under an image role that hides their semantics.
- Preserve existing table rows during background filtering; announce Updating transactions instead of swapping the entire table for a tall loader. Use one workspace error/retry region rather than duplicate offline and fetch-error panels. Never show a fake-success dataset.
- Form errors should be announced and reachable; calculator/escalation errors receive focus. Repeated timeline and case-history controls need distinct accessible names containing the relevant reference.
- Only short background/border transitions are used, and all are disabled under prefers-reduced-motion. No layout, number-counting, entry or chart animations are needed.
- Unavailable features should have a compact, left-aligned explanation and a useful link to a working workflow. Do not present fake chat inputs, empty dashboards or oversized coming-soon canvases.

Reviewed screenshots of all seven navigation pages at 375px, 768px and desktop 1536px; supplementary Overview checks at 1024px and 1440px. Inspect long forms/dialogs and scrolled content as well as initial viewports. These observations are not a claim of complete WCAG conformance. See FRONTEND-AUDIT.md for actual checks, results and limitations.

## Final verification rules

Phase 10 extends the loaded-screen review to all eight routes, including Payment Sandbox and Payment Analytics, at 375/768/1440px. Wait for actual page data, workspace readiness and page-specific controls before taking review screenshots; the heading alone or absence of aria-busy does not prove content has loaded. Record loading/error screens separately. Keep snapshots synthetic and label mocked payment evidence. Do not use a successful build, jsdom test or loader screenshot as visual proof. Preserve contained table/chart scrolling, visible keyboard focus and reduced-motion behavior when adding verification hooks; prefer semantic controls over implementation-specific selectors.

# Five-minute demonstration

Start the native emulator, backend and frontend using the README. Use the normal synthetic workspace; take a verified emulator backup first if you plan to modify it. Automated demonstrations use `node scripts/verify-phase10.mjs`, which creates an isolated test workspace instead. Never show `.env`, browser network Authorization headers, private provider dashboards or credentials during recording.

| Time | Action | Point to explain |
| --- | --- | --- |
| 0:00–0:35 | Open Overview, then Settings | React receives authoritative balances from FastAPI; health and database connectivity are distinct. No real account is connected. |
| 0:35–1:20 | Transactions → New Transaction; use a fictional reference, merchant and ₹1,000.25 failed-with-debit UPI P2P payment dated 18 Dec 2026. Explicitly select beneficiary not credited, domestic yes, customer fault no. | Money is integer paise; debit facts are human input. The demo clock is 20 Dec 2026. |
| 1:20–2:00 | Open its timeline/regulatory assessment and editable complaint draft | The sourced historical rule selects a reversal date; principal and educational compensation are separate. Nothing is automatically sent. |
| 2:00–2:35 | Initiate ₹250.25 simulated refund, Start processing, Complete refund | Partial recovery and the remaining refundable balance are independent of payment/dispute status. This does not call Razorpay. |
| 2:35–3:10 | New Transaction → upload `data/samples/ocr/failed-upi.png`, Extract details, review fields, then close without saving | Real local OCR is fallible. Extraction does not persist data; review and explicit debit facts are required. |
| 3:10–3:45 | AI Assistant → suggested UPI question → Search local guidance; expand a source | Actual CPU embeddings/FAISS retrieve dated reviewed passages. Generation is optional and needs separate per-request consent. Avoid consuming Gemini quota during the demo. |
| 3:45–4:25 | Payment Analytics → Karnataka → district table, keyboard chart tooltip, CSV and license | These are real published PhonePe aggregates from one pinned release, completely separate from synthetic refund totals. Do not infer failure rates. |
| 4:25–5:00 | Payment Sandbox and final architecture/test evidence | Test Mode only. Explain durable intents, signature verification and uncertain-outcome reconciliation. Use the recorded mocked E2E evidence unless intentionally running an approved genuine Test checkout. |

Do not enter personal payment information. The automated checkout is explicitly mocked, while Phase 8 genuine Test API verification is documented separately in RAZORPAY-SANDBOX.md. A mocked browser result must never be presented as a genuine Razorpay or Gemini response. Portfolio screenshots in `docs/screenshots` contain synthetic workspace records or public aggregate statistics, not secrets.

For interviews, spend extra time on one tradeoff: reading one small transactional workspace makes atomicity easy to explain, but it is not a scalable financial ledger design. Explain the limitations instead of calling it production ready.

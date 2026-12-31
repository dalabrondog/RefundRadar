# Local PhonePe Pulse analytics snapshot

This directory contains a processed public aggregate dataset, not RefundRadar's synthetic transaction ledger. See [the analytics report](../../docs/PAYMENT-ANALYTICS.md).

- `pulse.json`: typed normalized national/state/district metrics, categories and provenance with per-source-file SHA-256 hashes.
- `manifest.json`: processed checksum, schema version and pinned official revision.
- `LICENSE`: original CDLA-Permissive-2.0 agreement, retained with the data.

The backend reads this snapshot without network calls. Regenerate with `backend/.venv/Scripts/python.exe backend/scripts/ingest_pulse.py --fetch`; subsequent offline builds omit `--fetch`. The ignored `.tools/phonepe-source` cache contains only transaction subtrees plus root documentation/license. Restart the backend after replacing the dataset. Failed ingestion leaves the last validated snapshot in place; the runtime rejects checksum or license mismatches.

Do not add screenshots, keys, real payment details or individual bank/customer records here. Do not mix historical releases or derive refund/failure rates from these totals.

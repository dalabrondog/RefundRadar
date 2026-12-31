"""Verify existing genuine test records and labelled local replay; never create payments.

Uses private settings internally. Outputs counts/booleans only, never keys/signatures.
Run after genuine browser verification. No public webhook delivery is claimed.
"""
import hashlib
import hmac
import json
from pathlib import Path
import sys
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from app.core.config import Settings
from app.db.firestore import FirestoreLedgerRepository

settings = Settings()
assert settings.razorpay_enabled and settings.razorpay_test_key_id.startswith("rzp_test_")
base = "http://127.0.0.1:8000/api/v1"
def request(method, path, **kwargs):
    response = requests.request(method, base + path, timeout=45, **kwargs)
    assert response.ok, f"Local verification failed, HTTP {response.status_code}"
    return response.json()

before = request("GET", "/workspace")
orders = request("GET", "/sandbox/orders")
for order in orders:
    if order["evidence"] == "razorpay_test_api":
        request("POST", f"/sandbox/orders/{order['id']}/sync", json={})
orders = request("GET", "/sandbox/orders")
captured = next(o for o in orders if o["evidence"] == "razorpay_test_api" and any(p["status"] == "captured" for p in o["payments"].values()) and o["refunds"])
order_id = captured["id"]
payment_id = next(p["id"] for p in captured["payments"].values() if p["status"] == "captured")
duplicate = request("POST", "/sandbox/orders", json={"operation_id": order_id, "amount_paise": captured["amount_paise"], "label": captured["label"]})
assert duplicate["provider_order_id"] == captured["provider_order_id"]
refund = next(r for r in captured["refunds"].values() if r["provider_id"] and r["status"] != "failed")
again = request("POST", f"/sandbox/orders/{order_id}/refunds", json={"operation_id": refund["id"], "payment_id": refund["payment_id"], "amount_paise": refund["amount_paise"]})
assert again["refunds"] == captured["refunds"]
bad = requests.post(base + f"/sandbox/orders/{order_id}/verify", json={"razorpay_order_id": captured["provider_order_id"], "razorpay_payment_id": payment_id, "razorpay_signature": "0" * 64}, timeout=5)
assert bad.status_code == 400

raw = json.dumps({"event": "payment.authorized", "payload": {"payment": {"entity": {"id": payment_id, "order_id": captured["provider_order_id"]}}}}, separators=(",", ":")).encode()
signature = hmac.new(settings.razorpay_webhook_secret.get_secret_value().encode(), raw, hashlib.sha256).hexdigest()
headers = {"Content-Type": "application/json", "x-razorpay-signature": signature, "x-razorpay-event-id": "local-live-record-" + uuid4().hex}
invalid = requests.post(base + "/sandbox/webhooks/replay", data=raw + b" ", headers=headers, timeout=5)
assert invalid.status_code == 400
first = request("POST", "/sandbox/webhooks/replay", data=raw, headers=headers)
second = request("POST", "/sandbox/webhooks/replay", data=raw, headers=headers)
assert first == second and first["payments"][payment_id]["status"] == "captured"
assert first["events"][-1]["origin"] == "local_signed_replay"

repository = FirestoreLedgerRepository(settings)
try:
    stored = repository.run(lambda s: s)
    assert stored.sandbox_orders[order_id].provider_order_id == captured["provider_order_id"]
    assert stored.sandbox_orders[order_id].refunds[refund["id"]].provider_id == refund["provider_id"]
    assert refund["id"] in stored.sandbox_operations
    assert any(r.order_id == order_id and r.origin == "local_signed_replay" for r in stored.sandbox_webhooks.values())
finally:
    repository.client.close()
assert request("GET", "/workspace") == before
orders = request("GET", "/sandbox/orders")
known_refunds = [r for o in orders if o["evidence"] == "razorpay_test_api" for r in o["refunds"].values() if r["provider_id"]]
proof = {"genuine_provider_records": True, "all_provider_refunds_processed": bool(known_refunds) and all(r["status"] == "processed" for r in known_refunds), "order_idempotency": True, "refund_idempotency": True, "tampered_checkout_rejected": True, "tampered_raw_webhook_rejected": True, "duplicate_signed_local_replay": True, "older_notification_does_not_regress_capture": True, "genuine_webhook_delivery": False, "firestore_records_receipts_verified": True, "internal_ledger_unchanged": True, "orders": orders, "internal_snapshot": before}
folder = Path(__file__).resolve().parents[2] / ".tools/phase8-live"
folder.mkdir(parents=True, exist_ok=True)
(folder / "records-proof.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in proof.items() if isinstance(v, bool)}))

"""Sign a local replay for an existing server-known test order. No public tunnel.

Run from repository root: backend/.venv/Scripts/python.exe
backend/scripts/replay_sandbox_webhook.py LOCAL_ORDER_ID PAYMENT_ID
"""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import sys
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from app.core.config import Settings

parser = argparse.ArgumentParser(description="Clearly labelled local signed replay, not genuine provider delivery")
parser.add_argument("order_id")
parser.add_argument("payment_id")
parser.add_argument("--event-id", default=None, help="Reuse to test duplicate handling")
args = parser.parse_args()
settings = Settings()
if not settings.razorpay_enabled:
    raise SystemExit("Test Mode is not configured. No request made.")
base = "http://127.0.0.1:8000/api/v1/sandbox"
response = requests.get(base + "/orders/" + args.order_id, timeout=5)
if not response.ok:
    raise SystemExit("Local sandbox order unavailable.")
order = response.json()
if args.payment_id not in order["payments"] or not order["provider_order_id"]:
    raise SystemExit("Payment must already belong to this server-verified local test order.")
raw = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": args.payment_id, "order_id": order["provider_order_id"]}}}}, separators=(",", ":")).encode()
signature = hmac.new(settings.razorpay_webhook_secret.get_secret_value().encode(), raw, hashlib.sha256).hexdigest()
result = requests.post(base + "/webhooks/replay", data=raw, headers={"Content-Type": "application/json", "x-razorpay-signature": signature, "x-razorpay-event-id": args.event_id or "local-" + uuid4().hex}, timeout=45)
print(json.dumps({"evidence": "local_signed_replay", "http_status": result.status_code, "accepted": result.ok, "genuine_provider_delivery": False}))
raise SystemExit(0 if result.ok else 1)

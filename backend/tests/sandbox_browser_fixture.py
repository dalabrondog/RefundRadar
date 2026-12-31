"""Explicit loopback-only browser fixture. Never imported by the production app.

Run from backend with python tests/sandbox_browser_fixture.py. Uses a unique
test workspace, fake provider and synthetic signing secrets. No external API.
"""
import hashlib
import hmac
from uuid import uuid4
from contextlib import asynccontextmanager
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import Body
from app.main import create_app
from app.core.config import Settings
from app.db.firestore import FirestoreLedgerRepository
from fake_razorpay import FakeRazorpay

SECRET = "synthetic-browser-api-secret-only"
settings = Settings(_env_file=None, storage_mode="firestore", firestore_emulator_host="127.0.0.1:8080", firestore_workspace="test-sandbox-browser-" + uuid4().hex, razorpay_enabled=True, razorpay_test_key_id="rzp_test_Dummy00001", razorpay_test_key_secret=SECRET, razorpay_webhook_secret="synthetic-browser-webhook-secret-only")
repository = FirestoreLedgerRepository(settings)
provider = FakeRazorpay()
app = create_app(settings, repository, payment_provider=provider)

@app.post("/api/v1/_test/pay")
def pay(body: dict = Body(...)):
    entity = provider.pay(body["order_id"], body.get("status", "captured"))
    signature = hmac.new(SECRET.encode(), (body["order_id"] + "|" + entity["id"]).encode(), hashlib.sha256).hexdigest()
    return {"razorpay_order_id": body["order_id"], "razorpay_payment_id": entity["id"], "razorpay_signature": signature}

original_lifespan = app.router.lifespan_context
@asynccontextmanager
async def lifespan(application):
    try:
        async with original_lifespan(application):
            yield
    finally:
        assert settings.firestore_workspace.startswith("test-sandbox-browser-")
        repository.client.recursive_delete(repository.root)
        repository.client.close()
app.router.lifespan_context = lifespan

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")

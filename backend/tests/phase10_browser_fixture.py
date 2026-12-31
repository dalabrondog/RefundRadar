"""Isolated Phase 10 fixture. Never imported into production; no external APIs."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hashlib
import hmac
from fastapi import Body
from app.core.config import Settings
from app.db.firestore import FirestoreLedgerRepository
from app.main import create_app
from fake_razorpay import FakeRazorpay

workspace = os.environ["REFUNDRADAR_E2E_WORKSPACE"]
assert workspace.startswith("test-e2e-")
SECRET = "synthetic-browser-api-secret-only"
settings = Settings(_env_file=None, environment="test", storage_mode="firestore",
    firestore_emulator_host=os.environ.get("REFUNDRADAR_TEST_EMULATOR", "127.0.0.1:8180"),
    firestore_workspace=workspace, cors_origins=["http://localhost:5175", "http://127.0.0.1:5175"],
    tesseract_cmd=os.environ.get("REFUNDRADAR_TEST_TESSERACT", "tesseract"),
    razorpay_enabled=True, razorpay_test_key_id="rzp_test_Dummy00001", razorpay_test_key_secret=SECRET,
    razorpay_webhook_secret="synthetic-browser-webhook-secret-only")
repository = FirestoreLedgerRepository(settings)
provider = FakeRazorpay()
app = create_app(settings, repository, payment_provider=provider)

@app.post("/api/v1/_test/pay")
def pay(body: dict = Body(...)):
    entity = provider.pay(body["order_id"], body.get("status", "captured"))
    signature = hmac.new(SECRET.encode(), (body["order_id"] + "|" + entity["id"]).encode(), hashlib.sha256).hexdigest()
    return {"razorpay_order_id": body["order_id"], "razorpay_payment_id": entity["id"], "razorpay_signature": signature}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002, log_level="warning")

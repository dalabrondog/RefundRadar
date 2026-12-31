"""Owned CI Auth/Firestore emulators only; no test-control HTTP routes."""
from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.main import create_app
import uvicorn

if __name__ == "__main__":
    # Required explicit endpoints prevent connecting to the normal demo by mistake.
    settings = Settings(
        _env_file=None, environment="test", auth_mode="emulator",
        storage_mode="firestore",
        firestore_emulator_host=os.environ["REFUNDRADAR_TEST_EMULATOR"],
        auth_emulator_host=os.environ["REFUNDRADAR_TEST_AUTH_EMULATOR"],
        cors_origins=["http://127.0.0.1:5176", "http://localhost:5176"],
        tesseract_cmd=os.environ["REFUNDRADAR_TEST_TESSERACT"],
        gemini_enabled=False, razorpay_enabled=False,
    )
    uvicorn.run(create_app(settings), host="127.0.0.1", port=8013, workers=1)

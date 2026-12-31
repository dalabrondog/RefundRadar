"""Separate local authenticated test workspace; never reads backend/.env secrets."""
from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.main import create_app
import uvicorn

if __name__ == "__main__":
    settings = Settings(
        _env_file=None, environment="test", auth_mode="emulator",
        storage_mode="firestore", firestore_emulator_host="127.0.0.1:8080",
        auth_emulator_host="127.0.0.1:9099",
        cors_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
        tesseract_cmd=os.getenv("REFUNDRADAR_TESSERACT_CMD", "C:/Program Files/Tesseract-OCR/tesseract.exe" if os.name == "nt" else "tesseract"),
        gemini_enabled=False, gemini_api_key="", razorpay_enabled=False,
        razorpay_test_key_id="", razorpay_test_key_secret="", razorpay_webhook_secret="",
    )
    uvicorn.run(create_app(settings), host="127.0.0.1", port=8012, workers=1)

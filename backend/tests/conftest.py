"""Unit-test imports must not require a local .env, credentials or emulator."""

import os

os.environ["REFUNDRADAR_STORAGE_MODE"] = "memory"
os.environ["REFUNDRADAR_ENVIRONMENT"] = "test"

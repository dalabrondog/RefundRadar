"""Read-only proof after a real CLI export/stop/import cycle; never normal demo data."""

import json
import os
from pathlib import Path
import pytest
from app.core.config import Settings
from app.db.firestore import FirestoreLedgerRepository
from app.services.ledger import LedgerService
from app.models.ledger import WorkspaceSnapshot


def test_exported_workspace_survives_real_emulator_import():
    proof_path = os.environ.get("REFUNDRADAR_RESTORED_PROOF")
    if not proof_path:
        pytest.skip(
            "Supply the isolated proof file after an actual export/restart/import cycle."
        )
    proof = json.loads(Path(proof_path).read_text())
    assert proof["workspace"].startswith("test-export-")
    repository = FirestoreLedgerRepository(
        Settings(
            _env_file=None,
            storage_mode="firestore",
            firestore_emulator_host=os.environ["REFUNDRADAR_TEST_EMULATOR"],
            firestore_workspace=proof["workspace"],
        )
    )
    try:
        assert (
            LedgerService(repository).snapshot().model_dump(mode="json")
            == WorkspaceSnapshot.model_validate(proof["snapshot"]).model_dump(mode="json")
        )
    finally:
        repository.client.close()

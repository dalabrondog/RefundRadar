"""One genuine public-topic call only after all private backend gates are enabled."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.models.assistant import AskRequest
from app.db.repository import InMemoryLedgerRepository
from app.services.seed import seed_state
from app.services.ledger import LedgerService
from app.services.regulatory import RegulatoryService
from app.services.rag.assistant import AssistantService

settings = Settings(storage_mode="memory")
service = AssistantService(settings, RegulatoryService(LedgerService(InMemoryLedgerRepository(seed_state()))))
if not service.provider.enabled:
    print("Not executed: configure the private backend key, enable flag and confirmed unbilled Free tier flag first.")
    raise SystemExit(2)
result = service.ask(AskRequest(question="Explain conditions for a UPI beneficiary not credited after a failed payment.", external_consent=True))
proof = {"genuine_api_success": result.mode == "gemini", "model": result.model, "external_used": result.external_used, "answer": result.answer if result.mode == "gemini" else None, "validated_paragraphs": [p.model_dump() for p in result.generated], "retrieved_passages": [p.model_dump(mode="json") for p in result.passages], "generation_error": result.generation_error}
folder = Path(__file__).resolve().parents[2] / ".tools"
folder.mkdir(exist_ok=True)
(folder / "phase7-live-gemini.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
print(json.dumps({"genuine_api_success": proof["genuine_api_success"], "model": result.model, "validated_citations": len(result.generated), "generation_error": result.generation_error}, indent=2))
raise SystemExit(0 if proof["genuine_api_success"] else 1)

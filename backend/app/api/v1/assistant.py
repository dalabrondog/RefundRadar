from fastapi import APIRouter
from app.models.assistant import AskRequest, AssistantAnswer, AssistantStatus


def create_assistant_router(service):
    router = APIRouter(prefix="/assistant", tags=["educational assistant"])

    @router.get("/status", response_model=AssistantStatus)
    def status():
        return service.status()

    @router.post("/ask", response_model=AssistantAnswer)
    def ask(request: AskRequest):
        repository = service.regulatory.ledger.repository
        if request.external_consent and hasattr(repository, "quota"):
            from app.services.errors import DomainError
            try:
                repository.quota("gemini-day-global", 20, 86400)
                repository.quota("gemini-minute-global", 3)
            except DomainError:
                answer = service.ask(request.model_copy(update={"external_consent": False}))
                answer.generation_error = "Generation quota is unavailable or exhausted. Local evidence is shown."
                return answer
        return service.ask(request)

    return router

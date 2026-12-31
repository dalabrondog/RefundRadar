from fastapi import APIRouter
from app.core.config import Settings
from app.models.system import HealthResponse, InfoResponse, StorageResponse
from app.services.errors import DomainError


def create_system_router(settings: Settings, repository) -> APIRouter:
    router = APIRouter(tags=["system"])

    @router.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(service=settings.app_name)

    @router.get("/info", response_model=InfoResponse)
    def info() -> InfoResponse:
        return InfoResponse(
            name=settings.app_name, version="1.0.0", environment=settings.environment
        )

    @router.get("/storage", response_model=StorageResponse)
    def storage():
        """Database status; health remains a process liveness check. No cloud calls."""
        from app.db.firestore import FirestoreLedgerRepository
        from app.db.scoped import UserRepository

        local = isinstance(repository, FirestoreLedgerRepository)
        scoped = isinstance(repository, UserRepository)
        if scoped:
            repository.check()
            return StorageResponse(mode=settings.storage_mode, available=True, project=settings.firestore_project, endpoint=settings.firestore_emulator_host if settings.storage_mode == "firestore" else None, workspace="Your private workspace", persistence="cloud" if settings.storage_mode == "cloud" else "emulator_export", message="Private authenticated workspace connected. Records remain separate from the native demo.")
        available = True
        message = (
            "Temporary in-memory test storage. Restarting the backend clears changes."
        )
        if local:
            try:
                repository.check()
                message = (
                    "Local Firestore connected. Export before stopping the emulator."
                )
            except DomainError as error:
                available = False
                message = error.message
        return StorageResponse(
            mode="firestore" if local else "memory",
            available=available,
            project=settings.firestore_project if local else None,
            endpoint=settings.firestore_emulator_host if local else None,
            workspace=settings.firestore_workspace if local else None,
            persistence="emulator_export" if local else "process_memory",
            message=message,
        )

    return router

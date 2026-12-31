import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from app.api.v1.system import create_system_router
from app.api.v1.ledger import create_ledger_router
from app.core.config import Settings
from app.db.repository import LedgerRepository, InMemoryLedgerRepository
from app.services.seed import seed_state
from app.services.ledger import LedgerService
from app.services.errors import DomainError
from app.api.v1.regulatory import create_regulatory_router
from app.services.regulatory import RegulatoryService
from app.services.ocr import OCRService
from app.api.v1.ocr import create_ocr_router
from app.core.upload_limit import UploadLimit
from app.core.local_security import LocalRequestGuard, SanitizedErrorBoundary
from app.api.v1.assistant import create_assistant_router
from app.services.rag.assistant import AssistantService
from app.services.payments.sandbox import SandboxService
from app.api.v1.sandbox import create_sandbox_router
from app.services.analytics import AnalyticsService
from app.api.v1.analytics import create_analytics_router
from app.core.auth import AuthBoundary, FirebaseVerifier
from app.db.scoped import UserRepository


def create_app(
    settings: Settings | None = None, repository: LedgerRepository | None = None, ocr_service=None, payment_provider=None, analytics_service=None, token_verifier=None
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Local synthetic payment simulation with sourced educational RBI estimates. Simulator refund estimates are separate from regulatory deadlines; no real payments or guaranteed awards.",
    )
    # One repository per app instance; no shared global test state.
    if settings.auth_mode != "local":
        if repository is not None:
            raise ValueError("Authenticated apps must use the UID-scoped repository.")
        repository = UserRepository(settings)
    elif repository is None and settings.storage_mode == "firestore":
        from app.db.firestore import FirestoreLedgerRepository

        repository = FirestoreLedgerRepository(settings)
    service = LedgerService(
        repository if repository is not None else InMemoryLedgerRepository(seed_state())
    )
    application.state.ledger = service
    application.state.analytics = analytics_service if analytics_service is not None else AnalyticsService()
    application.include_router(create_analytics_router(application.state.analytics), prefix="/api/v1")
    application.state.sandbox = SandboxService(settings, service.repository, payment_provider)
    application.include_router(create_sandbox_router(application.state.sandbox), prefix="/api/v1")
    application.add_middleware(SanitizedErrorBoundary)
    application.add_middleware(UploadLimit)
    if settings.auth_mode != "local":
        application.add_middleware(AuthBoundary, settings=settings, verifier=token_verifier or FirebaseVerifier(settings), repository=repository)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type", "Authorization"],
    )
    application.add_middleware(LocalRequestGuard, origins=settings.cors_origins)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts + (["testserver"] if settings.environment == "test" else []))

    @application.get("/api/v1/account", tags=["account"])
    def account(request: Request):
        user = getattr(request.state, "principal", None)
        return {"mode": settings.auth_mode, "uid": user.uid if user else None, "admin": user.admin if user else True}

    @application.exception_handler(DomainError)
    async def domain_error(_request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {"code": exc.code, "message": exc.message, "details": []}
            },
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        details = [
            {"loc": list(error["loc"]), "message": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed.",
                    "details": details,
                }
            },
        )

    @application.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "http_error",
                    "message": str(exc.detail),
                    "details": [],
                }
            },
        )

    @application.exception_handler(Exception)
    async def unexpected_error(_request: Request, exc: Exception):
        # Exception messages/locals can contain OCR or provider request contents.
        logging.getLogger(__name__).error("Unexpected application failure (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Unexpected server error.",
                    "details": [],
                }
            },
        )

    application.include_router(
        create_system_router(settings, service.repository), prefix="/api/v1"
    )
    application.include_router(create_ledger_router(service), prefix="/api/v1")
    application.state.ocr = ocr_service or OCRService(settings)
    application.include_router(create_ocr_router(application.state.ocr), prefix="/api/v1")
    application.state.regulatory = RegulatoryService(service)
    application.include_router(
        create_regulatory_router(application.state.regulatory), prefix="/api/v1"
    )
    application.state.assistant = AssistantService(settings, application.state.regulatory)
    application.include_router(create_assistant_router(application.state.assistant), prefix="/api/v1")
    return application


app = create_app()

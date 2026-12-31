from typing import Annotated
from fastapi import APIRouter, File, Form, UploadFile
from starlette.concurrency import run_in_threadpool
from app.models.ocr import OCRResult, OCRStatus, Strategy
from app.services.errors import DomainError
from app.services.ocr_pipeline import MAX_BYTES


def create_ocr_router(service):
    router = APIRouter(prefix="/ocr", tags=["local OCR"])

    @router.get("/status", response_model=OCRStatus)
    def status():
        return service.status()

    @router.post("/extract", response_model=OCRResult)
    async def extract(file: Annotated[UploadFile, File()], strategy: Annotated[Strategy, Form()] = "auto"):
        try:
            data = await file.read(MAX_BYTES + 1)
        finally:
            await file.close()
        if len(data) > MAX_BYTES:
            raise DomainError("image_size", "Choose an image up to 4 MiB.", 413)
        return await run_in_threadpool(service.extract, data, strategy)

    return router

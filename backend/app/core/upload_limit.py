from starlette.responses import JSONResponse
from threading import BoundedSemaphore


class UploadLimit:
    """Bound mutating request bodies before JSON/multipart parsing or spooling."""
    def __init__(self, app):
        self.app = app
        self.ocr_upload = BoundedSemaphore(1)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await self.app(scope, receive, send)
        is_ocr = scope["path"].rstrip("/") == "/api/v1/ocr/extract"
        limit = 4 * 1024 * 1024 + 65536 if is_ocr else 262144
        received = 0
        too_large = False
        headers = dict(scope.get("headers", []))
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            declared = 0
        response = JSONResponse({"error": {"code": "image_size" if is_ocr else "request_size", "message": "Upload exceeds the 4 MiB image limit." if is_ocr else "Request body exceeds the 256 KiB local API limit.", "details": []}}, status_code=413)
        if declared > limit:
            return await response(scope, receive, send)
        admitted = False
        if is_ocr:
            admitted = self.ocr_upload.acquire(blocking=False)
            if not admitted:
                return await JSONResponse({"error": {"code": "ocr_busy", "message": "OCR is busy. Wait for the current image to finish and retry.", "details": []}}, status_code=429)(scope, receive, send)

        async def bounded_receive():
            nonlocal received, too_large
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                too_large = True
                return {"type": "http.disconnect"}
            return message

        async def bounded_send(message):
            if not too_large:
                await send(message)

        try:
            try:
                await self.app(scope, bounded_receive, bounded_send)
            except Exception:
                if not too_large:
                    raise
            if too_large:
                await response(scope, receive, send)
        finally:
            if admitted:
                self.ocr_upload.release()

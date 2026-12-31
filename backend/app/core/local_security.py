"""Local prototype boundaries; not a replacement for production authentication."""
from starlette.responses import JSONResponse
import logging


class SanitizedErrorBoundary:
    """Consume unexpected failures before Uvicorn can log their private messages."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = False

        async def tracked_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception as error:
            logging.getLogger(__name__).error("Unexpected application failure (%s)", type(error).__name__)
            if started:
                # A status cannot change after headers; suppress original context.
                raise RuntimeError("Local response interrupted") from None
            response = JSONResponse({"error": {"code": "internal_error", "message": "Unexpected server error.", "details": []}}, status_code=500)
            await response(scope, receive, send)


class LocalRequestGuard:
    def __init__(self, app, origins):
        self.app = app
        self.origins = frozenset(origins)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            origin = headers.get(b"origin")
            if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"} and origin is not None:
                if origin.decode("latin-1") not in self.origins:
                    response = JSONResponse({"error": {"code": "untrusted_origin", "message": "This local API accepts browser changes only from the configured local frontend.", "details": []}}, status_code=403)
                    return await response(scope, receive, send)

            async def safe_send(message):
                if message["type"] == "http.response.start":
                    message = {**message, "headers": [*message.get("headers", []), (b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"), (b"x-frame-options", b"DENY")]}
                await send(message)

            return await self.app(scope, receive, safe_send)
        return await self.app(scope, receive, send)

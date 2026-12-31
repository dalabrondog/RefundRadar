from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool
from app.models.sandbox import CreateSandboxOrder, CreateSandboxRefund, CheckoutVerification, SandboxOrderView, SandboxStatus, CheckoutConfig
from app.services.errors import DomainError


def create_sandbox_router(service):
    router = APIRouter(prefix="/sandbox", tags=["Razorpay TEST MODE"])

    @router.get("/status", response_model=SandboxStatus)
    def status():
        return service.status()

    @router.get("/orders", response_model=list[SandboxOrderView])
    def orders():
        return [service.present(order) for order in service.list()]

    @router.post("/orders", response_model=SandboxOrderView)
    def create(request: CreateSandboxOrder):
        return service.present(service.create(request))

    @router.get("/orders/{identity}", response_model=SandboxOrderView)
    def get(identity: str):
        return service.present(service.get(identity))

    @router.get("/orders/{identity}/checkout", response_model=CheckoutConfig)
    def checkout(identity: str):
        return service.checkout(identity)

    @router.post("/orders/{identity}/verify", response_model=SandboxOrderView)
    def verify(identity: str, request: CheckoutVerification):
        return service.present(service.verify(identity, request))

    @router.post("/orders/{identity}/sync", response_model=SandboxOrderView)
    def sync(identity: str):
        return service.present(service.reconcile(identity))

    @router.post("/orders/{identity}/refunds", response_model=SandboxOrderView)
    def refund(identity: str, request: CreateSandboxRefund):
        return service.present(service.refund(identity, request))

    async def webhook(request, replay):
        data = bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data) > 262144:
                raise DomainError("webhook_size", "Webhook body exceeds 256 KiB.", 413)
        def apply():
            args = (bytes(data), request.headers.get("x-razorpay-signature"), request.headers.get("x-razorpay-event-id"), replay)
            if not replay and hasattr(service.repository, "webhook_context"):
                with service.repository.webhook_context(args[0], args[1], service.provider):
                    return service.webhook(*args)
            return service.webhook(*args)
        order = await run_in_threadpool(apply)
        return service.present(order)

    @router.post("/webhooks/razorpay", response_model=SandboxOrderView)
    async def provider_event(request: Request):
        return await webhook(request, False)

    @router.post("/webhooks/replay", response_model=SandboxOrderView)
    async def local_replay(request: Request):
        return await webhook(request, True)

    return router

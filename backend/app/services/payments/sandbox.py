"""Durable intent → external TEST API → atomic reconciliation. Never call APIs in run()."""
from copy import deepcopy
import hashlib
import hmac
import json
import re
from uuid import uuid4
from app.models.sandbox import SandboxOrder, SandboxPayment, SandboxRefund, SandboxEvent, GatewayOperation, WebhookReceipt, SandboxStatus, CheckoutConfig, SandboxOrderView, now
from app.services.errors import DomainError
from app.services.payments.razorpay import RazorpayTestProvider, ProviderFailure


def identity(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"_[A-Za-z0-9]{1,80}", value):
        raise DomainError("provider_entity", "Provider returned an invalid identifier; synchronize before another operation.", 503)
    return value


def money(value):
    if type(value) is not int or not 0 <= value <= 1_000_000:
        raise DomainError("provider_entity", "Provider returned an invalid INR amount; synchronize before another operation.", 503)
    return value


class SandboxService:
    def __init__(self, settings, repository, provider=None):
        self.settings = settings
        self.repository = repository
        self.provider = provider or RazorpayTestProvider(settings)

    def enabled(self):
        if not self.settings.razorpay_enabled or not self.settings.razorpay_test_key_id.startswith("rzp_test_"):
            raise DomainError("sandbox_disabled", "Razorpay Test Mode is disabled. Configure private test credentials; the internal simulator remains available.", 503)

    def status(self):
        return SandboxStatus(enabled=self.settings.razorpay_enabled, credentials_configured=bool(self.settings.razorpay_test_key_id and self.settings.razorpay_test_key_secret.get_secret_value()), message="Razorpay TEST MODE only. No real money. Provider checkout requires official dummy test details." if self.settings.razorpay_enabled else "Not configured. Internal simulation remains available; no provider call will be made.")

    def list(self):
        return self.repository.run(lambda s: list(reversed(list(s.sandbox_orders.values()))))

    def present(self, order):
        balances = {}
        for payment in order.payments.values():
            balances[payment.id] = self.balance(order, payment)
        return SandboxOrderView(**order.model_dump(), balances=balances)

    def balance(self, order, payment):
        refunds = [r for r in order.refunds.values() if r.payment_id == payment.id]
        processed = sum(r.amount_paise for r in refunds if r.status == "processed")
        pending = sum(r.amount_paise for r in refunds if r.status == "pending")
        uncertain = sum(r.amount_paise for r in refunds if r.status in {"reserved", "uncertain"})
        # Razorpay amount_refunded includes initiated/pending refunds. Count these
        # once, and conservatively reserve any aggregate amount not in history yet.
        unknown = max(0, payment.refunded_paise - processed - pending)
        reserved = pending + uncertain + unknown
        return {"refunded_paise": processed, "reserved_paise": reserved, "refundable_paise": max(0, payment.amount_paise - processed - reserved) if payment.status == "captured" else 0}

    def get(self, order_id):
        def read(state):
            if order_id not in state.sandbox_orders:
                raise DomainError("sandbox_not_found", "Sandbox order not found.", 404)
            return deepcopy(state.sandbox_orders[order_id])
        return self.repository.run(read)

    def event(self, order, title, origin):
        if len(order.events) >= 150:
            order.events = order.events[-149:]
        order.events.append(SandboxEvent(id=str(uuid4()), title=title, origin=origin))

    def claim(self, request, kind, order_id=None):
        opid = str(request.operation_id)
        signature = kind + ":" + (order_id or "") + ":" + request.model_dump_json()
        def reserve(state):
            previous = state.sandbox_operations.get(opid)
            if previous:
                if previous.signature != signature:
                    raise DomainError("operation_conflict", "Operation ID is already used for a different sandbox action.", 409)
                return deepcopy(state.sandbox_orders[previous.order_id]), False
            if kind == "order":
                receipt = self.repository.receipt(request.operation_id.hex) if hasattr(self.repository, "receipt") else "rr_" + request.operation_id.hex
                order = SandboxOrder(id=opid, evidence=self.provider.evidence, label=request.label, amount_paise=request.amount_paise, receipt=receipt)
                state.sandbox_orders[order.id] = order
            else:
                order = state.sandbox_orders.get(order_id)
                if not order:
                    raise DomainError("sandbox_not_found", "Sandbox order not found.", 404)
                if order.sync != "synchronized":
                    raise DomainError("reconciliation_required", "Synchronize uncertain operations before another refund.", 409)
                payment = order.payments.get(request.payment_id)
                if not payment or payment.status != "captured":
                    raise DomainError("not_captured", "Only a server-verified captured test payment can be refunded.", 409)
                available = self.balance(order, payment)["refundable_paise"]
                if request.amount_paise > available:
                    raise DomainError("excessive_refund", "Refund exceeds the remaining unreserved test payment amount.", 409)
                receipt = self.repository.receipt(request.operation_id.hex) if hasattr(self.repository, "receipt") else "rr_" + request.operation_id.hex
                order.refunds[opid] = SandboxRefund(id=opid, payment_id=payment.id, amount_paise=request.amount_paise, receipt=receipt)
                order.sync = "dispatching"
            state.sandbox_operations[opid] = GatewayOperation(id=opid, signature=signature, order_id=order.id, kind=kind)
            self.event(order, f"{kind.capitalize()} intent reserved before provider request", "application")
            return deepcopy(order), True
        return self.repository.run(reserve)

    def failure(self, order_id, opid, error, uncertain=True):
        def apply(state):
            order = state.sandbox_orders[order_id]
            op = state.sandbox_operations[opid]
            op.phase = "uncertain" if uncertain else "rejected"
            order.sync = "uncertain" if uncertain else "rejected"
            order.error = error
            if op.kind == "refund":
                order.refunds[opid].status = "uncertain" if uncertain else "failed"
            self.event(order, "Provider outcome uncertain; synchronize before retry" if uncertain else "Provider rejected request", "application")
            return deepcopy(order)
        return self.repository.run(apply)

    def checked_order(self, order, entity):
        provider_id = identity(entity.get("id"), "order")
        if money(entity.get("amount")) != order.amount_paise or entity.get("currency") != "INR" or entity.get("receipt") != order.receipt:
            raise DomainError("provider_mismatch", "Provider order amount, currency or receipt does not match the reserved intent.", 503)
        if order.provider_order_id and order.provider_order_id != provider_id:
            raise DomainError("provider_mismatch", "Provider order identity mismatch.", 503)
        return provider_id

    def create(self, request):
        self.enabled()
        order, dispatch = self.claim(request, "order")
        if not dispatch:
            return order  # Never repeat POST after an uncertain or concurrent call.
        if hasattr(self.repository, "register_order"):
            self.repository.register_order(order.receipt)
        try:
            entity = self.provider.call("POST", "orders", {"amount": order.amount_paise, "currency": "INR", "receipt": order.receipt, "notes": {"refundradar": "synthetic_test_only"}})
            provider_id = self.checked_order(order, entity)
        except ProviderFailure as error:
            return self.failure(order.id, order.id, error.message, error.uncertain)
        except DomainError as error:
            return self.failure(order.id, order.id, error.message)
        def finish(state):
            current = state.sandbox_orders[order.id]
            current.provider_order_id = provider_id
            current.sync, current.error = "synchronized", None
            current.last_synced_at = now()
            state.sandbox_operations[order.id].phase = "settled"
            self.event(current, "Test order confirmed by provider", self.provider.evidence)
            return deepcopy(current)
        return self.repository.run(finish)

    def checkout(self, order_id):
        self.enabled()
        order = self.get(order_id)
        if not order.provider_order_id or order.sync != "synchronized" or order.payments:
            raise DomainError("checkout_unavailable", "Synchronize first. After any payment attempt, create a fresh order instead of repeating checkout.", 409)
        return CheckoutConfig(key_id=self.settings.razorpay_test_key_id, order_id=order.provider_order_id, amount_paise=order.amount_paise, evidence=order.evidence)

    def verify(self, order_id, request):
        self.enabled()
        order = self.get(order_id)
        if request.razorpay_order_id != order.provider_order_id:
            raise DomainError("invalid_signature", "Checkout order does not match the server-stored order.", 400)
        body = f"{order.provider_order_id}|{request.razorpay_payment_id}".encode()
        expected = hmac.new(self.settings.razorpay_test_key_secret.get_secret_value().encode(), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, request.razorpay_signature.lower()):
            raise DomainError("invalid_signature", "Checkout signature is invalid. No success was recorded.", 400)
        return self.reconcile(order_id, request.razorpay_payment_id)

    def collection(self, path, params=None):
        # Bound the local prototype; never silently reconcile an incomplete page.
        result = self.provider.call("GET", path, params={**(params or {}), "count": 100})
        items = result.get("items")
        if not isinstance(items, list) or len(items) >= 100 or result.get("count", len(items)) != len(items):
            raise DomainError("sandbox_capacity", "Provider history exceeds safe prototype reconciliation limits. Manual review is required.", 409)
        return items

    def payment_entity(self, order, entity):
        pid = identity(entity.get("id"), "pay")
        status = entity.get("status")
        if entity.get("order_id") != order.provider_order_id or money(entity.get("amount")) != order.amount_paise or entity.get("currency") != "INR" or status not in {"created", "authorized", "captured", "refunded", "failed"}:
            raise DomainError("provider_mismatch", "Payment does not match the local test order.", 503)
        refunded = money(entity.get("amount_refunded", 0))
        if refunded > order.amount_paise or (status in {"captured", "refunded"} and entity.get("captured") is False):
            raise DomainError("provider_mismatch", "Provider payment capture/refund fields are inconsistent.", 503)
        return SandboxPayment(id=pid, amount_paise=order.amount_paise, status="captured" if status == "refunded" else status, refunded_paise=refunded)

    def refund_entity(self, order, entity):
        rid = identity(entity.get("id"), "rfnd")
        pid = identity(entity.get("payment_id"), "pay")
        amount = money(entity.get("amount"))
        if pid not in order.payments or not amount or entity.get("currency") != "INR" or entity.get("status") not in {"pending", "processed", "failed"}:
            raise DomainError("provider_mismatch", "Refund does not match a known test payment.", 503)
        existing = next((r for r in order.refunds.values() if r.provider_id == rid or (entity.get("receipt") and r.receipt == entity["receipt"])), None)
        if existing and (existing.amount_paise != amount or existing.payment_id != pid):
            raise DomainError("provider_mismatch", "Provider refund conflicts with the reserved amount.", 503)
        return SandboxRefund(id=existing.id if existing else "remote-" + rid, provider_id=rid, payment_id=pid, amount_paise=amount, receipt=entity.get("receipt") or "provider-history", status=entity["status"])

    def reconcile(self, order_id, expected_payment_id=None, webhook=None):
        self.enabled()
        order = self.get(order_id)
        try:
            if not order.provider_order_id:
                matches = self.collection("orders", {"receipt": order.receipt})
                matches = [e for e in matches if e.get("receipt") == order.receipt]
                if len(matches) != 1:
                    raise DomainError("unconfirmed_order", "No unique provider order confirms this intent. No POST will be repeated automatically.", 409)
                remote_order = matches[0]
            else:
                remote_order = self.provider.call("GET", "orders/" + order.provider_order_id)
            order.provider_order_id = self.checked_order(order, remote_order)
            payments = self.collection(f"orders/{order.provider_order_id}/payments")
            if expected_payment_id:
                # Fetch the callback payment explicitly, then validate binding/amount.
                entity = self.provider.call("GET", "payments/" + identity(expected_payment_id, "pay"))
                self.payment_entity(order, entity)
                payments = [p for p in payments if p.get("id") != expected_payment_id] + [entity]
            checked = [self.payment_entity(order, entity) for entity in payments]
            for payment in checked:
                order.payments[payment.id] = payment
            refunds = []
            for payment in checked:
                refunds.extend(self.collection(f"payments/{payment.id}/refunds"))
            checked_refunds = [self.refund_entity(order, entity) for entity in refunds]
        except (DomainError, ProviderFailure) as error:
            def fail(state):
                current = state.sandbox_orders[order_id]
                current.sync, current.error = "uncertain", error.message
                return deepcopy(current)
            return self.repository.run(fail)
        def apply(state):
            current = state.sandbox_orders[order_id]
            if webhook:
                previous = state.sandbox_webhooks.get(webhook.id)
                if previous:
                    if previous.digest != webhook.digest:
                        raise DomainError("webhook_conflict", "Event ID was reused with different bytes.", 409)
                    return deepcopy(current)
            current.provider_order_id = order.provider_order_id
            rank = {"created": 0, "failed": 1, "authorized": 2, "captured": 3}
            for payment in checked:
                prior = current.payments.get(payment.id)
                if prior and rank[prior.status] > rank[payment.status]:
                    continue
                # The provider aggregate includes pending refunds and can fall
                # when they fail. Completed refund rows remain monotonic instead.
                if not prior or prior.status != payment.status:
                    self.event(current, f"Test payment {payment.status}: {payment.id}", webhook.origin if webhook else self.provider.evidence)
                current.payments[payment.id] = payment
            refund_rank = {"reserved": 0, "uncertain": 0, "pending": 1, "failed": 2, "processed": 3}
            for refund in checked_refunds:
                # Another request can reserve an intent after the GET snapshot.
                # Match again inside the atomic commit to avoid a second refund row.
                match = next((r for r in current.refunds.values() if r.provider_id == refund.provider_id or r.receipt == refund.receipt), None)
                if match:
                    if match.amount_paise != refund.amount_paise or match.payment_id != refund.payment_id:
                        raise DomainError("provider_mismatch", "Concurrent refund does not match its reserved intent.", 503)
                    refund.id = match.id
                prior = current.refunds.get(refund.id)
                if prior and refund_rank[prior.status] > refund_rank[refund.status]:
                    continue
                if not prior or prior.status != refund.status:
                    self.event(current, f"Test refund {refund.status}: {refund.provider_id}", webhook.origin if webhook else self.provider.evidence)
                current.refunds[refund.id] = refund
                op = state.sandbox_operations.get(refund.id)
                if op:
                    op.phase = "settled"
            unresolved = False
            for op in state.sandbox_operations.values():
                if op.order_id != current.id:
                    continue
                if op.kind == "order":
                    op.phase = "settled"
                elif op.phase in {"dispatching", "uncertain"}:
                    unresolved = True
            current.sync = "uncertain" if unresolved else "synchronized"
            current.error = "An unconfirmed refund reservation remains. Reconciliation does not repeat a refund POST." if unresolved else None
            current.last_synced_at = now()
            if webhook:
                state.sandbox_webhooks[webhook.id] = webhook
                self.event(current, "Verified and reconciled " + webhook.event, webhook.origin)
            else:
                self.event(current, "Provider payment/refund history synchronized", self.provider.evidence)
            return deepcopy(current)
        return self.repository.run(apply)

    def refund(self, order_id, request):
        self.enabled()
        # Same-operation retries must not perform another external mutation.
        previous = self.repository.run(lambda s: deepcopy(s.sandbox_operations.get(str(request.operation_id))))
        if previous:
            order, _ = self.claim(request, "refund", order_id)
            return order
        current = self.reconcile(order_id, request.payment_id)
        if current.sync != "synchronized":
            raise DomainError("reconciliation_required", "Provider state is uncertain. Synchronize before requesting a refund.", 409)
        order, dispatch = self.claim(request, "refund", order_id)
        if not dispatch:
            return order
        rid = str(request.operation_id)
        refund = order.refunds[rid]
        try:
            entity = self.provider.call("POST", f"payments/{refund.payment_id}/refund", {"amount": refund.amount_paise, "speed": "normal", "receipt": refund.receipt, "notes": {"refundradar": "synthetic_test_only"}}, headers={"X-Refund-Idempotency": refund.receipt})
            checked = self.refund_entity(order, entity)
            if checked.id != rid:
                raise DomainError("provider_mismatch", "Refund receipt does not match the reserved operation.", 503)
        except ProviderFailure as error:
            return self.failure(order.id, rid, error.message, error.uncertain)
        except DomainError as error:
            return self.failure(order.id, rid, error.message)
        def finish(state):
            target = state.sandbox_orders[order.id]
            prior = target.refunds[rid]
            # A webhook may already have observed completion while POST was in flight.
            rank = {"reserved": 0, "uncertain": 0, "pending": 1, "failed": 2, "processed": 3}
            if rank[checked.status] >= rank[prior.status]:
                target.refunds[rid] = checked
            state.sandbox_operations[rid].phase = "settled"
            target.sync, target.error = "synchronized", None
            target.last_synced_at = now()
            self.event(target, f"Normal test refund {checked.status}: {checked.provider_id}", self.provider.evidence)
            return deepcopy(target)
        return self.repository.run(finish)

    def webhook(self, raw, signature, event_id, replay=False):
        self.enabled()
        secret = self.settings.razorpay_webhook_secret.get_secret_value()
        if len(raw) > 262144 or not signature or not re.fullmatch(r"[a-fA-F0-9]{64}", signature) or not event_id or not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", event_id):
            raise DomainError("invalid_webhook", "Webhook headers/body exceed the supported contract.", 400)
        expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature.lower()):
            raise DomainError("invalid_signature", "Webhook signature is invalid.", 400)
        origin = "local_signed_replay" if replay else "signed_webhook_endpoint"
        key = hashlib.sha256((origin + ":" + event_id).encode()).hexdigest()
        digest = hashlib.sha256(raw).hexdigest()
        previous = self.repository.run(lambda s: s.sandbox_webhooks.get(key))
        if previous:
            if previous.digest != digest:
                raise DomainError("webhook_conflict", "Event ID was reused with different bytes.", 409)
            return self.get(previous.order_id)
        try:
            payload = json.loads(raw)
            event = payload["event"]
            if event not in {"payment.authorized", "payment.captured", "payment.failed", "order.paid", "refund.created", "refund.processed", "refund.failed"}:
                raise ValueError("Unsupported event")
            entity = payload["payload"].get("payment", {}).get("entity")
            refund = payload["payload"].get("refund", {}).get("entity")
            if not entity and refund:
                entity = self.provider.call("GET", "payments/" + identity(refund.get("payment_id"), "pay"))
            provider_order_id = identity(entity.get("order_id"), "order")
        except (KeyError, TypeError, ValueError, AttributeError):
            raise DomainError("invalid_webhook", "Unsupported webhook payload.", 422) from None
        orders = self.list()
        order = next((o for o in orders if o.provider_order_id == provider_order_id), None)
        if not order:
            raise DomainError("sandbox_not_found", "Webhook does not reference a known local order.", 404)
        previous = self.repository.run(lambda s: s.sandbox_webhooks.get(key))
        if previous:
            if previous.digest != digest:
                raise DomainError("webhook_conflict", "Event ID was reused with different bytes.", 409)
            return self.get(order.id)
        receipt = WebhookReceipt(id=key, digest=digest, event=event, order_id=order.id, origin=origin)
        # Even a signed local replay cannot establish success without API reconciliation.
        result = self.reconcile(order.id, webhook=receipt)
        if not self.repository.run(lambda s: key in s.sandbox_webhooks):
            raise DomainError("reconciliation_required", "Webhook could not be reconciled; no event receipt was acknowledged.", 503)
        return result

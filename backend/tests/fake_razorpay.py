"""Test-only injected provider. Never selected by production configuration."""
from copy import deepcopy
from threading import RLock
from app.services.payments.razorpay import ProviderFailure


class FakeRazorpay:
    evidence = "mocked_test_provider"
    def __init__(self):
        self.orders, self.payments, self.refunds = {}, {}, {}
        self.calls = []
        self.lock = RLock()
        self.timeout_after_accept = False
        self.reject_next = False
        self.pending_refunds = False
        self.stale = False

    def pay(self, order_id, status="captured"):
        with self.lock:
            order = self.orders[order_id]
            pid = "pay_Fake" + str(len(self.payments) + 1)
            self.payments[pid] = {"id": pid, "order_id": order_id, "amount": order["amount"], "currency": "INR", "status": status, "captured": status == "captured", "amount_refunded": 0}
            return deepcopy(self.payments[pid])

    def call(self, method, path, data=None, params=None, headers=None):
        with self.lock:
            self.calls.append((method, path, deepcopy(data), deepcopy(headers)))
            if self.reject_next:
                self.reject_next = False
                raise ProviderFailure("Synthetic provider rejection", False)
            if method == "POST" and path == "orders":
                oid = "order_Fake" + str(len(self.orders) + 1)
                result = {"id": oid, **data, "status": "created"}
                self.orders[oid] = result
            elif method == "POST" and path.endswith("/refund"):
                pid = path.split("/")[1]
                payment = self.payments[pid]
                if data["amount"] > payment["amount"] - payment["amount_refunded"]:
                    raise ProviderFailure("Synthetic provider excessive refund", False)
                rid = "rfnd_Fake" + str(len(self.refunds) + 1)
                result = {"id": rid, "payment_id": pid, "amount": data["amount"], "currency": "INR", "receipt": data["receipt"], "status": "pending" if self.pending_refunds else "processed"}
                self.refunds[rid] = result
                if not self.pending_refunds:
                    payment["amount_refunded"] += data["amount"]
            elif method == "GET" and path == "orders":
                result = self.collection([o for o in self.orders.values() if o["receipt"] == params["receipt"]])
            elif method == "GET" and path.startswith("orders/") and path.endswith("/payments"):
                result = self.collection([p for p in self.payments.values() if p["order_id"] == path.split("/")[1]])
            elif method == "GET" and path.startswith("orders/"):
                result = self.orders[path.split("/")[1]]
            elif method == "GET" and path.startswith("payments/") and path.endswith("/refunds"):
                result = self.collection([r for r in self.refunds.values() if r["payment_id"] == path.split("/")[1]])
            elif method == "GET" and path.startswith("payments/"):
                result = self.payments[path.split("/")[1]]
            else:
                raise AssertionError("Unexpected test provider operation")
            if method == "POST" and self.timeout_after_accept:
                self.timeout_after_accept = False
                raise ProviderFailure("Synthetic timeout after provider acceptance", True)
            result = deepcopy(result)
            if self.stale and method == "GET":
                entities = result.get("items", [result])
                for entity in entities:
                    if str(entity.get("id", "")).startswith("pay_"):
                        entity["status"], entity["captured"] = "authorized", False
            return result

    def collection(self, rows):
        return {"items": deepcopy(rows), "count": len(rows)}

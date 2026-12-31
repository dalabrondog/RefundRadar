from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock
from typing import Iterator, Protocol, ContextManager, Callable, TypeVar
from app.models.ledger import Transaction, Refund, Dispute, TransactionEvent
from app.models.sandbox import SandboxOrder, GatewayOperation, WebhookReceipt


@dataclass
class LedgerState:
    transactions: dict[str, Transaction] = field(default_factory=dict)
    refunds: dict[str, Refund] = field(default_factory=dict)
    disputes: dict[str, Dispute] = field(default_factory=dict)
    events: list[TransactionEvent] = field(default_factory=list)
    operations: dict[str, tuple[str, object]] = field(default_factory=dict)
    sandbox_orders: dict[str, SandboxOrder] = field(default_factory=dict)
    sandbox_operations: dict[str, GatewayOperation] = field(default_factory=dict)
    sandbox_webhooks: dict[str, WebhookReceipt] = field(default_factory=dict)
    tick: int = 0
    revision: int = 0


T = TypeVar("T")


class LedgerRepository(Protocol):
    def unit_of_work(self) -> ContextManager[LedgerState]: ...
    def run(self, operation: Callable[[LedgerState], T]) -> T: ...


class InMemoryLedgerRepository:
    """Single-process atomic unit of work; a Firestore adapter must provide this contract.

    Roll back the whole operation on failure, including events/idempotency entries.
    Never expose mutable state outside the context; services return deep copies.
    """

    def __init__(self, initial: LedgerState | None = None):
        self._state = initial if initial is not None else LedgerState()
        self._lock = RLock()

    def run(self, operation: Callable[[LedgerState], T]) -> T:
        with self.unit_of_work() as state:
            return operation(state)

    @contextmanager
    def unit_of_work(self) -> Iterator[LedgerState]:
        with self._lock:
            backup = deepcopy(self._state)
            try:
                yield self._state
            except Exception:
                self._state = backup
                raise

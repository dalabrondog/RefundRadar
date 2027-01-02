"""One native-heavy operation per Uvicorn worker; excess work is retryable."""
from threading import BoundedSemaphore

PROCESSING_SLOT = BoundedSemaphore(1)

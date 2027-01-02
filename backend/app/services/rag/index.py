from pathlib import Path
from threading import RLock
import hashlib
import json
import math
import os
import uuid
from app.models.assistant import Passage
from app.services.errors import DomainError
from app.services.processing_budget import PROCESSING_SLOT
from app.services.rag.knowledge import MODEL, REVISION, DIMENSIONS, corpus, fingerprint, applicable

# Defaults apply before lazy NumPy/FAISS imports, including native Windows entry
# points. Do not spawn a machine-sized BLAS/OpenMP pool for 22 tiny vectors.
for _thread_variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_thread_variable, "1")

ROOT = Path(__file__).resolve().parents[3] / ".rag"


class LocalIndex:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.lock = RLock()
        self.encoder = None
        self.index = None
        self.passages = corpus()
        self.version = fingerprint(self.passages)

    def ready(self):
        from app.services.rag.encoder import ONNX_FILE
        return (self.root / self.version / "vectors.json").is_file() and (self.root / "model" / ONNX_FILE).is_file()

    def embed(self, texts):
        if not PROCESSING_SLOT.acquire(blocking=False):
            raise DomainError("processing_busy", "Local image or knowledge processing is busy. Wait a moment and retry.", 429)
        try:
            return self._embed(texts)
        finally:
            PROCESSING_SLOT.release()

    def _embed(self, texts):
        # Caller holds the process-wide native allocation budget, including
        # first-use imports. No image worker can overlap session initialization.
        import numpy as np
        with self.lock:
            from app.services.rag.encoder import Encoder
            encoder = Encoder(self.root / "model")
            try:
                return np.ascontiguousarray(encoder.encode(texts), dtype="float32")
            finally:
                del encoder

    def build(self):
        vectors = self.embed([p.text for p in self.passages])
        payload = json.dumps(vectors.tolist(), allow_nan=False).encode()
        folder = self.root / self.version
        folder.mkdir(parents=True, exist_ok=True)
        temp = folder / (uuid.uuid4().hex + ".tmp")
        temp.write_bytes(payload)
        os.replace(temp, folder / "vectors.json")
        manifest = {"version": self.version, "sha256": hashlib.sha256(payload).hexdigest(), "dimensions": DIMENSIONS, "count": len(self.passages), "model": MODEL, "revision": REVISION, "metric": "cosine / normalized inner product", "passages": [p.model_dump(mode="json") for p in self.passages]}
        temp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        os.replace(temp, folder / "manifest.json")
        self.index = None
        self.load()

    def load(self):
        import numpy as np
        import faiss
        faiss.omp_set_num_threads(1)
        with self.lock:
            if self.index is not None:
                return
            try:
                folder = self.root / self.version
                file = folder / "vectors.json"
                if file.stat().st_size > 5_000_000 or (folder / "manifest.json").stat().st_size > 1_000_000:
                    raise ValueError("Oversized artifact")
                manifest = json.loads((folder / "manifest.json").read_text())
                payload = file.read_bytes()
                if manifest["version"] != self.version or manifest["sha256"] != hashlib.sha256(payload).hexdigest():
                    raise ValueError("Stale/corrupt artifact")
                if manifest["passages"] != [p.model_dump(mode="json") for p in self.passages]:
                    raise ValueError("Source mismatch")
                data = json.loads(payload)
                if len(data) != len(self.passages) or not 1 <= len(data) <= 500 or any(len(row) != DIMENSIONS or any(type(n) not in (float, int) or not math.isfinite(n) for n in row) for row in data):
                    raise ValueError("Invalid vectors")
                vectors = np.asarray(data, dtype="float32")
                if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=0.01):
                    raise ValueError("Unnormalized vectors")
                self.index = faiss.IndexFlatIP(DIMENSIONS)
                self.index.add(vectors)
            except (OSError, ValueError, KeyError, TypeError):
                raise DomainError("rag_unavailable", "Local index is missing, stale or corrupt. Rebuild it from reviewed sources.", 503)

    def search(self, question, day, top_k=4, min_score=0.28):
        if not PROCESSING_SLOT.acquire(blocking=False):
            raise DomainError("processing_busy", "Local image or knowledge processing is busy. Wait a moment and retry.", 429)
        try:
            self.load()
            vector = self._embed([question])
            with self.lock:
                scores, ids = self.index.search(vector, len(self.passages))
            return [self.passages[int(i)].model_copy(update={"score": round(float(score), 4)}) for score, i in zip(scores[0], ids[0]) if i >= 0 and score >= min_score and applicable(self.passages[int(i)], day)][:top_k]
        finally:
            PROCESSING_SLOT.release()

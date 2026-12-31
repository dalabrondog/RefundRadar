from pathlib import Path
from threading import RLock
import hashlib
import json
import math
import os
import uuid
from app.models.assistant import Passage
from app.services.errors import DomainError
from app.services.rag.knowledge import MODEL, REVISION, DIMENSIONS, corpus, fingerprint, applicable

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
        return (self.root / self.version / "vectors.json").is_file() and (self.root / "model/config.json").is_file()

    def embed(self, texts):
        import numpy as np
        with self.lock:
            if self.encoder is None:
                if not (self.root / "model/config.json").is_file():
                    raise DomainError("rag_unavailable", "Build the local knowledge index first; no model is downloaded during a request.", 503)
                os.environ.setdefault("HF_HUB_OFFLINE", "1")
                os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
                import torch
                from sentence_transformers import SentenceTransformer
                torch.set_num_threads(2)
                self.encoder = SentenceTransformer(str(self.root / "model"), device="cpu", local_files_only=True, trust_remote_code=False, model_kwargs={"use_safetensors": True})
            vectors = self.encoder.encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
            return np.ascontiguousarray(vectors, dtype="float32")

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
        self.load()
        vector = self.embed([question])
        with self.lock:
            scores, ids = self.index.search(vector, len(self.passages))
        return [self.passages[int(i)].model_copy(update={"score": round(float(score), 4)}) for score, i in zip(scores[0], ids[0]) if i >= 0 and score >= min_score and applicable(self.passages[int(i)], day)][:top_k]

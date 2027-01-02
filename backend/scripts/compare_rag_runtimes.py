"""Optional offline reference evaluation. Requires requirements-reference.txt.

The old safetensors model must already exist under .rag/model; this script never
downloads a model or calls Gemini. Output is aggregate public-fixture metrics.
"""
import json
import os
from datetime import date
from pathlib import Path
import sys
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
from sentence_transformers import SentenceTransformer
from app.services.rag.encoder import Encoder
from app.services.rag.index import ROOT
from app.services.rag.knowledge import corpus, applicable, MODEL, REVISION
from app.services.rag.assistant import canonical_topic

torch.set_num_threads(2)
passages = corpus()
cases = json.loads((ROOT.parents[1] / "data/samples/rag/evaluation-cases.json").read_text())
texts = [p.text for p in passages] + [c["question"] for c in cases]
reference = SentenceTransformer(str(ROOT / "model"), device="cpu", local_files_only=True,
    trust_remote_code=False, model_kwargs={"use_safetensors": True})
old = reference.encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
new = Encoder(ROOT / "model").encode(texts)
results = []
for vectors, name in ((old, "torch-safetensors"), (new, "onnx-quint8-avx2")):
    positive, negative = [], []
    for i, case in enumerate(cases):
        scores = vectors[:len(passages)] @ vectors[len(passages) + i]
        found = [passages[j].id for j in np.argsort(-scores) if scores[j] >= .28
                 and applicable(passages[j], date.fromisoformat(case["date"]))][:4] if canonical_topic(case["question"]) else []
        relevant = set(case["relevant"])
        if relevant:
            positive.append((bool(found and found[0] in relevant), len(set(found) & relevant) / len(relevant)))
        else:
            negative.append(not found)
    results.append({"runtime": name, "hit_at_1": sum(x[0] for x in positive) / len(positive),
        "recall_at_4": sum(x[1] for x in positive) / len(positive), "abstention_accuracy": sum(negative) / len(negative)})
agreement = (old * new).sum(axis=1)
print(json.dumps({"model": MODEL, "revision": REVISION, "summary": results,
    "texts": len(texts), "minimum_cosine_agreement": float(agreement.min()),
    "mean_cosine_agreement": float(agreement.mean()),
    "limitation": "15 hand-labelled cases; provenance is not semantic proof; no Gemini calls."}, indent=2))

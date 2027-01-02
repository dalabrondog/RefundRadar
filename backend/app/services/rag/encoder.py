"""Pinned local MiniLM ONNX inference; no Torch, remote code or request downloads."""
import hashlib
from pathlib import Path
from app.services.errors import DomainError

ONNX_FILE = "onnx/model_quint8_avx2.onnx"
ONNX_SHA256 = "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"
TOKENIZER_SHA256 = "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"


def artifact_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Encoder:
    def __init__(self, folder: Path):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        path = folder / ONNX_FILE
        if not path.is_file() or path.stat().st_size != 23046789 or artifact_digest(path) != ONNX_SHA256:
            raise DomainError("rag_unavailable", "Pinned local ONNX model is missing or corrupt. Run the explicit model build.", 503)
        tokenizer = folder / "tokenizer.json"
        if not tokenizer.is_file() or tokenizer.stat().st_size > 1_000_000 or artifact_digest(tokenizer) != TOKENIZER_SHA256:
            raise DomainError("rag_unavailable", "Pinned local tokenizer is missing or corrupt. Run the explicit model build.", 503)
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        self.session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        import numpy as np
        # One item at a time bounds activations even for a full corpus build.
        rows = []
        for text in texts:
            encoded = self.tokenizer.encode(text)
            inputs = {"input_ids": np.array([encoded.ids], dtype=np.int64),
                      "attention_mask": np.array([encoded.attention_mask], dtype=np.int64),
                      "token_type_ids": np.array([encoded.type_ids], dtype=np.int64)}
            tokens = self.session.run(None, {i.name: inputs[i.name] for i in self.session.get_inputs()})[0]
            mask = inputs["attention_mask"][..., None].astype(np.float32)
            vector = (tokens * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
            vector /= np.linalg.norm(vector, axis=1, keepdims=True).clip(min=1e-12)
            rows.append(vector[0])
        return np.ascontiguousarray(rows, dtype=np.float32)

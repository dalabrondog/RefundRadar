"""Explicit public-model download and reproducible local index build."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.rag.index import LocalIndex, ROOT
from app.services.rag.knowledge import MODEL, REVISION

parser = argparse.ArgumentParser()
parser.add_argument("--download-model", action="store_true")
args = parser.parse_args()
if args.download_model:
    from huggingface_hub import snapshot_download
    from app.services.rag.encoder import ONNX_FILE
    snapshot_download(MODEL, revision=REVISION, local_dir=ROOT / "model", allow_patterns=["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", ONNX_FILE])
index = LocalIndex()
index.build()
print(f"Built {len(index.passages)} passages; 384-dimensional CPU embeddings; version {index.version}")

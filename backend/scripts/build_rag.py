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
    snapshot_download(MODEL, revision=REVISION, local_dir=ROOT / "model", allow_patterns=["config.json", "config_sentence_transformers.json", "modules.json", "sentence_bert_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json", "vocab.txt", "model.safetensors", "1_Pooling/config.json"])
index = LocalIndex()
index.build()
print(f"Built {len(index.passages)} passages; 384-dimensional CPU embeddings; version {index.version}")

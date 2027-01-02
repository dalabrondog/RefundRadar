"""Resource-bound regression tests; real retrieval retains the reviewed catalog."""
from pathlib import Path
import subprocess
import sys
import pytest
from pydantic import ValidationError
from app.core.config import Settings
from app.services.errors import DomainError
from app.services.rag.encoder import Encoder
from app.services.rag.index import LocalIndex


@pytest.mark.parametrize("variable", ["RAILWAY_ENVIRONMENT_ID", "RAILWAY_PROJECT_ID"])
def test_railway_cannot_start_with_local_auth(monkeypatch, variable):
    monkeypatch.setenv(variable, "deployment-test")
    with pytest.raises(ValidationError, match="Firebase authentication"):
        Settings(_env_file=None, storage_mode="memory")


def test_missing_quantized_model_fails_closed(tmp_path):
    with pytest.raises(DomainError, match="Pinned local ONNX"):
        Encoder(tmp_path)


def test_real_retrieval_quality_and_no_torch_import():
    if not LocalIndex().ready():
        pytest.skip("Run the explicit pinned ONNX model build first")
    script = '''
from datetime import date
import sys,json
from pathlib import Path
from app.services.rag.index import LocalIndex
from app.services.rag.assistant import canonical_topic
index=LocalIndex(); positive=[]; negative=[]
for case in json.loads(Path('../data/samples/rag/evaluation-cases.json').read_text()):
    found=index.search(case['question'],date.fromisoformat(case['date'])) if canonical_topic(case['question']) else []
    relevant=set(case['relevant']); ids=[p.id for p in found]
    if relevant: positive.append((bool(ids and ids[0] in relevant),len(set(ids)&relevant)/len(relevant)))
    else: negative.append(not found)
assert sum(x[0] for x in positive)/len(positive)>=.9
assert all(x[1]==1 for x in positive) and all(negative)
assert 'torch' not in sys.modules and 'sentence_transformers' not in sys.modules
import faiss
assert faiss.omp_get_max_threads()==1
'''
    subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[1], check=True, timeout=45)

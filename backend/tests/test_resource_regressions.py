from io import BytesIO
import importlib.util
from pathlib import Path
import subprocess
import sys
import json
import asyncio
from unittest.mock import Mock
import numpy as np
import cv2
from PIL import Image, ImageOps
import pytest
from app.core.config import Settings
from app.services.errors import DomainError
from app.services.ocr import OCRService
from app.services.ocr_pipeline import decode_image, prepare, process
from app.services.processing_budget import PROCESSING_SLOT
from app.services.rag.index import LocalIndex
from app.core.upload_limit import UploadLimit


def test_http_ocr_import_does_not_load_image_runtime():
    subprocess.run([sys.executable, "-c", "import sys; import app.api.v1.ocr; assert not any(m in sys.modules for m in ('cv2','PIL','pytesseract'))"], cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)


def test_ocr_and_embeddings_share_one_bounded_native_slot(tmp_path):
    service = OCRService(Settings(_env_file=None, storage_mode="memory"))
    assert service.slots is PROCESSING_SLOT
    assert PROCESSING_SLOT.acquire(False)
    try:
        with pytest.raises(DomainError) as error:
            LocalIndex(tmp_path).embed(["UPI reversal"])
        assert error.value.code == "processing_busy" and error.value.status_code == 429
        with pytest.raises(DomainError) as error:
            service.extract(b"synthetic")
        assert error.value.code == "ocr_busy"
    finally:
        PROCESSING_SLOT.release()


def test_failed_embedding_releases_budget_without_retaining_session(tmp_path):
    index = LocalIndex(tmp_path)
    with pytest.raises(DomainError):
        index.embed(["UPI reversal"])
    assert index.encoder is None
    assert PROCESSING_SLOT.acquire(False)
    PROCESSING_SLOT.release()


def test_tiled_alpha_matches_full_white_composite_exactly():
    rng = np.random.default_rng(12)
    data = rng.integers(0, 256, (280, 180, 4), dtype=np.uint8)
    original = Image.fromarray(data)
    expected = Image.alpha_composite(Image.new("RGBA", original.size, "white"), original).convert("RGB")
    buffer = BytesIO()
    original.save(buffer, format="PNG")
    decoded, _ = decode_image(buffer.getvalue())
    assert np.array_equal(np.asarray(decoded), np.asarray(expected))
    decoded.close()


def test_tiled_preprocessing_matches_original_opencv_pixels():
    rng = np.random.default_rng(3)
    image = Image.fromarray(rng.integers(0, 256, (700, 1500, 3), dtype=np.uint8))
    gray = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    expected = cv2.medianBlur(cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray), 3)
    assert np.array_equal(np.asarray(prepare(image, "contrast")), expected)


def test_decoded_pixels_are_closed_before_tesseract_and_private_scratch_removed(monkeypatch):
    image = Image.new("RGB", (400, 300), "white")
    monkeypatch.setattr("app.services.ocr_pipeline.decode_image", lambda _: (image, "PNG"))
    paths = []
    def engine(path, **kwargs):
        with pytest.raises(ValueError):
            image.getpixel((0, 0))
        paths.append(Path(path))
        with Image.open(path) as prepared:
            assert prepared.mode == "L" and prepared.size == ((400, 300) if Path(path).stem == "original" else (800, 600))
        return {"text": ["Refund"], "conf": [90], "block_num": [1], "par_num": [1], "line_num": [1]}
    monkeypatch.setattr("app.services.ocr_pipeline.pytesseract.image_to_data", engine)
    assert process(b"synthetic", "auto", "tesseract").text == "Refund"
    assert paths and all(not path.exists() for path in paths)


@pytest.mark.parametrize("event", ["max", "oom", "oom_kill"])
def test_container_gate_cannot_pass_a_capped_or_oom_peak(event):
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("container_gate", root / "scripts/verify-container.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    values = {"memory.max": gate.LIMIT, "memory.swap.max": 0, "memory.peak": gate.LIMIT - 1, "events": {event: 1}}
    with pytest.raises(AssertionError, match="Memory pressure"):
        gate.validate_memory(values)


def test_parent_worker_scratch_removed_after_error(monkeypatch):
    service = OCRService(Settings(_env_file=None, storage_mode="memory"))
    child = Mock()
    child.communicate.return_value = (b'{"ok":false,"code":"invalid_image","message":"Invalid","status":422}', b"")
    constructor = Mock(return_value=child)
    monkeypatch.setattr("app.services.ocr.subprocess.Popen", constructor)
    with pytest.raises(DomainError):
        service.extract(b"invalid")
    folder = Path(constructor.call_args.kwargs["env"]["TMPDIR"])
    assert not folder.exists()


def test_worker_phases_are_sequential_and_share_one_total_deadline(monkeypatch):
    service = OCRService(Settings(_env_file=None, storage_mode="memory"))
    prepared = Mock()
    prepared.communicate.return_value = (b'{"ok":true}', b"")
    recognized = Mock()
    synthetic = {"text": "Synthetic mock", "lines": [], "fields": {}, "mean_confidence": 0,
                 "duration_ms": 0, "image_format": "PNG", "width": 400, "height": 300,
                 "selected_strategy": "original", "attempts": [], "warnings": []}
    recognized.communicate.return_value = (json.dumps({"ok": True, "result": synthetic}).encode(), b"")
    calls = []
    def construct(command, **kwargs):
        calls.append((command, kwargs))
        if command[3] == "recognize":
            assert prepared.communicate.called, "Preprocessing must have exited before recognition starts"
            return recognized
        return prepared
    monkeypatch.setattr("app.services.ocr.subprocess.Popen", construct)
    monkeypatch.setattr("app.services.ocr.perf_counter", Mock(side_effect=[0, 1, 5, 6]))
    assert service.extract(b"synthetic").text == "Synthetic mock"
    assert prepared.communicate.call_args.kwargs["timeout"] == 11
    assert recognized.communicate.call_args.kwargs["timeout"] == 7
    assert [command[3] for command, _ in calls] == ["prepare", "recognize"]
    assert not Path(calls[0][1]["env"]["TMPDIR"]).exists()


def test_parallel_ocr_body_is_rejected_before_multipart_read():
    async def check():
        entered, release = asyncio.Event(), asyncio.Event()
        reads, responses = [], []
        async def receive():
            reads.append(True)
            return {"type": "http.request", "body": b"synthetic", "more_body": False}
        async def send(message):
            responses.append(message)
        async def app(scope, receive, send):
            entered.set()
            await release.wait()
            await receive()
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        middleware = UploadLimit(app)
        scope = {"type": "http", "method": "POST", "path": "/api/v1/ocr/extract", "headers": []}
        first = asyncio.create_task(middleware(scope, receive, send))
        await entered.wait()
        await middleware(scope, receive, send)
        assert not reads and responses[0]["status"] == 429
        release.set()
        await first
        await middleware(scope, receive, send)
        assert len(reads) == 2  # Admission was released after the first request.
    asyncio.run(check())


def test_webp_still_decoder_preserves_alpha_and_exif_orientation():
    source = Image.new("RGBA", (200, 100), (10, 120, 200, 120))
    source.paste((200, 40, 20, 255), (20, 20, 70, 80))
    exif = Image.Exif()
    exif[274] = 6
    buffer = BytesIO()
    source.save(buffer, format="WEBP", lossless=True, exif=exif)
    with Image.open(BytesIO(buffer.getvalue())) as saved:
        oriented = ImageOps.exif_transpose(saved).convert("RGBA")
        expected = Image.alpha_composite(Image.new("RGBA", oriented.size, "white"), oriented).convert("RGB")
    decoded, actual_format = decode_image(buffer.getvalue())
    assert actual_format == "WEBP" and decoded.size == (100, 200)
    assert np.array_equal(np.asarray(decoded), np.asarray(expected))


def test_oversized_webp_header_is_rejected_before_canvas_allocation(monkeypatch):
    header = bytearray(30)
    header[:4], header[8:12], header[12:16] = b"RIFF", b"WEBP", b"VP8X"
    header[24:27] = (16000 - 1).to_bytes(3, "little")
    header[27:30] = (16000 - 1).to_bytes(3, "little")
    monkeypatch.setattr("app.services.ocr_pipeline.Image.open", Mock(side_effect=AssertionError("Must reject before opening codec")))
    with pytest.raises(DomainError) as error:
        decode_image(bytes(header))
    assert error.value.status_code == 413

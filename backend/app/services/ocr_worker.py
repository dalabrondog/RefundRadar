"""Disposable local image/OCR process. Protocol output only; no screenshot logs."""
import json
import sys
from pathlib import Path
from app.services.ocr_pipeline import prepare_passes, recognize_passes, MAX_BYTES
from app.services.errors import DomainError


def main():
    try:
        if len(sys.argv) != 4:
            raise DomainError("ocr_strategy", "Unsupported worker phase.", 422)
        folder = Path(sys.argv[3])
        if sys.argv[1] == "prepare" and sys.argv[2] in {"auto", "original", "contrast", "threshold"}:
            metadata = prepare_passes(sys.stdin.buffer.read(MAX_BYTES + 1), sys.argv[2], folder)
            (folder / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
            response = {"ok": True}
        elif sys.argv[1] == "recognize":
            file = folder / "metadata.json"
            if file.stat().st_size > 4096:
                raise ValueError("Invalid private metadata")
            metadata = json.loads(file.read_text(encoding="utf-8"))
            if not metadata["strategies"] or any(s not in {"original", "contrast", "threshold"} for s in metadata["strategies"]):
                raise ValueError("Invalid private strategy")
            result = recognize_passes(metadata, folder, sys.argv[2])
            response = {"ok": True, "result": result.model_dump(mode="json")}
        else:
            raise DomainError("ocr_strategy", "Unsupported preprocessing strategy.", 422)
    except DomainError as error:
        response = {"ok": False, "code": error.code, "message": error.message, "status": error.status_code}
    except Exception:
        response = {"ok": False, "code": "ocr_processing", "message": "Local image processing failed. Try another screenshot.", "status": 422}
    sys.stdout.write(json.dumps(response))


if __name__ == "__main__":
    main()

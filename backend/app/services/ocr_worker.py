"""Disposable local image/OCR process. Protocol output only; no screenshot logs."""
import json
import sys
from app.services.ocr_pipeline import process, MAX_BYTES
from app.services.errors import DomainError


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] not in {"auto", "original", "contrast", "threshold"}:
            raise DomainError("ocr_strategy", "Unsupported preprocessing strategy.", 422)
        result = process(sys.stdin.buffer.read(MAX_BYTES+1), sys.argv[1], sys.argv[2])
        response = {"ok": True, "result": result.model_dump(mode="json")}
    except DomainError as error:
        response = {"ok": False, "code": error.code, "message": error.message, "status": error.status_code}
    except Exception:
        response = {"ok": False, "code": "ocr_processing", "message": "Local image processing failed. Try another screenshot.", "status": 422}
    sys.stdout.write(json.dumps(response))


if __name__ == "__main__":
    main()

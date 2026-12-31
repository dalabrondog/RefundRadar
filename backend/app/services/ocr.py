import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from threading import BoundedSemaphore
from time import perf_counter
from app.models.ocr import OCRResult
from app.services.errors import DomainError


def worker_environment():
    # Image codecs do not need application/provider/cloud credentials.
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL", "TESSDATA_PREFIX", "LOCALAPPDATA"}
    return {**{k: v for k, v in os.environ.items() if k.upper() in allowed}, "OMP_THREAD_LIMIT": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8"}


class OCRService:
    def __init__(self, settings):
        command = settings.tesseract_cmd
        self.backend_root = Path(__file__).resolve().parents[2]
        self.executable = shutil.which(command) if command == "tesseract" else str((self.backend_root / command).resolve())
        self.timeout = settings.ocr_timeout_seconds
        self.slots = BoundedSemaphore(2)

    def status(self):
        if not self.executable or not Path(self.executable).is_file():
            return {"available": False, "version": None, "message": "Configure the local Tesseract executable and English model."}
        try:
            version = subprocess.run([self.executable, "--version"], capture_output=True, timeout=2, check=True).stdout.decode(errors="replace").splitlines()[0][:100]
            languages = subprocess.run([self.executable, "--list-langs"], capture_output=True, timeout=2, check=True).stdout.decode(errors="replace").splitlines()
            available = "eng" in languages
            return {"available": available, "version": version, "message": "Local English OCR ready." if available else "English traineddata is missing."}
        except (OSError, subprocess.SubprocessError, IndexError):
            return {"available": False, "version": None, "message": "Local Tesseract could not start."}

    def extract(self, data: bytes, strategy="auto"):
        if not self.slots.acquire(blocking=False):
            raise DomainError("ocr_busy", "OCR is busy. Wait for the current images to finish and retry.", 429)
        start = perf_counter()
        process = None
        try:
            process = subprocess.Popen([sys.executable, "-m", "app.services.ocr_worker", strategy, self.executable or "tesseract"], cwd=self.backend_root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env=worker_environment(),
                creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW) if os.name == "nt" else 0, start_new_session=os.name != "nt")
            output, _ = process.communicate(data, timeout=self.timeout)
            try:
                result = json.loads(output)
                if not result.get("ok"):
                    raise DomainError(result["code"], result["message"], result["status"])
                parsed = OCRResult.model_validate(result["result"])
            except (ValueError, UnicodeError, TypeError, KeyError, AttributeError):
                raise DomainError("ocr_processing", "The local OCR worker failed. Try a smaller screenshot.", 503)
            return parsed.model_copy(update={"duration_ms": round((perf_counter()-start)*1000)})
        except subprocess.TimeoutExpired as error:
            if os.name == "nt":
                try:
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                except (OSError, subprocess.SubprocessError):
                    process.kill()
            else:
                os.killpg(process.pid, signal.SIGKILL)
            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
            raise DomainError("ocr_timeout", "Image processing timed out. Try a smaller, clearer screenshot.", 504) from error
        except OSError as error:
            raise DomainError("ocr_unavailable", "The local OCR worker could not start.", 503) from error
        finally:
            self.slots.release()

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from app.models.ocr import OCRResult
from app.services.errors import DomainError
from app.services.processing_budget import PROCESSING_SLOT


def worker_environment(folder=None):
    # Image codecs do not need application/provider/cloud credentials.
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL", "TESSDATA_PREFIX", "LOCALAPPDATA"}
    env = {**{k: v for k, v in os.environ.items() if k.upper() in allowed}, "OMP_THREAD_LIMIT": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8"}
    if folder:
        env.update(TEMP=folder, TMP=folder, TMPDIR=folder)
    return env


class OCRService:
    def __init__(self, settings):
        command = settings.tesseract_cmd
        self.backend_root = Path(__file__).resolve().parents[2]
        self.executable = shutil.which(command) if command == "tesseract" else str((self.backend_root / command).resolve())
        self.timeout = settings.ocr_timeout_seconds
        self.slots = PROCESSING_SLOT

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
        scratch = None
        try:
            # Parent owns scratch so timeout/process-tree termination also cleans
            # up intermediate pixels and Tesseract's own temporary files.
            scratch = TemporaryDirectory(prefix="refundradar-ocr-")
            for phase, argument, payload in (("prepare", strategy, data), ("recognize", self.executable or "tesseract", None)):
                remaining = self.timeout - (perf_counter() - start)
                if remaining <= 0:
                    raise DomainError("ocr_timeout", "Image processing timed out. Try a smaller, clearer screenshot.", 504)
                process = subprocess.Popen([sys.executable, "-m", "app.services.ocr_worker", phase, argument, scratch.name], cwd=self.backend_root,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    env=worker_environment(scratch.name),
                    creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW) if os.name == "nt" else 0, start_new_session=os.name != "nt")
                output, _ = process.communicate(payload, timeout=remaining)
                try:
                    result = json.loads(output)
                    if not result.get("ok"):
                        raise DomainError(result["code"], result["message"], result["status"])
                    if phase == "recognize":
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
            try:
                if scratch is not None:
                    scratch.cleanup()
            finally:
                self.slots.release()

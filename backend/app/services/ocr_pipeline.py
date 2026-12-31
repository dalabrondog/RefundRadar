from io import BytesIO
from time import perf_counter
import warnings
import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract
from app.models.ocr import OCRAttempt, OCRLine, OCRResult, ExtractedField
from app.services.ocr_parser import extract_fields
from app.services.errors import DomainError

MAX_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 12_000_000
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def decode_image(data: bytes):
    if not data or len(data) > MAX_BYTES:
        raise DomainError("image_size", "Choose an image up to 4 MiB.", 413)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as source:
                format_name = source.format
                width, height = source.size
                if format_name not in ALLOWED_FORMATS:
                    raise DomainError("image_format", "Use a PNG, JPEG or WebP image.", 415)
                if width > 5000 or height > 5000 or width * height > MAX_PIXELS:
                    raise DomainError("image_dimensions", "Image exceeds 5000 pixels per edge or 12 megapixels.", 413)
                if width < 100 or height < 80:
                    raise DomainError("image_dimensions", "Image is too small to read. Use at least 100 by 80 pixels.", 422)
                if getattr(source, "n_frames", 1) != 1:
                    raise DomainError("animated_image", "Choose a still screenshot, not an animated image.", 415)
                source.verify()
            with Image.open(BytesIO(data)) as source:
                normalized = ImageOps.exif_transpose(source).convert("RGBA")
                background = Image.new("RGBA", normalized.size, "white")
                background.alpha_composite(normalized)
                return background.convert("RGB"), format_name
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise DomainError("invalid_image", "This file is corrupt or cannot be decoded as a supported screenshot.", 422) from error


def prepare(image, strategy):
    if strategy == "original":
        return image
    gray = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    scale = min(2.0, 1400 / image.width)
    if scale > 1 and int(image.width * scale) * int(image.height * scale) <= MAX_PIXELS:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    enhanced = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    denoised = cv2.medianBlur(enhanced, 3)
    if strategy == "threshold":
        denoised = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    return Image.fromarray(denoised)


def recognized_lines(data):
    groups = {}
    for i, word in enumerate(data.get("text", [])[:5000]):
        score = float(data["conf"][i])
        if not word.strip() or score < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        groups.setdefault(key, []).append((word.strip(), min(100, score)))
    return [OCRLine(text=" ".join(w for w, _ in values), confidence=round(sum(c for _, c in values) / len(values), 2)) for values in groups.values()][:1000]


def process(data: bytes, strategy: str, executable: str) -> OCRResult:
    start = perf_counter()
    image, format_name = decode_image(data)
    pytesseract.pytesseract.tesseract_cmd = executable
    attempts, outputs = [], []
    strategies = ["original", "contrast"] if strategy == "auto" else [strategy]
    for variant in strategies:
        begin = perf_counter()
        try:
            output = pytesseract.image_to_data(prepare(image, variant), lang="eng", config="--psm 6", output_type=pytesseract.Output.DICT, timeout=4)
        except pytesseract.TesseractNotFoundError as error:
            raise DomainError("ocr_unavailable", "Tesseract is not available. Configure the local executable and English model.", 503) from error
        except pytesseract.TesseractError as error:
            raise DomainError("ocr_engine", "Local OCR could not process this image. Check Tesseract and its English model.", 503) from error
        except RuntimeError as error:
            raise DomainError("ocr_timeout", "OCR timed out. Try a smaller, clearer screenshot.", 504) from error
        lines = recognized_lines(output)
        fields = extract_fields(lines)
        confidence = round(sum(line.confidence for line in lines) / len(lines), 2) if lines else 0
        found = sum(field.value is not None for field in fields.__dict__.values())
        attempts.append(OCRAttempt(strategy=variant, mean_confidence=confidence, recognized_words=sum(len(line.text.split()) for line in lines), fields_found=found, duration_ms=round((perf_counter()-begin)*1000)))
        outputs.append((lines, fields))
    best = max(range(len(attempts)), key=lambda i: (attempts[i].fields_found, attempts[i].mean_confidence))
    lines, fields = outputs[best]
    if not lines:
        raise DomainError("ocr_no_text", "No readable text found. Try a sharper screenshot with transaction details.", 422)
    # Different plausible readings are review work, not a reason to choose a number.
    for _, other in outputs:
        for name in type(fields).model_fields:
            field, alternative = getattr(fields, name), getattr(other, name)
            choices = list(dict.fromkeys(field.candidates + alternative.candidates))
            if field.value is not None and len(choices) > 1:
                setattr(fields, name, ExtractedField(state="ambiguous", candidates=choices, confidence=min(field.confidence or 0, alternative.confidence or 0), note="OCR passes disagree. Verify the screenshot and enter the correct value."))
    return OCRResult(text="\n".join(line.text for line in lines)[:20000], lines=lines, fields=fields,
        mean_confidence=attempts[best].mean_confidence, duration_ms=round((perf_counter()-start)*1000),
        image_format=format_name, width=image.width, height=image.height, selected_strategy=attempts[best].strategy, attempts=attempts,
        warnings=["OCR is an editable draft, not verified payment evidence.", "Recognition confidence is not the probability a field is correct.", "Choose payment outcome, account debit and regulatory facts independently. Nothing was saved.", "Only reliable EXIF orientation is applied; arbitrary rotation is not guessed."])

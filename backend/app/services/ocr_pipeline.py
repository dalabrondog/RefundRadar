from io import BytesIO
from time import perf_counter
from pathlib import Path
from tempfile import TemporaryDirectory
import warnings
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract
from app.models.ocr import OCRAttempt, OCRLine, OCRResult, ExtractedField
from app.services.ocr_parser import extract_fields
from app.services.errors import DomainError
from app.services.ocr_limits import MAX_BYTES, MAX_PIXELS, ALLOWED_FORMATS, webp_dimensions


def decode_webp(data):
    # OpenCV's still-image decoder releases its canvas on return. Pillow's
    # AnimDecoder otherwise retains a second full canvas for a single frame.
    import cv2
    import numpy as np
    try:
        pixels = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if pixels is None:
            raise ValueError("Invalid WebP")
        height, width = pixels.shape[:2]
        mode, raw = ("RGBA", "BGRA") if pixels.ndim == 3 and pixels.shape[2] == 4 else ("RGB", "BGR")
        image = Image.frombytes(mode, (width, height), pixels, "raw", raw)
        del pixels
        return image
    except cv2.error:
        raise ValueError("Invalid WebP") from None


def decode_image(data: bytes):
    if not data or len(data) > MAX_BYTES:
        raise DomainError("image_size", "Choose an image up to 4 MiB.", 413)
    try:
        dimensions = webp_dimensions(data)
        if dimensions and (max(dimensions) > 5000 or dimensions[0] * dimensions[1] > MAX_PIXELS):
            raise DomainError("image_dimensions", "Image exceeds 5000 pixels per edge or 12 megapixels.", 413)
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
                exif = source.info.get("exif") if format_name == "WEBP" else None
                source.verify()
            del source  # Release WebP's header-validation decoder before decode.
            source = decode_webp(data) if format_name == "WEBP" else Image.open(BytesIO(data))
            if format_name == "WEBP" and exif:
                source.info["exif"] = exif
            try:
                ImageOps.exif_transpose(source, in_place=True)
                if source.mode == "RGB":
                    return source, format_name  # Caller owns the loaded image.
                if "A" not in source.getbands() and "transparency" not in source.info:
                    return source.convert("RGB"), format_name
                background = Image.new("RGB", source.size, "white")
                # Alpha compositing is pixel-local: bound scratch to 128 rows,
                # preserving the full image and exact white-background pixels.
                for top in range(0, source.height, 128):
                    with source.crop((0, top, source.width, min(top + 128, source.height))) as tile:
                        with tile.convert("RGBA") as rgba:
                            with rgba.getchannel("A") as alpha:
                                background.paste(rgba, (0, top), alpha)
                return background, format_name
            finally:
                if source.mode != "RGB":
                    source.close()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise DomainError("invalid_image", "This file is corrupt or cannot be decoded as a supported screenshot.", 422) from error


def prepare(image, strategy):
    import cv2
    import numpy as np
    if strategy == "original":
        return image.convert("L")
    # Identical OpenCV grayscale conversion, without a full RGB numpy copy.
    gray = np.empty((image.height, image.width), dtype=np.uint8)
    for top in range(0, image.height, 128):
        with image.crop((0, top, image.width, min(top + 128, image.height))) as tile:
            cv2.cvtColor(np.asarray(tile), cv2.COLOR_RGB2GRAY, dst=gray[top:top + tile.height])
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


def prepare_passes(data: bytes, strategy: str, folder: Path):
    import cv2
    image, format_name = decode_image(data)
    width, height = image.size
    cv2.setNumThreads(1)
    strategies = ["original", "contrast"] if strategy == "auto" else [strategy]
    prepared_ms = {}
    try:
        for variant in strategies:
            begin = perf_counter()
            with prepare(image, variant) as prepared:
                prepared.save(folder / f"{variant}.png", format="PNG")
            prepared_ms[variant] = (perf_counter() - begin) * 1000
    finally:
        image.close()
    return {"width": width, "height": height, "format": format_name, "strategies": strategies, "prepared_ms": prepared_ms}


def recognize_passes(metadata, folder: Path, executable: str) -> OCRResult:
    start = perf_counter()
    pytesseract.pytesseract.tesseract_cmd = executable
    attempts, outputs = [], []
    for variant in metadata["strategies"]:
        begin = perf_counter()
        try:
            output = pytesseract.image_to_data(str(folder / f"{variant}.png"), lang="eng", config="--psm 6", output_type=pytesseract.Output.DICT, timeout=4)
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
        attempts.append(OCRAttempt(strategy=variant, mean_confidence=confidence, recognized_words=sum(len(line.text.split()) for line in lines), fields_found=found, duration_ms=round((perf_counter()-begin)*1000 + metadata["prepared_ms"][variant])))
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
        mean_confidence=attempts[best].mean_confidence, duration_ms=round((perf_counter()-start)*1000 + sum(metadata["prepared_ms"].values())),
        image_format=metadata["format"], width=metadata["width"], height=metadata["height"], selected_strategy=attempts[best].strategy, attempts=attempts,
        warnings=["OCR is an editable draft, not verified payment evidence.", "Recognition confidence is not the probability a field is correct.", "Choose payment outcome, account debit and regulatory facts independently. Nothing was saved.", "Only reliable EXIF orientation is applied; arbitrary rotation is not guessed."])


def process(data: bytes, strategy: str, executable: str) -> OCRResult:
    """Direct evaluation helper; HTTP uses separate short-lived worker phases."""
    with TemporaryDirectory(prefix="passes-") as folder:
        path = Path(folder)
        return recognize_passes(prepare_passes(data, strategy, path), path, executable)

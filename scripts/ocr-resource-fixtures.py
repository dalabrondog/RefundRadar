"""Build only synthetic max-size inputs; never accepts user screenshots."""
from pathlib import Path
from PIL import Image
import struct
import zlib


def maximum_images(root, output):
    output.mkdir(parents=True, exist_ok=True)
    sample = Image.open(root / "data/samples/ocr/failed-upi.png").convert("RGB")
    # Full 12 MP canvas, with the existing labelled fictional screenshot intact.
    files = []
    for name, mode, fmt in (("rgb", "RGB", "PNG"), ("rgba", "RGBA", "PNG"),
                            ("jpeg", "RGB", "JPEG"), ("webp", "RGB", "WEBP"),
                            ("palette", "P", "PNG"), ("wide", "RGB", "PNG"), ("tall", "RGB", "PNG")):
        path = output / (name + {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}[fmt])
        size = (5000, 2400) if name == "wide" else (2400, 5000) if name == "tall" else (4000, 3000)
        canvas = Image.new("RGBA" if mode == "RGBA" else "RGB", size, (255, 255, 255, 0) if mode == "RGBA" else "white")
        canvas.paste(sample, (100, 100))
        if mode == "P":
            converted = canvas.quantize(colors=256)
            canvas.close()
            canvas = converted
        canvas.save(path, format=fmt, **({"quality": 98} if fmt in {"JPEG", "WEBP"} else {}))
        canvas.close()
        assert path.stat().st_size < 4 * 1024 * 1024
        files.append(path)
    sample.close()
    # A valid unknown ancillary PNG chunk exercises the exact 4 MiB byte limit
    # without changing a single pixel or allocating a random 12 MP source.
    raw = files[0].read_bytes()
    size = 4 * 1024 * 1024 - len(raw) - 12
    kind = b"raNd"
    padding = bytes(size)
    chunk = struct.pack(">I", size) + kind + padding + struct.pack(">I", zlib.crc32(kind + padding) & 0xffffffff)
    maximum = output / "maximum-bytes.png"
    maximum.write_bytes(raw[:-12] + chunk + raw[-12:])
    assert maximum.stat().st_size == 4 * 1024 * 1024
    files.append(maximum)
    return files

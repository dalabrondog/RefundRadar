"""Lightweight upload limits; importing an HTTP router must not load OpenCV."""
MAX_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 12_000_000
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def webp_dimensions(data):
    """Bound a standard WebP canvas before Pillow constructs its AnimDecoder.

    Header-only guard, not a substitute for codec/content validation. Layouts:
    https://developers.google.com/speed/webp/docs/riff_container
    """
    if len(data) < 25 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    if chunk == b"VP8L" and data[20] == 0x2f:
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
    if chunk == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
        return int.from_bytes(data[26:28], "little") & 0x3fff, int.from_bytes(data[28:30], "little") & 0x3fff
    return None

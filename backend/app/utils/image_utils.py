"""
Image utility helpers — validation, preprocessing for OCR and perception.
Intentionally lightweight; heavy ML processing belongs in respective service modules.
Privacy: never logs raw image bytes or base64 strings.
"""
import base64
import binascii
import io
from typing import Optional

from PIL import Image, ImageEnhance, ImageOps

from app.utils.logging import get_logger

logger = get_logger(__name__)

# Maximum dimensions for preprocessing
MAX_WIDTH = 2048
MAX_HEIGHT = 2048


def decode_base64_image(b64_data: str) -> Optional[Image.Image]:
    """
    Decode a base64-encoded image string to a Pillow Image.
    Returns None if decoding fails; never raises for caller.
    """
    try:
        if "," in b64_data:
            b64_data = b64_data.split(",", 1)[1]
        raw = base64.b64decode(b64_data, validate=True)
        return Image.open(io.BytesIO(raw))
    except Exception as exc:
        logger.warning("decode_base64_image failed: %s", type(exc).__name__)
        return None


def decode_base64_bytes_safe(b64_data: str, max_bytes: int) -> tuple[bytes, Optional[str]]:
    """
    Safely decode base64 image string with an upper bound check BEFORE full allocation.
    Returns (raw_bytes, None) or (b'', error_message).
    """
    if not b64_data or not b64_data.strip():
        return b"", "Image payload is empty."

    payload = b64_data.strip()
    if "," in payload:
        header, payload = payload.split(",", 1)
        if not header.lower().startswith("data:image/"):
            return b"", "Invalid data URI media type; only image/* is accepted."

    # Base64 expands data by ~4/3; reject huge strings before decoding
    max_b64_len = int(max_bytes * 1.4) + 64
    if len(payload) > max_b64_len:
        return b"", f"Encoded image exceeds maximum allowed size of {max_bytes} bytes."

    try:
        raw = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        return b"", f"Malformed base64 image encoding: {exc}"

    if len(raw) > max_bytes:
        return b"", f"Image exceeds maximum allowed size of {max_bytes} bytes."

    return raw, None


def bytes_to_image(data: bytes) -> Optional[Image.Image]:
    """Convert raw bytes to a Pillow Image. Returns None on failure."""
    if not data:
        return None
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        return img
    except Exception as exc:
        logger.warning("bytes_to_image failed: %s", type(exc).__name__)
        return None


def preprocess_for_ocr(image: Image.Image) -> Image.Image:
    """
    Preprocessing for OCR:
    - Apply EXIF orientation if present.
    - Convert to grayscale ('L') for cleaner text segmentation.
    - Resize overly large images to stay within MAX_WIDTH x MAX_HEIGHT using LANCZOS.
    - Apply mild contrast enhancement (1.3x) without altering text shapes.
    Does NOT invent content — only normalises orientation, size, and contrast.
    """
    image = ImageOps.exif_transpose(image)

    if image.mode != "L":
        image = image.convert("L")

    w, h = image.size
    if w > MAX_WIDTH or h > MAX_HEIGHT:
        ratio = min(MAX_WIDTH / w, MAX_HEIGHT / h)
        new_size = (max(1, int(w * ratio)), max(1, int(h * ratio)))
        image = image.resize(new_size, Image.LANCZOS)
        logger.debug("Resized image from (%d,%d) to %s for OCR", w, h, new_size)

    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.3)
    return image


def image_to_bytes(image: Image.Image, fmt: str = "PNG") -> bytes:
    """Serialise a Pillow Image to bytes."""
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


def validate_image_bytes(
    data: bytes,
    max_size: int,
    allowed_types: list[str],
    declared_content_type: Optional[str] = None,
) -> tuple[bool, str]:
    """
    Validate uploaded image bytes for size, optional declared MIME type, and actual image integrity.
    Returns (is_valid, reason) — reason is empty string on success.
    """
    if not data:
        return False, "Image data is empty."

    if len(data) > max_size:
        return False, f"Image exceeds maximum allowed size of {max_size} bytes."

    if declared_content_type is not None:
        normalized_declared = declared_content_type.split(";")[0].strip().lower()
        if normalized_declared not in allowed_types:
            return (
                False,
                f"Uploaded content type '{normalized_declared}' is not allowed. "
                f"Permitted: {allowed_types}.",
            )

    try:
        img = Image.open(io.BytesIO(data))
        fmt = (img.format or "").upper()
        mime_map = {"JPEG": "image/jpeg", "JPG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
        mime = mime_map.get(fmt, f"image/{fmt.lower()}" if fmt else "unknown")
        if mime not in allowed_types:
            return False, f"Image type '{mime}' is not allowed. Permitted: {allowed_types}."
        img.verify()  # verify file integrity without keeping pixels in memory
    except Exception as exc:
        return False, f"Invalid or corrupt image: {exc}"

    return True, ""

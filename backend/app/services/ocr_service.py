"""
OCR Service — Phase 6.

Technology choice: pytesseract (Tesseract OCR engine).

Rationale:
  - Open-source, permissively licensed (Apache 2.0).
  - Multilingual support (100+ languages).
  - Fully offline execution — no user camera images are uploaded to third-party APIs.
  - Per-word confidence scores and reading-order indices (block_num, par_num, line_num, word_num)
    via `pytesseract.image_to_data(..., output_type=Output.DICT)`.
  - Low installation overhead inside Python (`pytesseract` pure-Python wrapper).

Limitations:
  - Requires the host OS Tesseract binary (`tesseract` / `tesseract.exe`).
  - Handwriting and heavily distorted curved labels have lower accuracy.

SAFETY RULES:
  - Never invents unreadable text.
  - Strictly distinguishes high-confidence `extracted_text` (>= 0.60),
    uncertain `low_confidence_text` (0.30..0.60), and discards noise (< 0.30).
  - Preserves reading order across blocks/lines.
  - Never conflates raw extracted text with interpreted text (`is_interpreted=False`).
"""
from __future__ import annotations

import asyncio
import time
from typing import Optional

from app.schemas.ocr import OCRResponse, OCRStatus, OCRWord
from app.utils.image_utils import bytes_to_image, preprocess_for_ocr
from app.utils.logging import get_logger

logger = get_logger(__name__)

HIGH_CONFIDENCE_THRESHOLD = 0.60
LOW_CONFIDENCE_THRESHOLD = 0.30


class OCRService:
    """
    OCR extraction service using Tesseract via pytesseract.
    Operates offline. Preserves reading order and per-word confidences.
    """

    def __init__(self, force_engine_available: Optional[bool] = None) -> None:
        self._engine_available = False
        self._engine_name = "unavailable"
        if force_engine_available is not None:
            self._engine_available = force_engine_available
            self._engine_name = "tesseract" if force_engine_available else "unavailable"
        else:
            self._check_engine()

    def _check_engine(self) -> None:
        try:
            import pytesseract  # type: ignore[import]
            pytesseract.get_tesseract_version()
            self._engine_available = True
            self._engine_name = "tesseract"
            logger.info("Tesseract OCR engine available.")
        except Exception as exc:
            logger.warning(
                "pytesseract / Tesseract binary not available: %s. "
                "OCR will return ENGINE_ERROR unless Tesseract is installed.",
                exc,
            )
            self._engine_available = False
            self._engine_name = "unavailable"

    @property
    def engine_name(self) -> str:
        return self._engine_name

    async def extract_text(
        self,
        image_bytes: bytes,
        user_id: str,
        request_id: str,
        language_hint: str = "en",
        timestamp: Optional[int] = None,
    ) -> OCRResponse:
        """
        Extract text from image bytes in reading order.
        Runs synchronous OCR in a worker thread so FastAPI event loop stays non-blocking.
        """
        ts = timestamp or int(time.time() * 1000)

        if not self._engine_available:
            return OCRResponse(
                request_id=request_id,
                user_id=user_id,
                status=OCRStatus.ENGINE_ERROR,
                processing_note=(
                    "Tesseract OCR engine binary is not installed on this machine. "
                    "Install Tesseract to enable live OCR."
                ),
                ocr_engine=self._engine_name,
                timestamp=ts,
            )

        image = bytes_to_image(image_bytes)
        if image is None:
            return OCRResponse(
                request_id=request_id,
                user_id=user_id,
                status=OCRStatus.UNREADABLE,
                processing_note="Could not decode the provided image for OCR.",
                ocr_engine=self._engine_name,
                timestamp=ts,
            )

        processed = preprocess_for_ocr(image)

        try:
            import pytesseract  # type: ignore[import]
            from pytesseract import Output  # type: ignore[import]

            lang = _bcp47_to_tesseract(language_hint)
            data = await asyncio.to_thread(
                pytesseract.image_to_data,
                processed,
                lang=lang,
                output_type=Output.DICT,
                config="--psm 3",
            )
        except Exception as exc:
            logger.error("Tesseract processing error: %s", exc, exc_info=True)
            return OCRResponse(
                request_id=request_id,
                user_id=user_id,
                status=OCRStatus.ENGINE_ERROR,
                processing_note=(
                    f"OCR engine error: {type(exc).__name__}. "
                    "Please try again or move the camera closer to the text."
                ),
                ocr_engine=self._engine_name,
                timestamp=ts,
            )

        return self._parse_tesseract_data(
            data=data,
            user_id=user_id,
            request_id=request_id,
            timestamp=ts,
        )

    def _parse_tesseract_data(
        self,
        data: dict,
        user_id: str,
        request_id: str,
        timestamp: int,
    ) -> OCRResponse:
        """Parse Tesseract Output.DICT while preserving reading order across blocks/lines."""
        texts = data.get("text", [])
        confs = data.get("conf", [])
        blocks = data.get("block_num", [0] * len(texts))
        pars = data.get("par_num", [0] * len(texts))
        lines = data.get("line_num", [0] * len(texts))

        items: list[tuple[int, int, int, int, str, float]] = []
        for idx, raw_text in enumerate(texts):
            word_str = str(raw_text).strip()
            if not word_str:
                continue
            try:
                raw_conf = float(confs[idx])
            except (TypeError, ValueError):
                continue
            if raw_conf < 0:
                continue
            conf = max(0.0, min(1.0, raw_conf / 100.0))
            items.append((
                int(blocks[idx]) if idx < len(blocks) else 0,
                int(pars[idx]) if idx < len(pars) else 0,
                int(lines[idx]) if idx < len(lines) else 0,
                idx,
                word_str,
                conf,
            ))

        # Preserve natural reading order: block -> paragraph -> line -> token index
        items.sort(key=lambda t: (t[0], t[1], t[2], t[3]))

        words: list[OCRWord] = []
        high_conf_lines: dict[tuple[int, int, int], list[str]] = {}
        low_conf_lines: dict[tuple[int, int, int], list[str]] = {}

        for blk, par, ln, _idx, word_str, conf in items:
            if conf < LOW_CONFIDENCE_THRESHOLD:
                continue
            words.append(OCRWord(text=word_str, confidence=conf, line_num=ln, block_num=blk))
            key = (blk, par, ln)
            if conf >= HIGH_CONFIDENCE_THRESHOLD:
                high_conf_lines.setdefault(key, []).append(word_str)
            else:
                low_conf_lines.setdefault(key, []).append(word_str)

        if not words:
            return OCRResponse(
                request_id=request_id,
                user_id=user_id,
                status=OCRStatus.NO_TEXT,
                processing_note=(
                    "No readable text was detected in the image. "
                    "Try moving the camera closer or improving lighting."
                ),
                ocr_engine=self._engine_name,
                words=[],
                timestamp=timestamp,
            )

        extracted_text = (
            "\n".join(" ".join(ws) for ws in high_conf_lines.values())
            if high_conf_lines
            else None
        )
        low_confidence_text = (
            "\n".join(" ".join(ws) for ws in low_conf_lines.values())
            if low_conf_lines
            else None
        )
        avg_conf = sum(w.confidence for w in words) / len(words)

        status = OCRStatus.SUCCESS
        note: Optional[str] = None
        if extracted_text is None and low_confidence_text:
            status = OCRStatus.LOW_CONFIDENCE
            note = (
                "The text is unclear and confidence is low. Please move the camera closer "
                "or improve lighting. Uncertain text is shown separately."
            )
        elif extracted_text and low_confidence_text:
            note = "Additional uncertain text was detected below the confirmation threshold."

        return OCRResponse(
            request_id=request_id,
            user_id=user_id,
            status=status,
            extracted_text=extracted_text,
            low_confidence_text=low_confidence_text,
            interpreted_text=None,
            is_interpreted=False,
            text_order_preserved=True,
            words=words,
            overall_confidence=round(avg_conf, 4),
            ocr_engine=self._engine_name,
            processing_note=note,
            timestamp=timestamp,
        )


def _bcp47_to_tesseract(lang: str) -> str:
    """Convert BCP-47 language code to Tesseract language string."""
    mapping = {
        "en": "eng",
        "fr": "fra",
        "de": "deu",
        "es": "spa",
        "it": "ita",
        "pt": "por",
        "zh": "chi_sim",
        "ja": "jpn",
        "ko": "kor",
        "ar": "ara",
        "hi": "hin",
    }
    return mapping.get(lang.lower(), "eng")


# Module-level singleton
ocr_service = OCRService()

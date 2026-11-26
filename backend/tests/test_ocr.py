"""
Tests — OCR Service and Endpoints (Phase 6, Phase 12).
Covers Categories I, J, R.
Mocks pytesseract.image_to_data when OS Tesseract binary is unavailable so
confidence separation, reading order, and failure cases are thoroughly tested.
"""
import sys
import types
import httpx

from app.schemas.ocr import OCRResponse, OCRStatus
from app.services.ocr_service import OCRService, ocr_service


class TestOCRServiceUnit:

    async def test_invalid_image_bytes_returns_unreadable_or_engine_error(self):
        """Category J: Corrupt image bytes never crash or invent text."""
        svc = OCRService(force_engine_available=True)
        result = await svc.extract_text(
            image_bytes=b"NOT_AN_IMAGE",
            user_id="u1",
            request_id="req-1",
            timestamp=1000,
        )
        assert result.status == OCRStatus.UNREADABLE
        assert result.extracted_text is None

    async def test_missing_engine_returns_engine_error_no_fabrication(self, text_image_bytes):
        """Category J: Missing Tesseract binary returns ENGINE_ERROR with extracted_text=None."""
        svc = OCRService(force_engine_available=False)
        result = await svc.extract_text(
            image_bytes=text_image_bytes,
            user_id="u1",
            request_id="req-2",
            timestamp=1000,
        )
        assert result.status == OCRStatus.ENGINE_ERROR
        assert result.extracted_text is None

    async def test_mocked_tesseract_preserves_order_and_splits_confidence(self, monkeypatch, text_image_bytes):
        """
        Category I [MOCKED TESSERACT]:
        Verifies reading-order sorting (block -> par -> line), high-conf extracted_text (>=0.60),
        uncertain low_confidence_text (0.30..0.60), noise filtering (<0.30), and is_interpreted=False.
        """
        fake_pytesseract = types.ModuleType("pytesseract")
        fake_pytesseract.Output = types.SimpleNamespace(DICT="dict")
        fake_pytesseract.get_tesseract_version = lambda: "5.3.0"

        def fake_image_to_data(img, lang="eng", output_type=None, config=""):
            return {
                # Deliberately out of order to verify block/par/line sorting
                "text": ["101", "EXIT", "blurry", "noise", "ROOM"],
                "conf": [92, 95, 45, 15, 88],
                "block_num": [1, 1, 2, 2, 1],
                "par_num": [1, 1, 1, 1, 1],
                "line_num": [2, 1, 1, 1, 2],
            }

        fake_pytesseract.image_to_data = fake_image_to_data
        monkeypatch.setitem(sys.modules, "pytesseract", fake_pytesseract)

        svc = OCRService(force_engine_available=True)
        res = await svc.extract_text(
            image_bytes=text_image_bytes,
            user_id="u1",
            request_id="req-order",
            language_hint="en",
            timestamp=2000,
        )
        assert res.status == OCRStatus.SUCCESS
        assert res.extracted_text == "EXIT\n101 ROOM"
        assert res.low_confidence_text == "blurry"
        assert "noise" not in (res.extracted_text or "") and "noise" not in (res.low_confidence_text or "")
        assert res.is_interpreted is False
        assert res.text_order_preserved is True

    async def test_mocked_tesseract_only_low_confidence(self, monkeypatch, text_image_bytes):
        """Category I [MOCKED TESSERACT]: Low-confidence words only -> status=LOW_CONFIDENCE."""
        fake_pytesseract = types.ModuleType("pytesseract")
        fake_pytesseract.Output = types.SimpleNamespace(DICT="dict")
        fake_pytesseract.image_to_data = lambda img, **kw: {
            "text": ["DANGER", "SIGN"],
            "conf": [42, 48],
            "block_num": [1, 1],
            "par_num": [1, 1],
            "line_num": [1, 1],
        }
        monkeypatch.setitem(sys.modules, "pytesseract", fake_pytesseract)

        svc = OCRService(force_engine_available=True)
        res = await svc.extract_text(
            image_bytes=text_image_bytes,
            user_id="u1",
            request_id="req-low",
            timestamp=2000,
        )
        assert res.status == OCRStatus.LOW_CONFIDENCE
        assert res.extracted_text is None
        assert res.low_confidence_text == "DANGER SIGN"
        assert "move the camera closer" in (res.processing_note or "").lower()

    async def test_mocked_tesseract_empty_result(self, monkeypatch, valid_image_bytes):
        """Category J [MOCKED TESSERACT]: Empty OCR result returns NO_TEXT."""
        fake_pytesseract = types.ModuleType("pytesseract")
        fake_pytesseract.Output = types.SimpleNamespace(DICT="dict")
        fake_pytesseract.image_to_data = lambda img, **kw: {
            "text": ["", "   "],
            "conf": [-1, -1],
            "block_num": [1, 1],
            "par_num": [1, 1],
            "line_num": [1, 1],
        }
        monkeypatch.setitem(sys.modules, "pytesseract", fake_pytesseract)

        svc = OCRService(force_engine_available=True)
        res = await svc.extract_text(
            image_bytes=valid_image_bytes,
            user_id="u1",
            request_id="req-empty",
            timestamp=2000,
        )
        assert res.status == OCRStatus.NO_TEXT
        assert res.extracted_text is None


class TestOCREndpoints:

    async def test_ocr_read_endpoint(self, client: httpx.AsyncClient, valid_ocr_payload):
        resp = await client.post("/api/v1/ocr/read", json=valid_ocr_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in [s.value for s in OCRStatus]
        assert data["is_interpreted"] is False

    async def test_ocr_upload_valid_image(self, client: httpx.AsyncClient, text_image_bytes, now_ms):
        """Category R: Multipart OCR upload accepts valid PNG."""
        resp = await client.post(
            "/api/v1/ocr/upload",
            data={"user_id": "u1", "language_hint": "en", "timestamp": str(now_ms)},
            files={"file": ("sign.png", text_image_bytes, "image/png")},
        )
        assert resp.status_code == 200

    async def test_ocr_upload_rejects_corrupt_image(self, client: httpx.AsyncClient, now_ms):
        """Category R: Multipart OCR upload rejects corrupt bytes claiming image/png."""
        resp = await client.post(
            "/api/v1/ocr/upload",
            data={"user_id": "u1", "timestamp": str(now_ms)},
            files={"file": ("fake.png", b"not actually a png", "image/png")},
        )
        assert resp.status_code == 400

    async def test_ocr_upload_rejects_oversized_file(self, client: httpx.AsyncClient, now_ms, monkeypatch):
        """Category R: Rejects files larger than MAX_IMAGE_SIZE_BYTES with HTTP 413."""
        from app import config
        monkeypatch.setattr(config.settings, "MAX_IMAGE_SIZE_BYTES", 50)
        resp = await client.post(
            "/api/v1/ocr/upload",
            data={"user_id": "u1", "timestamp": str(now_ms)},
            files={"file": ("big.png", b"X" * 100, "image/png")},
        )
        assert resp.status_code == 413

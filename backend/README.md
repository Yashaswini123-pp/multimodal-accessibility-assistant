# Multimodal Accessibility Assistant — Backend

> **Member 4:** Backend & AI Orchestration Developer  
> **Branch:** `feature/backend`  
> **Working directory:** `backend/`

---

## 1. Backend Purpose

This backend is the central orchestration and safety verification server for the **Low-Latency, Hallucination-Safe Edge-Cloud Multimodal Web Assistant with Episodic Spatial Memory and Acoustic Aiming Guidance for Visually Impaired Autonomy**.

Core responsibilities:
- Validate incoming frontend requests and image uploads safely
- Coordinate Edge AI perception (Member 2) and Spatial Memory (Member 3) through clean adapters
- Run offline OCR text extraction with strict confidence separation
- Perform grounded AI reasoning strictly constrained to verified evidence
- Detect hallucinations, unsupported distances/navigation instructions, false memory certainty, and cross-module contradictions
- Preserve user-level memory isolation and avoid leaking secrets or raw images

---

## 2. Overall Architecture

```
Frontend (React 19 PWA, port 3000 / 5173)
         │  CORS-restricted REST/JSON & Multipart Upload
         ▼
FastAPI Core (backend/app/main.py, port 8000)
  ├── Request ID & Privacy-Safe Logging Middleware
  ├── Standardized Error Handlers (JSON, zero stack traces)
  │
  ├── Orchestration Service (app/services/orchestration.py)
  │     ├── Concurrent module calls (asyncio.gather)
  │     ├── Per-module timeouts & partial-success preservation
  │     │
  │     ├── EdgeAIAdapter        (Member 2 Interface + Test Double)
  │     ├── SpatialMemoryAdapter (Member 3 Interface + Ephemeral User-Isolated Test Double)
  │     ├── OCRService           (Tesseract via pytesseract, offline)
  │     └── ReasoningService     (Offline / Gemini / OpenAI configurable)
  │
  └── Hallucination & Response Safety Layer (app/safety/)
        ├── EvidenceChecker      (Distance, Navigation, Memory, OCR, Contradiction rules)
        ├── Uncertainty Vocab    (Honest confidence/age/depth phrasing)
        └── SafetyRules          (Thresholds and policy constants)
```

---

## 3. Folder Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI app, lifespan, CORS, middleware, error handlers
│   ├── config.py                    # Pydantic settings loaded from .env
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py            # GET /, GET /health
│   │       ├── perception.py        # POST /api/v1/perception, /upload
│   │       ├── memory.py            # All 8 spatial memory operations + /sync
│   │       ├── ocr.py               # POST /api/v1/ocr/read, /upload
│   │       ├── reasoning.py         # POST /api/v1/reasoning/answer, /vlm
│   │       ├── orchestration.py     # POST /api/v1/assist
│   │       └── telemetry.py         # POST /api/v1/telemetry/report
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── perception.py            # BoundingBox, DetectionResult, HazardAnalysisItem, RelativeDepth
│   │   ├── memory.py                # SpatialNode, LocationSource, Observations, Search/Update/Delete/Clear
│   │   ├── ocr.py                   # OCRRequest, OCRResponse, OCRWord, OCRStatus
│   │   ├── reasoning.py             # EvidenceBundle, ReasoningClaim, AssistRequest/Response
│   │   ├── responses.py             # HealthStatus, ErrorResponse, APIResponse
│   │   └── telemetry.py             # TelemetryMetrics, TelemetryAck
│   ├── services/
│   │   ├── __init__.py
│   │   ├── orchestration.py         # Async coordinator with timeouts & partial success
│   │   ├── ocr_service.py           # Tesseract OCR with reading-order & confidence separation
│   │   ├── reasoning_service.py     # Grounded reasoning context builder & provider wrapper
│   │   └── response_validator.py    # Response safety wrapper
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── edge_ai_adapter.py       # EdgeAIAdapter + IEdgeAIModule + _TestDoubleEdgeAI
│   │   ├── spatial_memory_adapter.py # SpatialMemoryAdapter + ISpatialMemoryModule + _TestDoubleSpatialMemory
│   │   └── ai_provider.py           # OfflineStructuredProvider, GeminiProvider, OpenAIProvider
│   ├── safety/
│   │   ├── __init__.py
│   │   ├── evidence_checker.py      # 6-rule EvidenceChecker + contradiction detection
│   │   ├── uncertainty.py           # Natural-language uncertainty vocabulary
│   │   └── safety_rules.py          # Threshold constants
│   └── utils/
│       ├── __init__.py
│       ├── logging.py               # UTC structured logger
│       └── image_utils.py           # Safe base64 decode, Pillow validation, OCR preprocessing
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # AsyncClient + sample image fixtures + test-double reset
│   ├── test_health.py               # Startup, health, CORS, OpenAPI, error masking
│   ├── test_schemas.py              # Pydantic validation rules
│   ├── test_perception.py           # Edge AI adapter (live mock, failures, model load error) & uploads
│   ├── test_memory.py               # All 8 memory ops, staleness, ambiguity, user isolation
│   ├── test_ocr.py                  # OCR reading order, confidence split, failures, file uploads
│   ├── test_reasoning_safety.py     # Grounded reasoning, safety checker, contradictions, fallbacks
│   └── test_orchestration.py        # Partial success, timeouts, frontend contract compatibility
├── demo_backend.py                  # Runnable end-to-end backend HTTP demonstration
├── API_CONTRACT_PROPOSED.md         # Proposed API contract & examples
├── pytest.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 4. Technologies Used

- **Python 3.11+** (tested on Python 3.15.2)
- **FastAPI 0.165+** & **Pydantic v2** (typed validation, OpenAPI generation)
- **Uvicorn** (ASGI server)
- **Pillow** (safe image verification, EXIF normalization, grayscale & contrast OCR preprocessing)
- **pytesseract** (Apache 2.0, offline Tesseract wrapper with reading-order & per-word confidences)
- **httpx** (async HTTP client for optional cloud VLM and ASGI tests)
- **pytest + pytest-asyncio** (unit & integration tests)

---

## 5. Installation Instructions

1. Install Python 3.11+ and (for live OCR) the host Tesseract OCR binary:
   - Windows: https://github.com/UB-Mannheim/tesseract/wiki
   - Linux: `sudo apt-get install tesseract-ocr`
   - macOS: `brew install tesseract`
2. Install Python packages:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

---

## 6. Environment Variable Setup

```bash
cp .env.example .env
```

Never commit `.env` or real API keys. Set `AI_PROVIDER_TYPE=offline` (default) for local grounded responses, or configure `gemini` / `openai` with `AI_PROVIDER_API_KEY`.

---

## 7. Server Startup Instructions

From `backend/`:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
(Or `python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` on Windows if Scripts isn't on PATH.)

Interactive API documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 8 & 9. API Endpoints & Request/Response Examples

See [`API_CONTRACT_PROPOSED.md`](./API_CONTRACT_PROPOSED.md) for the complete specification and all 7 request/response examples (health check, perception, memory search, OCR, grounded reasoning, validation failure, partial module failure).

---

## 10. Edge AI Integration (Member 2)

- **Status:** **Test Double Active (`standby`)** — Member 2 has not yet committed `edge-ai/`.
- `EdgeAIAdapter` attempts to import `edge_ai.inference.PerceptionEngine`, catches `ImportError` (falls back to `_TestDoubleEdgeAI`) and model-loading `Exception`s (sets status `error` without crashing).
- Preserves object labels, confidences, bounding boxes, timestamps, image-quality warnings, relative depth uncertainty, and structured hazard analysis. Never fabricates detections.

---

## 11. Spatial Memory Integration (Member 3)

- **Status:** **Test Double Active (`standby`)** — Member 3 has not yet committed `spatial-memory/`.
- `SpatialMemoryAdapter` attempts to import `spatial_memory.store.SpatialMemoryStore`; if absent, uses `_TestDoubleSpatialMemory` (ephemeral in-memory, strictly isolated by `user_id`).
- Supports all 8 operations: anchor, record observation (without falsely promoting generic objects to confirmed personal items), search (ambiguity, unknown location, >24h staleness), last-seen, history, update, delete, and confirmed user memory clear.

---

## 12. OCR Implementation

- **Engine:** Tesseract via `pytesseract` (Apache 2.0, offline, 100+ languages, per-word confidences).
- Preserves reading order (`block_num`, `par_num`, `line_num`).
- Separates confirmed `extracted_text` (>= 0.60 confidence) from uncertain `low_confidence_text` (0.30–0.60), discards noise (< 0.30), and separates raw OCR text from `interpreted_text` (`is_interpreted=False`).
- Returns explicit `engine_error`, `unreadable`, `no_text`, or `low_confidence` without inventing text.

---

## 13. Grounded Reasoning

- Builds an evidence summary from verified detections, image quality warnings, hazard flags, OCR results, spatial memory records, and user context.
- Supports `OfflineStructuredProvider` (default), `GeminiProvider`, and `OpenAIProvider` with network/timeout/rate-limit error handling and automatic fallback to grounded evidence summaries.
- Only structured text context (never raw images or `user_id`) is sent when an external provider is configured.

---

## 14. Response-Safety Validation

`EvidenceChecker` enforces 6 rules:
1. Rejects exact/metric physical distance claims when depth data is absent.
2. Rejects unverified navigation instructions (`"blocking your path"`, `"turn left"`, etc.).
3. Rejects false current-state memory claims (`"is currently there"` without live perception confirmation).
4. Rejects hazard/danger claims lacking `hazard_flags`.
5. Rejects confirmed OCR claims when OCR confidence is low or missing.
6. Detects contradictions (e.g., claiming no objects visible when detections exist, invented object labels, conflicting memory rooms).

**Known validator limitations:** Heuristic/regex checks reduce hallucination risk on common failure modes, but cannot guarantee 100% prevention against arbitrary free-form LLM paraphrasing or complex 3D geometric blocking reasoning without calibrated 3D depth maps.

---

## 15. Privacy & Security Limitations

- Enforces user-level memory isolation across all read/update/delete/clear paths.
- Limits upload size (`MAX_IMAGE_SIZE_BYTES=10MB`), checks MIME headers + Pillow image integrity, masks stack traces on 500 errors, and never logs raw images or API keys.
- **Prototype identity limitation:** Authentication (JWT/OAuth) is not yet implemented; `user_id` is currently trusted from request payloads and MUST be replaced with verified session/JWT identity before production deployment.

---

## 16 & 17. Testing & Demonstration Instructions

Run full pytest suite:
```bash
cd backend
python -m pytest tests/ -v
```

Run the live HTTP backend demonstration:
```bash
cd backend
python demo_backend.py
```

---

## 18 & 19. Performance Limitations & Remaining Integration Tasks

- Sync OCR/Edge inference runs via `asyncio.to_thread` to avoid blocking FastAPI's event loop, though CPU-bound OCR still depends on host CPU speed.
- **Remaining tasks:**
  - Integrate Member 2's real `edge_ai` package once committed.
  - Integrate Member 3's real `spatial_memory` package once committed.
  - Install host Tesseract binary on deployment machine for live OCR.
  - Finalize and move `API_CONTRACT_PROPOSED.md` to `shared/API_CONTRACT.md` with team leader sign-off.
  - Add JWT authentication and rate-limiting middleware before production release.

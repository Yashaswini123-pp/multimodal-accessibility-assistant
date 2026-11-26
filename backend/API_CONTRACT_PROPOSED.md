# Proposed Shared API Contract
# Multimodal Accessibility Assistant
# Member 4 — Backend (`feature/backend`)

> **Status:** Proposed by Member 4 (Backend).  
> **Note:** No `shared/API_CONTRACT.md` existed in the repository on any branch. Member 4 must not silently create/modify shared files outside `backend/`, so this document is proposed inside `backend/API_CONTRACT_PROPOSED.md` for team leader approval before moving to `shared/API_CONTRACT.md`.

---

## Base URL & Conventions

- **Backend Dev URL:** `http://localhost:8000`
- **Frontend Dev Origins (CORS):** `http://localhost:3000`, `http://localhost:5173`
- **Content Types:** `application/json` (and `multipart/form-data` for `/upload` routes)
- **Timestamps:** Epoch milliseconds (integer > 0)
- **Confidences:** Float `[0.0, 1.0]`
- **Bounding Boxes:** Normalised `[0.0, 1.0]` (`xMin < xMax`, `yMin < yMax`)
- **Test Doubles:** Standby modules explicitly flag `"standby"` and include explanatory `*_note` fields.
- **No Fabrication:** Backend never invents detections, text, locations, or exact metric distances.

---

## Endpoint Summary

| Method | Path | Module Dependency | Purpose |
|--------|------|-------------------|---------|
| `GET` | `/` | Core | Service info & doc links |
| `GET` | `/health` | All Adapters | Health & standby/live module statuses |
| `POST` | `/api/v1/perception` | Edge AI Adapter | Base64 frame object detection, quality, hazards |
| `POST` | `/api/v1/perception/upload` | Edge AI Adapter | Multipart file upload perception (validated) |
| `POST` | `/api/v1/memory/anchor` | Spatial Memory Adapter | Register personal item |
| `POST` | `/api/v1/memory/observations` | Spatial Memory Adapter | Record observation (preserves personal vs generic distinction) |
| `POST` | `/api/v1/memory/search` | Spatial Memory Adapter | Search user-scoped spatial memory |
| `GET` | `/api/v1/memory/items/{item_label}/last-seen` | Spatial Memory Adapter | Retrieve last-seen sighting |
| `GET` | `/api/v1/memory/history` | Spatial Memory Adapter | Retrieve observation history |
| `GET` | `/api/v1/memory/nodes` | Spatial Memory Adapter | List user's spatial nodes |
| `PATCH` | `/api/v1/memory/nodes/{node_id}` | Spatial Memory Adapter | Update user-owned memory node |
| `DELETE` | `/api/v1/memory/nodes/{node_id}` | Spatial Memory Adapter | Delete user-owned memory node |
| `POST` | `/api/v1/memory/clear` | Spatial Memory Adapter | Clear user memory (`confirm_clear=true` required) |
| `POST` | `/api/v1/memory/sync` | Spatial Memory Adapter | Sync frontend `SpatialNode[]` batch |
| `POST` | `/api/v1/ocr/read` | OCR Service (Tesseract) | Base64 image text extraction |
| `POST` | `/api/v1/ocr/upload` | OCR Service (Tesseract) | Multipart image upload OCR (validated) |
| `POST` | `/api/v1/reasoning/answer` | Reasoning + Safety | Grounded reasoning over `EvidenceBundle` |
| `POST` | `/api/v1/reasoning/vlm` | Orchestrator | Frontend `IBackendAdapter.queryCloudVLM` adapter |
| `POST` | `/api/v1/assist` | Orchestrator (All) | Unified perception + OCR + memory + reasoning + safety |
| `POST` | `/api/v1/telemetry/report` | Telemetry | Frontend `IBackendAdapter.reportTelemetry` ingestion |

---

## Frontend `IBackendAdapter` Mapping

| Frontend Method (`frontend/src/types/adapters.ts`) | Backend Endpoint |
|----------------------------------------------------|-----------------|
| `connect()` | `GET /health` |
| `queryCloudVLM(prompt, frameBase64?)` | `POST /api/v1/reasoning/vlm` |
| `syncSpatialMemory(nodes)` | `POST /api/v1/memory/sync` |
| `reportTelemetry(metrics)` | `POST /api/v1/telemetry/report` |

---

## Required Phase 11 Examples

### 1. Health Check (`GET /health`)
**Response (`200 OK`):**
```json
{
  "status": "ok",
  "version": "0.1.0",
  "environment": "development",
  "edge_ai_adapter": "standby",
  "spatial_memory_adapter": "standby",
  "ocr_engine": "unavailable",
  "reasoning_provider": "OfflineStructuredProvider"
}
```
**Possible Errors:** `500 INTERNAL_ERROR`

### 2. Perception Request (`POST /api/v1/perception`)
**Dependencies:** Edge AI Adapter (Member 2 or Test Double)
**Request:**
```json
{
  "user_id": "user-001",
  "image_base64": "<base64-encoded-png>",
  "timestamp": 1764144000000,
  "enable_depth": false,
  "confidence_threshold": 0.45
}
```
**Response (`200 OK` — Standby Test Double):**
```json
{
  "request_id": "7f3f9a1c-...",
  "user_id": "user-001",
  "detections": [],
  "image_quality_warnings": [],
  "hazard_flags": [],
  "hazard_analysis": [],
  "depth_available": false,
  "edge_ai_status": "standby",
  "edge_ai_note": "⚠ TEST DOUBLE ACTIVE: Edge AI module (Member 2) is not installed. This adapter returns no detections. No real perception is running.",
  "inference_latency_ms": 0.0,
  "timestamp": 1764144000010
}
```
**Possible Errors:** `422 VALIDATION_ERROR`, `413 CONTENT_TOO_LARGE` (`/upload`), `415 UNSUPPORTED_MEDIA_TYPE` (`/upload`)

### 3. Memory Search (`POST /api/v1/memory/search`)
**Dependencies:** Spatial Memory Adapter (Member 3 or Ephemeral Test Double)
**Request:**
```json
{
  "user_id": "user-001",
  "item_label": "bag",
  "target_room": "hallway",
  "max_results": 5,
  "timestamp": 1764144000000
}
```
**Response (`200 OK`):**
```json
{
  "request_id": "2c8d1b4e-...",
  "user_id": "user-001",
  "item_label": "bag",
  "results": [
    {
      "node": {
        "id": "9a01...",
        "label": "bag",
        "roomName": "hallway",
        "position": { "x": 1.5, "y": 0.4, "z": 0.0 },
        "confidence": 0.9,
        "detectionConfidence": null,
        "locationConfidence": 0.9,
        "locationSource": "user_confirmed",
        "lastObservedTimestamp": 1764050400000,
        "tags": ["personal"]
      },
      "match_confidence": 0.9,
      "detection_confidence": null,
      "location_confidence": 0.9,
      "location_source": "user_confirmed",
      "location_unknown": false,
      "staleness_note": "This observation is approximately 26 hours old and may no longer reflect the current location."
    }
  ],
  "ambiguous_matches": false,
  "ambiguity_note": null,
  "spatial_memory_status": "standby",
  "spatial_memory_note": "⚠ TEST DOUBLE ACTIVE (ephemeral in-memory only): Spatial Memory module (Member 3) is not installed. No persistent spatial memory database is active.",
  "timestamp": 1764144000020
}
```

### 4. OCR Request (`POST /api/v1/ocr/read`)
**Dependencies:** `pytesseract` + Host Tesseract Binary
**Request:**
```json
{
  "user_id": "user-001",
  "image_base64": "<base64-encoded-png>",
  "language_hint": "en",
  "timestamp": 1764144000000
}
```
**Response (`200 OK` — Tesseract Ready):**
```json
{
  "request_id": "e104...",
  "user_id": "user-001",
  "status": "success",
  "extracted_text": "EXIT\nROOM 101",
  "low_confidence_text": null,
  "interpreted_text": null,
  "is_interpreted": false,
  "text_order_preserved": true,
  "words": [
    { "text": "EXIT", "confidence": 0.95, "line_num": 1, "block_num": 1 },
    { "text": "ROOM", "confidence": 0.91, "line_num": 2, "block_num": 1 },
    { "text": "101", "confidence": 0.92, "line_num": 2, "block_num": 1 }
  ],
  "overall_confidence": 0.9267,
  "ocr_engine": "tesseract",
  "processing_note": null,
  "timestamp": 1764144000030
}
```
**Possible Errors / Failure States:** `status: "engine_error"` (missing binary), `status: "unreadable"` (corrupt image), `status: "no_text"`, `status: "low_confidence"`

### 5. Grounded Reasoning (`POST /api/v1/reasoning/answer`)
**Dependencies:** Reasoning Service + AI Provider + Evidence Checker
**Request:**
```json
{
  "user_id": "user-001",
  "question": "What objects are visible?",
  "evidence": {
    "detections": [
      {
        "id": "det-1",
        "label": "chair",
        "confidence": 0.89,
        "boundingBox": { "xMin": 0.2, "yMin": 0.3, "xMax": 0.6, "yMax": 0.85 },
        "relativeDepth": "near",
        "safetyStatus": "VERIFIED",
        "timestamp": 1764144000000
      }
    ],
    "image_quality_warnings": [],
    "hazard_flags": [],
    "memory_results": []
  },
  "timestamp": 1764144000000
}
```
**Response (`200 OK`):**
```json
{
  "request_id": "4c10...",
  "user_id": "user-001",
  "answer": "Direct observations from camera perception:\n- 'chair' is visible in the image with moderate confidence, at an unknown distance (appears relatively near).",
  "claims": [
    {
      "claim": "'chair' is visible in the image.",
      "support_level": "grounded",
      "evidence_sources": ["edge_ai:detection:chair:0.89"]
    }
  ],
  "rejected_claims": [],
  "contradictions": [],
  "evidence_sources": ["edge_ai:detection:chair:0.89"],
  "uncertainty_note": "OCR evidence was not provided for this request. No spatial memory records matched this query.",
  "reasoning_provider": "OfflineStructuredProvider",
  "safety_validation_status": "passed",
  "timestamp": 1764144000040
}
```

### 6. Validation Failure (`422 Unprocessable Content`)
**Request (`POST /api/v1/perception`):**
```json
{ "user_id": "   ", "image_base64": "short", "timestamp": -10 }
```
**Response (`422`):**
```json
{
  "request_id": "c7b8...",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed. Check the request schema.",
    "details": [
      { "loc": ["body", "user_id"], "msg": "Value error, Identifier must not be empty or whitespace.", "type": "value_error" },
      { "loc": ["body", "image_base64"], "msg": "String should have at least 10 characters", "type": "string_too_short" },
      { "loc": ["body", "timestamp"], "msg": "Input should be greater than 0", "type": "greater_than" }
    ]
  },
  "timestamp": 1764144000050
}
```

### 7. Partial Module Failure (`POST /api/v1/assist`)
When OCR fails (`engine_error` because Tesseract binary is absent) while Perception and Spatial Memory succeed (or run in standby):
**Response (`200 OK`, `overall_status: "partial_success"`):**
```json
{
  "request_id": "a1b2...",
  "user_id": "user-001",
  "overall_status": "partial_success",
  "perception": { "edge_ai_status": "standby", "detections": [] },
  "ocr": { "status": "engine_error", "extracted_text": null, "processing_note": "Tesseract OCR engine binary is not installed on this machine." },
  "memory": { "spatial_memory_status": "standby", "results": [] },
  "reasoning": { "safety_validation_status": "passed", "uncertainty_note": "OCR could not run (...)." },
  "module_statuses": [
    { "module": "edge_ai", "status": "standby", "error": null, "latency_ms": 1.2 },
    { "module": "ocr", "status": "error", "error": "Tesseract OCR engine binary is not installed...", "latency_ms": 0.9 },
    { "module": "spatial_memory", "status": "standby", "error": null, "latency_ms": 0.4 },
    { "module": "reasoning", "status": "ok", "error": null, "latency_ms": 0.8 }
  ],
  "timestamp": 1764144000060
}
```

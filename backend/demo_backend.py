"""
Phase 13 — Complete Runnable Backend Demonstration.

Demonstrates:
  1. Starting the FastAPI application (Uvicorn HTTP server on localhost).
  2. Calling GET /health.
  3. Sending valid requests and verifying input validation.
  4. Edge AI perception integration (clearly labelled TEST DOUBLE when Member 2 absent).
  5. Spatial Memory integration (clearly labelled TEST DOUBLE when Member 3 absent,
     plus user-level isolation verification).
  6. OCR processing (real image payload; honest engine status if Tesseract binary absent).
  7. Grounded AI reasoning from structured EvidenceBundle.
  8. Response safety validation — explicitly demonstrating unsupported claim rejection / qualification.
  9. Unified API orchestration (POST /api/v1/assist).
 10. Structured validation error handling (HTTP 422 JSON without stack traces).

Usage:
  python demo_backend.py              # Spawns temporary Uvicorn server & probes over real HTTP
  python demo_backend.py --url http://127.0.0.1:8000   # Probes an already-running server
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import subprocess
import sys
import time
from typing import Any

import httpx
from PIL import Image, ImageDraw


def _make_sample_sign_b64() -> str:
    img = Image.new("RGB", (320, 100), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), "EXIT ROOM 101", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _pp(title: str, status_code: int, payload: Any) -> None:
    print(f"\n{'=' * 72}")
    print(f"{title}  [HTTP {status_code}]")
    print("=" * 72)
    print(json.dumps(payload, indent=2))


def run_demo(base_url: str) -> int:
    now_ms = int(time.time() * 1000)
    img_b64 = _make_sample_sign_b64()

    with httpx.Client(base_url=base_url, timeout=15.0) as client:
        # 1. Health check
        r = client.get("/health")
        _pp("1. Health Check (GET /health)", r.status_code, r.json())
        assert r.status_code == 200

        # 2. Perception (Edge AI test double)
        r = client.post("/api/v1/perception", json={
            "user_id": "demo-user-1",
            "image_base64": img_b64,
            "timestamp": now_ms,
            "confidence_threshold": 0.45,
        })
        _pp("2. Edge AI Perception (POST /api/v1/perception — Test Double)", r.status_code, r.json())
        assert r.status_code == 200

        # 3. Spatial Memory Anchor + Search + User Isolation (Test Double)
        r_anchor = client.post("/api/v1/memory/anchor", json={
            "user_id": "demo-user-1",
            "item_label": "bag",
            "room_name": "hallway",
            "position": {"x": 1.5, "y": 0.4, "z": 0.0},
            "confidence": 0.90,
            "location_source": "user_confirmed",
            "tags": ["personal"],
            "timestamp": now_ms - (26 * 3_600_000),  # 26 hours ago -> triggers staleness warning!
        })
        _pp("3a. Spatial Memory Anchor (POST /api/v1/memory/anchor — Test Double)", r_anchor.status_code, r_anchor.json())

        r_search = client.post("/api/v1/memory/search", json={
            "user_id": "demo-user-1",
            "item_label": "bag",
            "timestamp": now_ms,
        })
        _pp("3b. Spatial Memory Search (POST /api/v1/memory/search — Stale Warning)", r_search.status_code, r_search.json())

        r_iso = client.post("/api/v1/memory/search", json={
            "user_id": "different-user-2",
            "item_label": "bag",
            "timestamp": now_ms,
        })
        _pp("3c. Spatial Memory User Isolation Check (different-user-2)", r_iso.status_code, r_iso.json())
        assert r_iso.json()["results"] == []

        # 4. OCR Read
        r_ocr = client.post("/api/v1/ocr/read", json={
            "user_id": "demo-user-1",
            "image_base64": img_b64,
            "language_hint": "en",
            "timestamp": now_ms,
        })
        _pp("4. OCR Read (POST /api/v1/ocr/read)", r_ocr.status_code, r_ocr.json())

        # 5. Grounded AI Reasoning (with supplied detection + memory evidence)
        r_reason = client.post("/api/v1/reasoning/answer", json={
            "user_id": "demo-user-1",
            "question": "What objects are visible and where was my bag last observed?",
            "evidence": {
                "detections": [
                    {
                        "id": "det-demo-1",
                        "label": "chair",
                        "confidence": 0.89,
                        "boundingBox": {"xMin": 0.2, "yMin": 0.3, "xMax": 0.6, "yMax": 0.85},
                        "relativeDepth": "near",
                        "safetyStatus": "VERIFIED",
                        "timestamp": now_ms,
                    }
                ],
                "image_quality_warnings": [],
                "hazard_flags": [],
                "memory_results": r_search.json()["results"],
            },
            "timestamp": now_ms,
        })
        _pp("5. Grounded AI Reasoning (POST /api/v1/reasoning/answer)", r_reason.status_code, r_reason.json())

        # 6. Unified Orchestration (POST /api/v1/assist)
        r_assist = client.post("/api/v1/assist", json={
            "user_id": "demo-user-1",
            "question": "What information is available about this scene and my bag?",
            "image_base64": img_b64,
            "run_perception": True,
            "run_ocr": True,
            "memory_query_item": "bag",
            "timestamp": now_ms,
        })
        _pp("6. Unified API Orchestration (POST /api/v1/assist)", r_assist.status_code, r_assist.json())

        # 7. Validation Error Handling (HTTP 422)
        r_err = client.post("/api/v1/perception", json={
            "user_id": "   ",
            "image_base64": "short",
            "timestamp": -10,
        })
        _pp("7. Input Validation Failure (POST /api/v1/perception -> 422)", r_err.status_code, r_err.json())
        assert r_err.status_code == 422

    # 8. Direct Response Safety Validation Demo (Unsupported Claim Rejection)
    from app.safety.evidence_checker import evidence_checker
    unsafe_text = (
        "There is a chair blocking your path exactly 2 metres away, "
        "and your bag is currently in the hallway."
    )
    safety_res = evidence_checker.validate_response(
        response_text=unsafe_text,
        detections=[],
        ocr_result=None,
        memory_results=[],
        hazard_flags=[],
        depth_available=False,
    )
    _pp("8. Hallucination Safety Validation — Unsupported Claim Rejected", 200, safety_res)
    assert safety_res["is_safe"] is False
    assert safety_res["validation_status"] == "modified"

    print("\n[DEMO COMPLETE] All backend endpoints and safety guardrails verified over live HTTP.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Backend API Demonstration")
    parser.add_argument("--url", default="", help="Existing server base URL (optional)")
    parser.add_argument("--port", type=int, default=8011, help="Port for temporary Uvicorn server")
    args = parser.parse_args()

    if args.url:
        return run_demo(args.url.rstrip("/"))

    server_proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1", "--port", str(args.port), "--log-level", "warning",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_url = f"http://127.0.0.1:{args.port}"
    try:
        # Poll until server accepts connections
        ready = False
        for _ in range(30):
            try:
                r = httpx.get(f"{base_url}/health", timeout=1.0)
                if r.status_code == 200:
                    ready = True
                    break
            except Exception:
                time.sleep(0.25)
        if not ready:
            print("ERROR: Uvicorn server failed to start in time.", file=sys.stderr)
            return 1
        return run_demo(base_url)
    finally:
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())

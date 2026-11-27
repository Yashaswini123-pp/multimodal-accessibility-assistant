# Edge‑AI (Member 2) – Edge‑Cloud Multimodal Assistant

## Overview
This repository contains the **Edge AI & Computer Vision** contribution (Member 2) for a low‑latency, hallucination‑safe multimodal web assistant. It provides:

- **Image‑quality gating** (blur, low‑light, over‑exposure detection)
- **Object detection** using a pretrained YOLO ONNX model (via `onnxruntime‑web`)
- **Relative depth estimation** (placeholder gradient implementation – replace with a real ONNX model)
- **Hazard assessment** based on object class and depth evidence
- **Frame‑difference & lightweight tracking**
- **Web‑worker‑friendly runtime selection** (WebGPU → WASM fallback)
- **Integrated pipeline** that stitches all stages together and returns a structured result.

All code is written in TypeScript and can run in browsers that support WebGPU or WASM. The implementation is deliberately modular so other team members can import the public API from `src/index.ts`.

---

## Installation
```bash
# From the repository root (the workspace directory)
cd edge-ai
npm install
```
> **Note:** The package includes a few optional native install‑scripts (e.g., `esbuild`). You may need to approve them via `npm install-scripts approve <pkg>` if your environment blocks them.

## Build & Test
```bash
npm run build   # Compile TypeScript to ./dist
npm test        # Run Vitest suite (jsdom environment)
```
All tests are deterministic and do **not** download large model files.

## ONNX Model Requirements
- Place a YOLOv5/YOLOv8 ONNX model file under `edge-ai/models/`.
- Pass the relative path (e.g., `./models/yolo.onnx`) to `runPipeline`.
- The model must accept a `[1,3,size,size]` float‑32 tensor (default size 640).
- If the model file is missing, the pipeline will return an `error` status with a clear message.

## WebGPU / WASM Behavior
`getBestProvider()` probes the browser for WebGPU support. If an adapter can be obtained, WebGPU is selected; otherwise the WASM provider is used. This is automatically used by the detection loader.

## Web Worker Usage (Future Extension)
The current code is synchronous for simplicity. To move inference to a Web Worker, you can import the same API in a worker script and post messages containing `ImageData`. The worker can reply with a `PipelineResult`. Cancellation tokens and stale‑result suppression can be added by wrapping `runPipeline` in an abort‑controller‑compatible layer.

## Integration Interfaces (for other members)
- **`runPipeline(image, modelPath)`** – returns a `PipelineResult` with quality, detections, depth, tracking, hazard, runtime provider, and any errors.
- **`getBestProvider()`** – informs the backend which acceleration path is active.
- **`EdgeAIError`** – custom error type for unified error handling.

## Limitations & Licensing
- Depth estimator is a **mock** implementation (gradient based). Replace with a real ONNX depth model for production.
- Hazard logic uses placeholder class names (`class_0`, `class_1`, `class_2`). Extend with domain‑specific dangerous classes.
- Licensed under the MIT license.

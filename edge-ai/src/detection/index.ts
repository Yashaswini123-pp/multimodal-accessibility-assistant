// src/detection/index.ts
import { InferenceSession, Tensor } from 'onnxruntime-web';
export * from './types';

import { DetectionResult, DetectorConfig } from './types';

const DEFAULT_CONFIG: DetectorConfig = {
  confidenceThreshold: 0.25,
  nmsThreshold: 0.45,
  maxDetections: 100,
};

/** Simple non‑maximum suppression */
function nms(boxes: number[][], scores: number[], iouThresh: number): number[] {
  let idxs = scores
    .map((s, i) => i)
    .sort((a, b) => scores[b] - scores[a]);
  const selected: number[] = [];
  const area = (b: number[]) => (b[2] - b[0]) * (b[3] - b[1]);
  const iou = (a: number[], b: number[]) => {
    const xx1 = Math.max(a[0], b[0]);
    const yy1 = Math.max(a[1], b[1]);
    const xx2 = Math.min(a[2], b[2]);
    const yy2 = Math.min(a[3], b[3]);
    const w = Math.max(0, xx2 - xx1);
    const h = Math.max(0, yy2 - yy1);
    const inter = w * h;
    return inter / (area(a) + area(b) - inter);
  };
  while (idxs.length) {
    const cur = idxs.shift()!;
    selected.push(cur);
    idxs = idxs.filter(i => iou(boxes[cur], boxes[i]) < iouThresh);
  }
  return selected;
}

/** Load a YOLO ONNX model (WASM provider) */
export async function loadDetector(modelPath: string): Promise<InferenceSession> {
  try {
    const session = await InferenceSession.create(modelPath, { executionProviders: ['wasm'] });
    return session;
  } catch (e) {
    throw new Error(`Failed to load detector model at ${modelPath}: ${e}`);
  }
}

/** Preprocess ImageData into a Float32Tensor suitable for YOLO */
function preprocess(image: ImageData, size: number): Tensor {
  const { data, width, height } = image;
  // If OffscreenCanvas is unavailable (e.g., Node test env), skip resizing
  if (typeof OffscreenCanvas === 'undefined') {
    // Assume the image is already the desired size
    const floatData = new Float32Array(width * height * 3);
    for (let i = 0, j = 0; i < data.length; i += 4) {
      floatData[j++] = data[i] / 255; // R
      floatData[j++] = data[i + 1] / 255; // G
      floatData[j++] = data[i + 2] / 255; // B
    }
    return new Tensor('float32', floatData, [1, 3, width, height]);
  }
  const canvas = new OffscreenCanvas(size, size);
  const ctx = canvas.getContext('2d') as OffscreenCanvasRenderingContext2D;
  const img = new ImageData(data, width, height);
  ctx.putImageData(img, 0, 0);
  const resized = ctx.getImageData(0, 0, size, size);
  const floatData = new Float32Array(size * size * 3);
  for (let i = 0, j = 0; i < resized.data.length; i += 4) {
    floatData[j++] = resized.data[i] / 255; // R
    floatData[j++] = resized.data[i + 1] / 255; // G
    floatData[j++] = resized.data[i + 2] / 255; // B
  }
  return new Tensor('float32', floatData, [1, 3, size, size]);
}

/** Decode YOLO output (assumes [1, N, 85] where 85 = 4+1+80) */
function decodeYOLO(
  output: Tensor,
  imgWidth: number,
  imgHeight: number,
  cfg: DetectorConfig
): DetectionResult {
  const raw = output.data as Float32Array;
  const num = raw.length / 85;
  const boxes: number[][] = [];
  const scores: number[] = [];
  const classIds: number[] = [];
  const classNames: string[] = [];
  const COCO = Array.from({ length: 80 }, (_, i) => `class_${i}`);
  for (let i = 0; i < num; i++) {
    const offset = i * 85;
    const x = raw[offset];
    const y = raw[offset + 1];
    const w = raw[offset + 2];
    const h = raw[offset + 3];
    const objConf = raw[offset + 4];
    const classConfArr = raw.slice(offset + 5, offset + 85);
    const maxClassConf = Math.max(...classConfArr);
    const classId = classConfArr.indexOf(maxClassConf);
    const score = objConf * maxClassConf;
    if (score < (cfg.confidenceThreshold ?? DEFAULT_CONFIG.confidenceThreshold!)) continue;
    const x1 = (x - w / 2) * imgWidth;
    const y1 = (y - h / 2) * imgHeight;
    const x2 = (x + w / 2) * imgWidth;
    const y2 = (y + h / 2) * imgHeight;
    boxes.push([x1, y1, x2, y2]);
    scores.push(score);
    classIds.push(classId);
    classNames.push(COCO[classId] ?? `class_${classId}`);
  }
  const keep = nms(boxes, scores, cfg.nmsThreshold ?? DEFAULT_CONFIG.nmsThreshold!);
  const limit: number = cfg.maxDetections ?? DEFAULT_CONFIG.maxDetections!;
  const finalKeep = keep.slice(0, limit);
  return {
    boxes: finalKeep.map(i => boxes[i]),
    scores: finalKeep.map(i => scores[i]),
    classIds: finalKeep.map(i => classIds[i]),
    classNames: finalKeep.map(i => classNames[i]),
  };
}

/** Public detection API */
export async function detectObjects(
  session: InferenceSession,
  image: ImageData,
  config: DetectorConfig = {}
): Promise<DetectionResult> {
  const cfg = { ...DEFAULT_CONFIG, ...config };
  const inputTensor = preprocess(image, 640);
  const feeds: Record<string, Tensor> = {};
  const inputName = session.inputNames[0];
  feeds[inputName] = inputTensor;
  const output = await session.run(feeds);
  const outputName = session.outputNames[0];
  return decodeYOLO(output[outputName], image.width, image.height, cfg);
}

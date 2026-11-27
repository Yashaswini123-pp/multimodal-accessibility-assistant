// src/detection/types.ts
export interface DetectionResult {
  boxes: number[][]; // [x1, y1, x2, y2]
  scores: number[];
  classIds: number[];
  classNames: string[];
}

export interface DetectorConfig {
  confidenceThreshold?: number;
  nmsThreshold?: number;
  maxDetections?: number;
}

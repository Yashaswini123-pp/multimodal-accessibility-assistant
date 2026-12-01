// src/hazard/index.ts
import { DetectionResult } from '../detection/types';
import { DepthResult } from '../depth/index';

export type HazardLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'UNKNOWN';

export interface HazardAssessment {
  level: HazardLevel;
  reason: string;
  confidence: number; // 0‑1
}

/** Simple heuristic–based hazard assessment */
export function assessHazard(
  detections: DetectionResult,
  depth: DepthResult
): HazardAssessment {
  const dangerousClasses = new Set(['class_0', 'class_1', 'class_2']); // placeholder dangerous classes
  const depths = depth.boxDepths;

  if (detections.boxes.length === 0) {
    return { level: 'LOW', reason: 'no objects detected', confidence: 1 };
  }

  let level: HazardLevel = 'UNKNOWN';
  let reason = 'no evidence';
  let confidence = 0;

  for (let i = 0; i < detections.boxes.length; i++) {
    const cls = detections.classNames[i];
    const d = depths[i] ?? 1; // default far if missing
    if (dangerousClasses.has(cls)) {
      if (d < 0.2) {
        return { level: 'HIGH', reason: `dangerous object ${cls} very close`, confidence: 0.9 };
      }
      if (d < 0.5) {
        level = 'MEDIUM';
        reason = `dangerous object ${cls} moderately close`;
        confidence = 0.6;
      }
    }
  }

  if (level === 'MEDIUM') {
    return { level, reason, confidence };
  }
  // default low if objects exist but none flagged as hazardous
  return { level: 'LOW', reason: 'objects present but not hazardous', confidence: 0.8 };
}

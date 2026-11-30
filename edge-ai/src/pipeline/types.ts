// src/pipeline/types.ts
import { ImageQualityResult } from '../quality/index';
import { DetectionResult } from '../detection/types';
import { DepthResult } from '../depth/index';
import { HazardAssessment } from '../hazard/index';
import { TrackingResult } from '../tracking/index';

export interface PipelineResult {
  quality: ImageQualityResult;
  detections?: DetectionResult;
  depth?: DepthResult;
  tracking?: TrackingResult;
  hazard?: HazardAssessment;
  status: 'ok' | 'rejected' | 'error';
  provider: 'webgpu' | 'wasm';
  errors?: string[];
}

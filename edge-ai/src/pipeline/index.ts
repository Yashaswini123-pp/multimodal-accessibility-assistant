// src/pipeline/index.ts
import { assessImageQuality, ImageQualityResult } from '../quality/index';
import { loadDetector, detectObjects, DetectionResult } from '../detection/index';
import { estimateDepth, DepthResult } from '../depth/index';
import { trackDetections, TrackingResult } from '../tracking/index';
import { assessHazard, HazardAssessment } from '../hazard/index';
import { getBestProvider, ExecutionProvider } from '../runtime/index';
import { PipelineResult } from './types';

/**
 * Run the full Edge‑AI pipeline on a single frame.
 * Returns a structured result containing all intermediate data.
 */
export async function runPipeline(
  image: ImageData,
  detectorModelPath: string,
  providerOverride?: ExecutionProvider
): Promise<PipelineResult> {
  const errors: string[] = [];
  // 1️⃣ Image quality gate
  const quality: ImageQualityResult = assessImageQuality(image);
  if (!quality.accepted) {
    return {
      quality,
      status: 'rejected',
      provider: providerOverride ?? (await getBestProvider()),
      errors: [...errors, 'image rejected: ' + quality.reasons.join(', ')],
    };
  }

  // 2️⃣ Load detector
  let session;
  try {
    session = await loadDetector(detectorModelPath);
  } catch (e: any) {
    errors.push(e.message ?? 'detector load failure');
    return {
      quality,
      status: 'error',
      provider: providerOverride ?? (await getBestProvider()),
      errors,
    };
  }

  // 3️⃣ Object detection
  let detections: DetectionResult;
  try {
    detections = await detectObjects(session, image);
  } catch (e: any) {
    errors.push(e.message ?? 'detection failure');
    return { quality, status: 'error', provider: providerOverride ?? (await getBestProvider()), errors };
  }

  // 4️⃣ Depth estimation (mock implementation)
  let depth: DepthResult;
  try {
    depth = await estimateDepth(image, detections.boxes);
  } catch (e: any) {
    errors.push(e.message ?? 'depth failure');
    depth = { depthMap: new Float32Array(0), boxDepths: [] };
  }

  // 5️⃣ Tracking – for demo we treat previous frame as null
  const tracking: TrackingResult = trackDetections(null, detections);

  // 6️⃣ Hazard assessment
  const hazard: HazardAssessment = assessHazard(detections, depth);

  const provider = providerOverride ?? (await getBestProvider());

  return {
    quality,
    detections,
    depth,
    tracking,
    hazard,
    status: 'ok',
    provider,
    errors: errors.length ? errors : undefined,
  };
}

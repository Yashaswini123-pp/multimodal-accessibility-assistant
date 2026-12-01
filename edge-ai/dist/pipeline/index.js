// src/pipeline/index.ts
import { assessImageQuality } from '../quality/index';
import { loadDetector, detectObjects } from '../detection/index';
import { estimateDepth } from '../depth/index';
import { trackDetections } from '../tracking/index';
import { assessHazard } from '../hazard/index';
import { getBestProvider } from '../runtime/index';
/**
 * Run the full Edge‑AI pipeline on a single frame.
 * Returns a structured result containing all intermediate data.
 */
export async function runPipeline(image, detectorModelPath, providerOverride) {
    const errors = [];
    // 1️⃣ Image quality gate
    const quality = assessImageQuality(image);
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
    }
    catch (e) {
        errors.push(e.message ?? 'detector load failure');
        return {
            quality,
            status: 'error',
            provider: providerOverride ?? (await getBestProvider()),
            errors,
        };
    }
    // 3️⃣ Object detection
    let detections;
    try {
        detections = await detectObjects(session, image);
    }
    catch (e) {
        errors.push(e.message ?? 'detection failure');
        return { quality, status: 'error', provider: providerOverride ?? (await getBestProvider()), errors };
    }
    // 4️⃣ Depth estimation (mock implementation)
    let depth;
    try {
        depth = await estimateDepth(image, detections.boxes);
    }
    catch (e) {
        errors.push(e.message ?? 'depth failure');
        depth = { depthMap: new Float32Array(0), boxDepths: [] };
    }
    // 5️⃣ Tracking – for demo we treat previous frame as null
    const tracking = trackDetections(null, detections);
    // 6️⃣ Hazard assessment
    const hazard = assessHazard(detections, depth);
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

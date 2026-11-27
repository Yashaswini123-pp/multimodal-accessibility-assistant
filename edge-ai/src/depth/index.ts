// src/depth/index.ts
export interface DepthResult {
  /** Normalized depth map (0‑1) per pixel, row‑major order */
  depthMap: Float32Array;
  /** Approximate mean depth for each detection box (0‑1) */
  boxDepths: number[];
}

/**
 * Placeholder depth estimator.
 * Generates a deterministic gradient depth map based on the vertical coordinate
 * (near at the top, far at the bottom). In production this would be replaced
 * by an ONNX model inference.
 */
export async function estimateDepth(
  image: ImageData,
  boxes: number[][] // [x1, y1, x2, y2]
): Promise<DepthResult> {
  const { width, height } = image;
  const depthMap = new Float32Array(width * height);
  for (let y = 0; y < height; y++) {
    const rowDepth = height > 1 ? y / (height - 1) : 0; // 0 at top, 1 at bottom (inclusive)
    const offset = y * width;
    depthMap.fill(rowDepth, offset, offset + width);
  }
  const boxDepths = boxes.map(b => {
    const [x1, y1, x2, y2] = b;
    const xStart = Math.max(0, Math.floor(x1));
    const yStart = Math.max(0, Math.floor(y1));
    const xEnd = Math.min(width - 1, Math.ceil(x2));
    const yEnd = Math.min(height - 1, Math.ceil(y2));
    let sum = 0,
      count = 0;
    for (let yy = yStart; yy <= yEnd; yy++) {
      for (let xx = xStart; xx <= xEnd; xx++) {
        sum += depthMap[yy * width + xx];
        count++;
      }
    }
    return count ? sum / count : 0;
  });
  return { depthMap, boxDepths };
}

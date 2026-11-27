// src/quality/index.ts
export type ImageQualityResult = {
  blurScore: number;
  lowLightScore: number;
  overexposureScore: number;
  overallScore: number; // 0-1
  accepted: boolean;
  reasons: string[];
};

/** Compute variance of Laplacian as blur metric (higher = sharper) */
function laplacianVariance(data: Uint8ClampedArray, width: number, height: number): number {
  // simple 3x3 Laplacian kernel approximation
  const kernel = [-1, -1, -1, -1, 8, -1, -1, -1, -1];
  let sum = 0,
    sumSq = 0,
    count = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      let k = 0;
      for (let ky = -1; ky <= 1; ky++) {
        for (let kx = -1; kx <= 1; kx++) {
          const ix = (y + ky) * width + (x + kx);
          const gray = data[ix * 4]; // assume already grayscale or use red channel
          k += gray * kernel[(ky + 1) * 3 + (kx + 1)];
        }
      }
      sum += k;
      sumSq += k * k;
      count++;
    }
  }
  const mean = sum / count;
  return sumSq / count - mean * mean;
}

/** Simple brightness metrics */
function averageBrightness(data: Uint8ClampedArray): number {
  let total = 0;
  const pixels = data.length / 4;
  for (let i = 0; i < data.length; i += 4) {
    // convert to luma approximated by Rec.601
    const r = data[i];
    const g = data[i + 1];
    const b = data[i + 2];
    total += 0.299 * r + 0.587 * g + 0.114 * b;
  }
  return total / pixels / 255; // 0‑1
}

function maxChannel(data: Uint8ClampedArray): number {
  let max = 0;
  for (let i = 0; i < data.length; i += 4) {
    const r = data[i];
    const g = data[i + 1];
    const b = data[i + 2];
    if (r > max) max = r;
    if (g > max) max = g;
    if (b > max) max = b;
  }
  return max / 255;
}

export interface QualityConfig {
  blurThreshold: number; // variance below => blur
  lowLightThreshold: number; // avg brightness below => low light
  overexposureThreshold: number; // max channel above => overexposed
  overallThreshold: number; // combined score below => reject
}

const defaultConfig: QualityConfig = {
  blurThreshold: 100,
  lowLightThreshold: 0.2,
  overexposureThreshold: 0.9,
  overallThreshold: 0.5,
};

export function assessImageQuality(
  imageData: ImageData,
  config: Partial<QualityConfig> = {}
): ImageQualityResult {
  const cfg = { ...defaultConfig, ...config };
  const { data, width, height } = imageData;
  const blurVar = laplacianVariance(data, width, height);
  const bright = averageBrightness(data);
  const over = maxChannel(data);

  const blurScore = Math.tanh(blurVar / 500); // 0‑1 approx
  const lowLightScore = 1 - bright; // higher if dark
  const overexposureScore = over;
  const overall = (blurScore + (1 - lowLightScore) + (1 - overexposureScore)) / 3;

  const reasons: string[] = [];
  let accepted = true;
  if (blurVar < cfg.blurThreshold!) {
    accepted = false;
    reasons.push('blur');
  }
  if (bright < cfg.lowLightThreshold) {
    accepted = false;
    reasons.push('low-light');
  }
  if (over > cfg.overexposureThreshold) {
    accepted = false;
    reasons.push('overexposure');
  }
  if (overall < cfg.overallThreshold) {
    accepted = false;
    if (!reasons.includes('overall')) reasons.push('overall');
  }
  return {
    blurScore,
    lowLightScore,
    overexposureScore,
    overallScore: overall,
    accepted,
    reasons,
  };
}

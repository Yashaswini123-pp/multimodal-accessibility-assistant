// tests/quality.test.ts
import { assessImageQuality } from '../src/quality/index';
import { expect, test } from 'vitest';

test('quality gate accepts good image', () => {
  const width = 4,
    height = 4;
  const data = new Uint8ClampedArray(width * height * 4);
  // create a checkerboard pattern for variance
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * 4;
      const val = (x + y) % 2 === 0 ? 255 : 0;
      data[i] = data[i + 1] = data[i + 2] = val; // R,G,B
      data[i + 3] = 255; // alpha
    }
  }
  const img = { data, width, height } as ImageData;
  const result = assessImageQuality(img, { blurThreshold: 1, lowLightThreshold: 0, overexposureThreshold: 1, overallThreshold: 0 });
  expect(result.accepted).toBe(true);
});

test('quality gate rejects blurry image', () => {
  const width = 4,
    height = 4;
  const data = new Uint8ClampedArray(width * height * 4);
  // constant image gives zero variance => blur
  for (let i = 0; i < data.length; i++) data[i] = 0;
  const img = { data, width, height } as ImageData;
  const result = assessImageQuality(img, { blurThreshold: 1, lowLightThreshold: 0, overexposureThreshold: 1, overallThreshold: 0 });
  expect(result.accepted).toBe(false);
  expect(result.reasons).toContain('blur');
});

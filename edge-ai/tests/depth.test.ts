// tests/depth.test.ts
import { estimateDepth } from '../src/depth/index';
import { expect, test } from 'vitest';

test('depth estimation returns correct map size and box depths', async () => {
  const width = 4;
  const height = 4;
  const data = new Uint8ClampedArray(width * height * 4);
  data.fill(128);
  const img = { data, width, height } as ImageData;
  const boxes = [[0, 0, 2, 2], [2, 2, 4, 4]]; // two boxes
  const result = await estimateDepth(img, boxes);
  expect(result.depthMap.length).toBe(width * height);
  expect(result.boxDepths.length).toBe(2);
  // depthMap should be gradient from 0 to 1 across height
  expect(result.depthMap[0]).toBeCloseTo(0);
  expect(result.depthMap[height * width - 1]).toBeCloseTo(1);
});

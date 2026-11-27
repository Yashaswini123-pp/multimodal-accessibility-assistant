// tests/hazard.test.ts
import { assessHazard } from '../src/hazard/index';
import { DetectionResult } from '../src/detection/types';
import { DepthResult } from '../src/depth/index';
import { expect, test } from 'vitest';

test('hazard assessment returns LOW when no dangerous classes', () => {
  const detections: DetectionResult = {
    boxes: [[0,0,10,10]],
    scores: [0.9],
    classIds: [10], // non‑dangerous placeholder
    classNames: ['class_10'],
  };
  const depth: DepthResult = { depthMap: new Float32Array(100), boxDepths: [0.5] };
  const result = assessHazard(detections, depth);
  expect(result.level).toBe('LOW');
});

test('hazard assessment returns HIGH for close dangerous class', () => {
  const detections: DetectionResult = {
    boxes: [[0,0,10,10]],
    scores: [0.9],
    classIds: [0], // dangerous placeholder
    classNames: ['class_0'],
  };
  const depth: DepthResult = { depthMap: new Float32Array(100), boxDepths: [0.1] };
  const result = assessHazard(detections, depth);
  expect(result.level).toBe('HIGH');
});

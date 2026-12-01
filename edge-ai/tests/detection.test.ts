// tests/detection.test.ts
import { detectObjects } from '../src/detection/index';
import { expect, test } from 'vitest';

/** Simple fake InferenceSession */
const fakeSession = {
  inputNames: ['input'],
  outputNames: ['output'],
  async run(_feeds: Record<string, any>) {
    // Create a synthetic YOLO output tensor with one detection
    const data = new Float32Array(85);
    // center x,y
    data[0] = 0.5; // x
    data[1] = 0.5; // y
    data[2] = 0.2; // w
    data[3] = 0.2; // h
    data[4] = 0.9; // object confidence
    // class confidences: set class 0 to high
    data[5] = 0.9; // class 0 confidence
    // rest remain 0
    return { output: { data } };
  },
} as any;

test('detectObjects returns a single detection', async () => {
  const width = 4;
  const height = 4;
  const data = new Uint8ClampedArray(width * height * 4);
  // fill with arbitrary pixel data
  data.fill(128);
  const img = { data, width, height } as any;
  const result = await detectObjects(fakeSession, img);
  expect(result.boxes.length).toBe(1);
  expect(result.classNames[0]).toBe('class_0');
});

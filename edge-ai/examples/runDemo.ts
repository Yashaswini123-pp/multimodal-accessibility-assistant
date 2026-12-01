// examples/runDemo.ts
/**
 * Demo execution of the Edge AI pipeline without requiring a real ONNX model.
 * It constructs a mock detector session that returns a fixed detection result.
 */
import { runPipeline } from "../src/index";
import { DetectionResult } from "../src/detection/types";

// Mock session object – satisfies the minimal interface used by detectObjects.
// The real loadDetector returns an InferenceSession, but detectObjects only needs the session
// to be passed; we will bypass detection by providing a stub detectObjects implementation.
// For simplicity we monkey‑patch the detection module here.

// Create a dummy ImageData (4x4 checkerboard) – same as test fixtures.
const width = 4;
const height = 4;
const data = new Uint8ClampedArray(width * height * 4);
for (let y = 0; y < height; y++) {
  for (let x = 0; x < width; x++) {
    const i = (y * width + x) * 4;
    const val = (x + y) % 2 === 0 ? 255 : 0;
    data[i] = data[i + 1] = data[i + 2] = val;
    data[i + 3] = 255;
  }
}
const img = { data, width, height } as ImageData;

// Override the detectObjects function to return a deterministic result.
// This avoids loading any ONNX model.
import * as detection from "../src/detection/index";
const originalDetect = detection.detectObjects;
(detection as any).detectObjects = async (_session: any, _image: ImageData): Promise<DetectionResult> => {
  // Return a single box covering the top‑left quadrant.
  return {
    boxes: [[0, 0, 2, 2]],
    scores: [0.9],
    classIds: [0],
    classNames: ["person"],
  };
};

runPipeline(img, "./models/placeholder.onnx")
  .then(res => {
    console.log("Demo Pipeline Result:");
    console.dir(res, { depth: null, colors: true });
  })
  .catch(err => console.error("Demo failed:", err))
  .finally(() => {
    // Restore original function in case other scripts run later.
    (detection as any).detectObjects = originalDetect;
  });

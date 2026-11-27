// examples/demo.ts
import { runPipeline } from "../src/index";

// Create a small dummy ImageData (4x4 checkerboard) similar to tests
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

// Path to a YOLO ONNX model – replace with real model for production
const modelPath = "./models/yolo.onnx";

runPipeline(img, modelPath)
  .then(res => {
    console.log("Pipeline result:");
    console.dir(res, { depth: null, colors: true });
  })
  .catch(err => {
    console.error("Pipeline execution failed:", err);
  });

import * as ort from 'onnxruntime-web';
ort.env.wasm.wasmPaths = '/src/wasm/';
ort.env.wasm.numThreads = 1;

const MODEL_PATH = '/models/yolov5n.onnx';
const SIZE = 640;
const CONFIDENCE = 0.25;
const IOU_THRESHOLD = 0.45;

const COCO_CLASSES = [
  'person', 'bicycle', 'car', 'motorcycle', 'airplane',
  'bus', 'train', 'truck', 'boat', 'traffic light',
  'fire hydrant', 'stop sign', 'parking meter', 'bench',
  'bird', 'cat', 'dog', 'horse', 'sheep', 'cow',
  'elephant', 'bear', 'zebra', 'giraffe', 'backpack',
  'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee',
  'skis', 'snowboard', 'sports ball', 'kite',
  'baseball bat', 'baseball glove', 'skateboard',
  'surfboard', 'tennis racket', 'bottle', 'wine glass',
  'cup', 'fork', 'knife', 'spoon', 'bowl', 'banana',
  'apple', 'sandwich', 'orange', 'broccoli', 'carrot',
  'hot dog', 'pizza', 'donut', 'cake', 'chair',
  'couch', 'potted plant', 'bed', 'dining table',
  'toilet', 'tv', 'laptop', 'mouse', 'remote',
  'keyboard', 'cell phone', 'microwave', 'oven',
  'toaster', 'sink', 'refrigerator', 'book', 'clock',
  'vase', 'scissors', 'teddy bear', 'hair drier',
  'toothbrush'
];

export interface YoloDetection {
  label: string;
  confidence: number;
  classId: number;
  box: [number, number, number, number];
}

let sessionPromise: Promise<ort.InferenceSession> | null = null;

export function loadYoloModel(): Promise<ort.InferenceSession> {
  if (!sessionPromise) {
    sessionPromise = ort.InferenceSession.create(
      MODEL_PATH,
      { executionProviders: ['wasm'] }
    ).catch(error => {
      sessionPromise = null;
      throw error;
    });
  }

  return sessionPromise;
}

// Convert normalized RGB values to float16.
function toFloat16(value: number): number {
  if (value === 0) return 0;

  const exponent = Math.floor(Math.log2(value));

  if (exponent < -14) {
    return Math.round(value * 16777216);
  }

  return ((exponent + 15) << 10) +
    Math.round(
      (value / Math.pow(2, exponent) - 1) * 1024
    );
}

// Decode float16 bit representation.
function fromFloat16(value: number): number {
  const sign = (value & 0x8000) ? -1 : 1;
  const exponent = (value >> 10) & 0x1f;
  const fraction = value & 0x3ff;

  if (exponent === 0) {
    return sign * Math.pow(2, -14) * fraction / 1024;
  }

  if (exponent === 31) {
    return fraction ? NaN : sign * Infinity;
  }

  return sign * Math.pow(2, exponent - 15) *
    (1 + fraction / 1024);
}

function overlap(a: YoloDetection, b: YoloDetection): number {
  const [ax, ay, aw, ah] = a.box;
  const [bx, by, bw, bh] = b.box;

  const width = Math.max(
    0, Math.min(ax + aw, bx + bw) - Math.max(ax, bx)
  );

  const height = Math.max(
    0, Math.min(ay + ah, by + bh) - Math.max(ay, by)
  );

  const intersection = width * height;
  const union = aw * ah + bw * bh - intersection;

  return union > 0 ? intersection / union : 0;
}

function suppress(detections: YoloDetection[]): YoloDetection[] {
  const sorted = [...detections].sort(
    (a, b) => b.confidence - a.confidence
  );

  const selected: YoloDetection[] = [];

  while (sorted.length && selected.length < 50) {
    const current = sorted.shift()!;
    selected.push(current);

    for (let i = sorted.length - 1; i >= 0; i--) {
      if (
        sorted[i].classId === current.classId &&
        overlap(current, sorted[i]) > IOU_THRESHOLD
      ) {
        sorted.splice(i, 1);
      }
    }
  }

  return selected;
}

export async function detectYoloObjects(
  video: HTMLVideoElement
): Promise<YoloDetection[]> {

  if (!video.videoWidth || !video.videoHeight) {
    return [];
  }

  const session = await loadYoloModel();

  const canvas = document.createElement('canvas');
  canvas.width = SIZE;
  canvas.height = SIZE;

  const ctx = canvas.getContext('2d');

  if (!ctx) {
    throw new Error('Canvas unavailable');
  }

  const width = video.videoWidth;
  const height = video.videoHeight;

  // Preserve the original image aspect ratio.
  const scale = Math.min(SIZE / width, SIZE / height);
  const resizedWidth = width * scale;
  const resizedHeight = height * scale;
  const padX = (SIZE - resizedWidth) / 2;
  const padY = (SIZE - resizedHeight) / 2;

  ctx.fillStyle = 'rgb(114,114,114)';
  ctx.fillRect(0, 0, SIZE, SIZE);

  ctx.drawImage(
    video, padX, padY, resizedWidth, resizedHeight
  );

  const pixels = ctx.getImageData(0, 0, SIZE, SIZE).data;

  const area = SIZE * SIZE;
  const input = new Uint16Array(area * 3);

  // RGB to CHW float16 tensor.
  for (let i = 0; i < area; i++) {
    input[i] = toFloat16(pixels[i * 4] / 255);
    input[area + i] = toFloat16(pixels[i * 4 + 1] / 255);
    input[area * 2 + i] = toFloat16(pixels[i * 4 + 2] / 255);
  }

  const tensor = new ort.Tensor(
    'float16', input, [1, 3, SIZE, SIZE]
  );
  
  const results = await session.run({
    [session.inputNames[0]]: tensor
  });

  const output = results[session.outputNames[0]];
  const raw = output.data;
  

  if (
    output.dims.length !== 3 ||
    output.dims[2] !== 85
  ) {
    throw new Error('Unexpected YOLO output shape');
  }

  const read = (index: number): number => {
    const value = Number(raw[index]);

    return raw instanceof Uint16Array
      ? fromFloat16(value)
      : value;
  };

  const detections: YoloDetection[] = [];

  for (let i = 0; i < raw.length; i += 85) {
    const objectness = read(i + 4);

    if (!Number.isFinite(objectness) ||
        objectness < CONFIDENCE) continue;

    let bestClass = 0;
    let bestScore = 0;

    for (let c = 0; c < 80; c++) {
      const score = read(i + 5 + c);

      if (score > bestScore) {
        bestScore = score;
        bestClass = c;
      }
    }

    const confidence = objectness * bestScore;

    if (!Number.isFinite(confidence) || confidence > 1 || confidence < CONFIDENCE) continue;

    const cx = read(i);
    const cy = read(i + 1);
    const w = read(i + 2);
    const h = read(i + 3);

    if (![cx, cy, w, h].every(Number.isFinite)) continue;

    const x1 = Math.max(0, Math.min(
      width, (cx - w / 2 - padX) / scale
    ));

    const y1 = Math.max(0, Math.min(
      height, (cy - h / 2 - padY) / scale
    ));

    const x2 = Math.max(0, Math.min(
      width, (cx + w / 2 - padX) / scale
    ));

    const y2 = Math.max(0, Math.min(
      height, (cy + h / 2 - padY) / scale
    ));

    if (x2 <= x1 || y2 <= y1) continue;

    detections.push({
      label: COCO_CLASSES[bestClass],
      confidence,
      classId: bestClass,
      box: [x1, y1, x2 - x1, y2 - y1]
    });
  }

  return suppress(detections);
}


/** Compute Intersection‑over‑Union for two boxes */
function iou(a, b) {
    const x1 = Math.max(a[0], b[0]);
    const y1 = Math.max(a[1], b[1]);
    const x2 = Math.min(a[2], b[2]);
    const y2 = Math.min(a[3], b[3]);
    const interW = Math.max(0, x2 - x1);
    const interH = Math.max(0, y2 - y1);
    const inter = interW * interH;
    const areaA = (a[2] - a[0]) * (a[3] - a[1]);
    const areaB = (b[2] - b[0]) * (b[3] - b[1]);
    return inter / (areaA + areaB - inter);
}
/**
 * Simple IoU‑based tracker.
 */
export function trackDetections(prev, curr) {
    if (!prev) {
        return { newObjects: curr.boxes.map((_, i) => i), removedObjects: [], unchanged: [], sceneChanged: curr.boxes.length > 0 };
    }
    const matchedPrev = new Set();
    const unchanged = [];
    const newObjects = [];
    const iouThresh = 0.5;
    curr.boxes.forEach((box, idx) => {
        let bestIoU = 0;
        let bestPrevIdx = -1;
        prev.boxes.forEach((pBox, pIdx) => {
            if (matchedPrev.has(pIdx))
                return;
            const v = iou(box, pBox);
            if (v > bestIoU) {
                bestIoU = v;
                bestPrevIdx = pIdx;
            }
        });
        if (bestIoU >= iouThresh && bestPrevIdx !== -1) {
            matchedPrev.add(bestPrevIdx);
            unchanged.push(idx);
        }
        else {
            newObjects.push(idx);
        }
    });
    const removedObjects = [];
    prev.boxes.forEach((_b, i) => {
        if (!matchedPrev.has(i))
            removedObjects.push(i);
    });
    const sceneChanged = newObjects.length > 0 || removedObjects.length > 0;
    return { newObjects, removedObjects, unchanged, sceneChanged };
}

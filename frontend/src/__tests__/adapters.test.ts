import { describe, it, expect, beforeEach } from 'vitest';
import { StandbyEdgeAiAdapter } from '../services/adapters/edgeAiAdapter';
import { StandbySpatialMemoryAdapter } from '../services/adapters/spatialMemoryAdapter';
import { StandbyBackendAdapter } from '../services/adapters/backendAdapter';
import { DetectionResult, AcousticAimingVector } from '../types';

describe('StandbyEdgeAiAdapter (Member 2 Contract)', () => {
  let adapter: StandbyEdgeAiAdapter;

  beforeEach(() => {
    adapter = new StandbyEdgeAiAdapter();
  });

  it('initializes in standby state with valid telemetry', async () => {
    const success = await adapter.initialize();
    expect(success).toBe(true);
    expect(adapter.status).toBe('standby');
    expect(adapter.moduleName).toContain('Member 2');
  });

  it('dispatches and receives detection streams without mock data', async () => {
    await adapter.initialize();
    let received: DetectionResult[] = [];
    const unsubscribe = adapter.onDetections((dets) => {
      received = dets;
    });

    const testDetections: DetectionResult[] = [
      {
        id: 'det-1',
        label: 'door',
        confidence: 0.94,
        boundingBox: { xMin: 0.2, yMin: 0.1, xMax: 0.6, yMax: 0.8 },
        safetyStatus: 'VERIFIED',
        timestamp: Date.now()
      }
    ];

    adapter.dispatchDetections(testDetections);
    expect(received).toHaveLength(1);
    expect(received[0].label).toBe('door');

    unsubscribe();
    adapter.dispatchDetections([]);
    // Remains 1 because listener unsubscribed
    expect(received).toHaveLength(1);
  });

  it('updates and clamps hallucination safety confidence threshold', async () => {
    let notifiedThreshold = 0;
    adapter.onTelemetry((metrics) => {
      if (metrics.confidenceThreshold !== undefined) {
        notifiedThreshold = metrics.confidenceThreshold;
      }
    });

    await adapter.setConfidenceThreshold(0.92);
    expect(notifiedThreshold).toBe(0.92);

    // Clamps to max 1.0
    await adapter.setConfidenceThreshold(1.5);
    expect(notifiedThreshold).toBe(1.0);

    // Clamps to min 0.0
    await adapter.setConfidenceThreshold(-0.5);
    expect(notifiedThreshold).toBe(0.0);
  });

  it('dispatches acoustic aiming vectors', () => {
    let receivedVector: AcousticAimingVector | null = null;
    const unsub = adapter.onAimingVector((v) => {
      receivedVector = v;
    });

    const vector: AcousticAimingVector = {
      azimuth: 0.25,
      elevation: 0.0,
      distanceMeters: 1.8,
      isTargetLocked: false,
      targetLabel: 'chair'
    };

    adapter.dispatchAimingVector(vector);
    expect(receivedVector).toEqual(vector);

    adapter.dispatchAimingVector(null);
    expect(receivedVector).toBeNull();
    unsub();
  });

  it('disconnects and clears subscribers cleanly', async () => {
    let count = 0;
    adapter.onDetections(() => {
      count++;
    });

    await adapter.disconnect();
    expect(adapter.status).toBe('disconnected');

    adapter.dispatchDetections([]);
    expect(count).toBe(0);
  });
});

describe('StandbySpatialMemoryAdapter (Member 3 Contract)', () => {
  let adapter: StandbySpatialMemoryAdapter;

  beforeEach(() => {
    adapter = new StandbySpatialMemoryAdapter();
  });

  it('starts with an empty node graph in standby mode', async () => {
    await adapter.initialize();
    expect(adapter.status).toBe('standby');
    const nodes = await adapter.getNodes();
    expect(nodes).toEqual([]);
  });

  it('correctly anchors landmarks without fabricating fake entries', async () => {
    const node = await adapter.anchorItem('Main Office Desk', { x: 1.0, y: 0.0, z: 2.0 });
    expect(node.label).toBe('Main Office Desk');
    expect(node.position).toEqual({ x: 1.0, y: 0.0, z: 2.0 });

    const nodes = await adapter.getNodes();
    expect(nodes).toHaveLength(1);
    expect(nodes[0].id).toBe(node.id);
  });

  it('searches for anchored items and computes spatial bearing', async () => {
    await adapter.anchorItem('Keys', { x: -1.5, y: 0.0, z: 1.5 });

    const result = await adapter.searchItem({ itemLabel: 'keys' });
    expect(result.success).toBe(true);
    expect(result.item?.label).toBe('Keys');
    expect(result.distanceEstimateMeters).toBeGreaterThan(0);
    expect(result.relativeBearingDegrees).toBeLessThan(0); // Left bearing
  });

  it('returns failure message when queried item is not anchored', async () => {
    const result = await adapter.searchItem({ itemLabel: 'missing object' });
    expect(result.success).toBe(false);
    expect(result.message).toContain('not found in spatial memory');
  });

  it('clears memory graph on demand and resets on disconnect', async () => {
    await adapter.anchorItem('Cane', { x: 0, y: 0, z: 1 });
    expect(await adapter.getNodes()).toHaveLength(1);

    await adapter.clearMemory();
    expect(await adapter.getNodes()).toHaveLength(0);

    await adapter.anchorItem('Cane', { x: 0, y: 0, z: 1 });
    await adapter.disconnect();
    expect(adapter.status).toBe('disconnected');
    expect(await adapter.getNodes()).toHaveLength(0);
  });
});

describe('StandbyBackendAdapter (Member 4 Contract)', () => {
  let adapter: StandbyBackendAdapter;

  beforeEach(() => {
    adapter = new StandbyBackendAdapter();
  });

  it('connects in standby state', async () => {
    const success = await adapter.connect();
    expect(success).toBe(true);
    expect(adapter.status).toBe('standby');
  });

  it('returns truthful standby response for Cloud VLM fallback queries', async () => {
    const response = await adapter.queryCloudVLM('Describe the obstacles in front of me');
    expect(response.text).toContain('[Cloud VLM Standby]');
    expect(response.confidence).toBe(0.0);
    expect(response.latencyMs).toBe(0);
  });

  it('reports spatial sync capability', async () => {
    const res = await adapter.syncSpatialMemory([]);
    expect(res.syncedCount).toBe(0);
    expect(res.timestamp).toBeGreaterThan(0);
  });

  it('handles disconnect', async () => {
    await adapter.disconnect();
    expect(adapter.status).toBe('disconnected');
  });
});

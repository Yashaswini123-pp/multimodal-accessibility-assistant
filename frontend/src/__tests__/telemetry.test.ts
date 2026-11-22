import { describe, it, expect, beforeEach } from 'vitest';
import { TelemetryCollector } from '../services/telemetry/telemetryCollector';

describe('TelemetryCollector', () => {
  let collector: TelemetryCollector;

  beforeEach(() => {
    collector = TelemetryCollector.getInstance();
  });

  it('maintains a singleton instance', () => {
    const second = TelemetryCollector.getInstance();
    expect(collector).toBe(second);
  });

  it('notifies subscribers immediately upon subscription', () => {
    let callCount = 0;
    const unsub = collector.subscribe((metrics, health) => {
      callCount++;
      expect(metrics.confidenceThreshold).toBeGreaterThan(0);
      expect(health.edgeAi).toBeDefined();
    });

    expect(callCount).toBe(1);
    unsub();
  });

  it('updates telemetry metrics and refreshes timestamp', () => {
    const beforeTime = Date.now();
    collector.updateMetrics({ fps: 30, edgeLatencyMs: 18 });

    const metrics = collector.getMetrics();
    expect(metrics.fps).toBe(30);
    expect(metrics.edgeLatencyMs).toBe(18);
    expect(metrics.lastUpdated).toBeGreaterThanOrEqual(beforeTime);
  });

  it('updates hardware health states accurately', () => {
    collector.updateHealth({ camera: 'active', microphone: 'active' });
    let health = collector.getHealth();
    expect(health.camera).toBe('active');
    expect(health.microphone).toBe('active');

    collector.updateHealth({ camera: 'permission_denied' });
    health = collector.getHealth();
    expect(health.camera).toBe('permission_denied');
  });
});

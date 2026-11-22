import { TelemetryMetrics, SystemHealthState } from '../../types';

export class TelemetryCollector {
  private static instance: TelemetryCollector;
  private metrics: TelemetryMetrics = {
    edgeLatencyMs: 0, // 0 indicates standby until Member 2 connects inference pipeline
    cloudLatencyMs: 0,
    networkRttMs: 0,
    fps: 0,
    confidenceThreshold: 0.85,
    frameDropCount: 0,
    lastUpdated: Date.now()
  };

  private health: SystemHealthState = {
    edgeAi: 'standby',
    spatialMemory: 'standby',
    cloudBackend: 'standby',
    camera: 'inactive',
    microphone: 'inactive'
  };

  private listeners: Set<(metrics: TelemetryMetrics, health: SystemHealthState) => void> = new Set();

  private constructor() {}

  public static getInstance(): TelemetryCollector {
    if (!TelemetryCollector.instance) {
      TelemetryCollector.instance = new TelemetryCollector();
    }
    return TelemetryCollector.instance;
  }

  public getMetrics(): TelemetryMetrics {
    return { ...this.metrics };
  }

  public getHealth(): SystemHealthState {
    return { ...this.health };
  }

  public updateMetrics(partial: Partial<TelemetryMetrics>): void {
    this.metrics = {
      ...this.metrics,
      ...partial,
      lastUpdated: Date.now()
    };
    this.notify();
  }

  public updateHealth(partial: Partial<SystemHealthState>): void {
    this.health = {
      ...this.health,
      ...partial
    };
    this.notify();
  }

  public subscribe(cb: (metrics: TelemetryMetrics, health: SystemHealthState) => void): () => void {
    this.listeners.add(cb);
    cb(this.metrics, this.health);
    return () => this.listeners.delete(cb);
  }

  private notify(): void {
    this.listeners.forEach((cb) => cb(this.metrics, this.health));
  }
}

export const telemetryCollector = TelemetryCollector.getInstance();

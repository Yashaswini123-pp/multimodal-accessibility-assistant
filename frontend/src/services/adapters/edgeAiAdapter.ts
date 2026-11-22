import {
  IEdgeAiAdapter,
  ConnectionStatus,
  DetectionResult,
  AcousticAimingVector,
  TelemetryMetrics
} from '../../types';

/**
 * Edge-AI Adapter Implementation
 * 
 * Integration endpoint for Member 2 (Edge-AI Inference & Detection Pipeline).
 * Default state: Standby. Awaits pipeline link (WebSocket / WebGPU / ONNX).
 * 
 * Strict compliance with architecture rules:
 * - Does NOT mock or fake AI detection results.
 * - Accurately reports status as 'standby' until Member 2 connects runtime.
 */
export class StandbyEdgeAiAdapter implements IEdgeAiAdapter {
  readonly moduleName = 'Edge-AI Pipeline (Member 2)';
  private _status: ConnectionStatus = 'standby';
  private _threshold: number = 0.85; // Hallucination-safety default

  private detectionSubscribers: Set<(detections: DetectionResult[]) => void> = new Set();
  private aimingSubscribers: Set<(vector: AcousticAimingVector | null) => void> = new Set();
  private telemetrySubscribers: Set<(metrics: Partial<TelemetryMetrics>) => void> = new Set();

  get status(): ConnectionStatus {
    return this._status;
  }

  async initialize(): Promise<boolean> {
    // Adapter is ready for Member 2's inference module
    this._status = 'standby';
    this.notifyTelemetry({
      edgeLatencyMs: 0,
      confidenceThreshold: this._threshold,
      lastUpdated: Date.now()
    });
    return true;
  }

  async disconnect(): Promise<void> {
    this._status = 'disconnected';
    this.detectionSubscribers.clear();
    this.aimingSubscribers.clear();
    this.telemetrySubscribers.clear();
  }

  onDetections(callback: (detections: DetectionResult[]) => void): () => void {
    this.detectionSubscribers.add(callback);
    return () => this.detectionSubscribers.delete(callback);
  }

  onAimingVector(callback: (vector: AcousticAimingVector | null) => void): () => void {
    this.aimingSubscribers.add(callback);
    return () => this.aimingSubscribers.delete(callback);
  }

  onTelemetry(callback: (metrics: Partial<TelemetryMetrics>) => void): () => void {
    this.telemetrySubscribers.add(callback);
    return () => this.telemetrySubscribers.delete(callback);
  }

  async setConfidenceThreshold(threshold: number): Promise<void> {
    this._threshold = Math.max(0, Math.min(1, threshold));
    this.notifyTelemetry({
      confidenceThreshold: this._threshold,
      lastUpdated: Date.now()
    });
  }

  /**
   * Dispatches detections received from the Member 2 edge pipeline.
   * Called by edge runtime worker or WebSocket listener when implemented.
   */
  public dispatchDetections(detections: DetectionResult[]): void {
    this.detectionSubscribers.forEach((cb) => cb(detections));
  }

  /**
   * Dispatches acoustic aiming guidance vectors received from edge tracking.
   */
  public dispatchAimingVector(vector: AcousticAimingVector | null): void {
    this.aimingSubscribers.forEach((cb) => cb(vector));
  }

  private notifyTelemetry(metrics: Partial<TelemetryMetrics>): void {
    this.telemetrySubscribers.forEach((cb) => cb(metrics));
  }
}

export const defaultEdgeAiAdapter = new StandbyEdgeAiAdapter();

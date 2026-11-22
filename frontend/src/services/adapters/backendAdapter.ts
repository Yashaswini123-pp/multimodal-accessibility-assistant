import {
  IBackendAdapter,
  ConnectionStatus,
  SpatialNode,
  TelemetryMetrics
} from '../../types';

/**
 * Cloud Backend Adapter Implementation
 * 
 * Integration endpoint for Member 4 (Cloud Backend, Fallback VLM & Synchronization).
 * Default state: Standby. Ready for REST/WebSocket configuration.
 */
export class StandbyBackendAdapter implements IBackendAdapter {
  readonly moduleName = 'Cloud Backend & VLM (Member 4)';
  private _status: ConnectionStatus = 'standby';

  get status(): ConnectionStatus {
    return this._status;
  }

  async connect(): Promise<boolean> {
    this._status = 'standby';
    return true;
  }

  async disconnect(): Promise<void> {
    this._status = 'disconnected';
  }

  async queryCloudVLM(prompt: string, _frameBase64?: string): Promise<{ text: string; confidence: number; latencyMs: number }> {
    return {
      text: `[Cloud VLM Standby] Prompt received: "${prompt}". Awaiting Member 4 cloud inference integration.`,
      confidence: 0.0,
      latencyMs: 0
    };
  }

  async syncSpatialMemory(_nodes: SpatialNode[]): Promise<{ syncedCount: number; timestamp: number }> {
    return {
      syncedCount: 0,
      timestamp: Date.now()
    };
  }

  async reportTelemetry(_metrics: TelemetryMetrics): Promise<void> {
    // Ingest telemetry when cloud endpoint is configured
  }
}

export const defaultBackendAdapter = new StandbyBackendAdapter();

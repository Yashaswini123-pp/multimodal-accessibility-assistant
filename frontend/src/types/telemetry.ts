/**
 * Telemetry and Inference Data Types
 */

export type SafetyVerificationStatus = 'VERIFIED' | 'REJECTED' | 'STANDBY' | 'UNCERTAIN';

export interface BoundingBox {
  /** Normalized coordinates: 0.0 to 1.0 */
  xMin: number;
  yMin: number;
  xMax: number;
  yMax: number;
}

export interface DetectionResult {
  id: string;
  label: string;
  confidence: number;
  boundingBox: BoundingBox;
  /** Distance in meters if depth sensor/stereo is available */
  estimatedDistanceMeters?: number;
  /** Safety verification gate */
  safetyStatus: SafetyVerificationStatus;
  timestamp: number;
}

export interface AcousticAimingVector {
  /** Horizontal angle (-1.0 is full left, 0.0 is dead center, 1.0 is full right) */
  azimuth: number;
  /** Vertical angle (-1.0 is full down, 0.0 is center, 1.0 is full up) */
  elevation: number;
  /** Distance in meters */
  distanceMeters: number;
  /** Whether the user's camera is centered on the item within target tolerance */
  isTargetLocked: boolean;
  targetLabel: string;
}

export interface TelemetryMetrics {
  edgeLatencyMs: number;
  cloudLatencyMs: number;
  networkRttMs: number;
  fps: number;
  confidenceThreshold: number;
  frameDropCount: number;
  lastUpdated: number;
}

export interface SystemHealthState {
  edgeAi: 'connected' | 'standby' | 'error' | 'disconnected';
  spatialMemory: 'connected' | 'standby' | 'error' | 'disconnected';
  cloudBackend: 'connected' | 'standby' | 'error' | 'disconnected';
  camera: 'active' | 'inactive' | 'error' | 'permission_denied';
  microphone: 'active' | 'inactive' | 'error' | 'permission_denied';
}

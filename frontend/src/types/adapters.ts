/**
 * Multimodal Accessibility Assistant - Adapter Interfaces
 * 
 * Formal API contracts for inter-module communication between:
 * - Member 1: Frontend & Human-Interface Lead (Current)
 * - Member 2: Edge-AI Inference & Detection Pipeline
 * - Member 3: Episodic Spatial Memory & Topological Graph
 * - Member 4: Cloud Backend, Synchronization & Fallback VLM
 */

import { DetectionResult, AcousticAimingVector, TelemetryMetrics } from './telemetry';
import { SpatialNode, SpatialItemQuery, SpatialSearchResult } from './spatial';

/** Connection State Enum across all asynchronous subsystems */
export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'standby' | 'error';

/**
 * Interface for Member 2: Edge-AI Module
 * Responsible for on-device real-time object detection, obstacle segmentation,
 * and low-latency hallucination filtering.
 */
export interface IEdgeAiAdapter {
  readonly moduleName: string;
  readonly status: ConnectionStatus;

  /** Initialize edge inference engine (e.g. WebGPU / ONNX / TFLite / Local WebSocket) */
  initialize(): Promise<boolean>;

  /** Disconnect edge runtime */
  disconnect(): Promise<void>;

  /** Subscribe to real-time object detection stream */
  onDetections(callback: (detections: DetectionResult[]) => void): () => void;

  /** Subscribe to acoustic aiming target vector updates */
  onAimingVector(callback: (vector: AcousticAimingVector | null) => void): () => void;

  /** Subscribe to telemetry & inference latency reports */
  onTelemetry(callback: (metrics: Partial<TelemetryMetrics>) => void): () => void;

  /** Send current video frame for edge inference (if pulled by frontend) */
  processFrame?(frame: ImageBitmap | ImageData): Promise<DetectionResult[]>;

  /** Configure detection sensitivity and hallucination confidence threshold (0.0 to 1.0) */
  setConfidenceThreshold(threshold: number): Promise<void>;
}

/**
 * Interface for Member 3: Spatial Memory Module
 * Responsible for local topological graph memory, episodic localization,
 * and persistent item anchoring.
 */
export interface ISpatialMemoryAdapter {
  readonly moduleName: string;
  readonly status: ConnectionStatus;

  /** Initialize local spatial memory store & vector graph index */
  initialize(): Promise<boolean>;

  /** Disconnect spatial memory store */
  disconnect(): Promise<void>;

  /** Retrieve known spatial landmark nodes */
  getNodes(): Promise<SpatialNode[]>;

  /** Query spatial memory for an item location (e.g., 'keys', 'cane', 'water bottle') */
  searchItem(query: SpatialItemQuery): Promise<SpatialSearchResult>;

  /** Save a newly recognized landmark anchor */
  anchorItem(itemLabel: string, coordinates: { x: number; y: number; z: number }): Promise<SpatialNode>;

  /** Clear or export spatial memory cache */
  clearMemory(): Promise<void>;
}

/**
 * Interface for Member 4: Cloud Backend Module
 * Responsible for cloud fallback VLM queries, remote synchronization,
 * telemetry ingestion, and user profile management.
 */
export interface IBackendAdapter {
  readonly moduleName: string;
  readonly status: ConnectionStatus;

  /** Connect to cloud websocket or REST API */
  connect(): Promise<boolean>;

  /** Disconnect from cloud backend */
  disconnect(): Promise<void>;

  /** Submit complex scene query to cloud VLM fallback when edge confidence is low */
  queryCloudVLM(prompt: string, frameBase64?: string): Promise<{ text: string; confidence: number; latencyMs: number }>;

  /** Sync episodic spatial memory state with cloud backup */
  syncSpatialMemory(nodes: SpatialNode[]): Promise<{ syncedCount: number; timestamp: number }>;

  /** Report operational telemetry to cloud monitoring */
  reportTelemetry(metrics: TelemetryMetrics): Promise<void>;
}

import {
  ISpatialMemoryAdapter,
  ConnectionStatus,
  SpatialNode,
  SpatialItemQuery,
  SpatialSearchResult
} from '../../types';

/**
 * Spatial Memory Adapter Implementation
 * 
 * Integration endpoint for Member 3 (Episodic Spatial Memory & Topological Graph).
 * Default state: Standby. Ready for graph store integration.
 */
export class StandbySpatialMemoryAdapter implements ISpatialMemoryAdapter {
  readonly moduleName = 'Spatial Memory (Member 3)';
  private _status: ConnectionStatus = 'standby';
  private _anchoredNodes: SpatialNode[] = [];

  get status(): ConnectionStatus {
    return this._status;
  }

  async initialize(): Promise<boolean> {
    this._status = 'standby';
    return true;
  }

  async disconnect(): Promise<void> {
    this._status = 'disconnected';
    this._anchoredNodes = [];
  }

  async getNodes(): Promise<SpatialNode[]> {
    // Returns active session anchors; empty by default until populated by user or Member 3
    return [...this._anchoredNodes];
  }

  async searchItem(query: SpatialItemQuery): Promise<SpatialSearchResult> {
    const normalizedQuery = query.itemLabel.trim().toLowerCase();
    const matched = this._anchoredNodes.find(
      (node) =>
        node.label.toLowerCase().includes(normalizedQuery) ||
        node.tags.some((t) => t.toLowerCase().includes(normalizedQuery))
    );

    if (matched) {
      // Calculate 2D Euclidean distance from origin
      const dist = Math.hypot(matched.position.x, matched.position.z);
      // Bearing azimuth normalized between -1.0 and 1.0 (approximated from x/z)
      const azimuth = Math.max(-1.0, Math.min(1.0, matched.position.x / (dist || 1)));

      return {
        success: true,
        item: matched,
        message: `Found anchored item "${matched.label}" in ${matched.roomName}.`,
        distanceEstimateMeters: Math.round(dist * 10) / 10,
        relativeBearingDegrees: Math.round(azimuth * 90)
      };
    }

    return {
      success: false,
      message: `Item "${query.itemLabel}" not found in spatial memory. (Spatial Memory module in standby).`
    };
  }

  async anchorItem(itemLabel: string, coordinates: { x: number; y: number; z: number }): Promise<SpatialNode> {
    const node: SpatialNode = {
      id: `anchor-${Date.now()}-${Math.random().toString(36).substring(2, 6)}`,
      label: itemLabel,
      roomName: 'Unassigned Room',
      position: coordinates,
      confidence: 1.0,
      lastObservedTimestamp: Date.now(),
      tags: ['user-anchor']
    };
    this._anchoredNodes.unshift(node);
    return node;
  }

  async clearMemory(): Promise<void> {
    this._anchoredNodes = [];
  }
}

export const defaultSpatialMemoryAdapter = new StandbySpatialMemoryAdapter();

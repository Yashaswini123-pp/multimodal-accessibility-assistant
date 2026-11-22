export interface SpatialVector3 {
  x: number;
  y: number;
  z: number;
}

export interface SpatialNode {
  id: string;
  label: string;
  roomName: string;
  position: SpatialVector3;
  confidence: number;
  lastObservedTimestamp: number;
  tags: string[];
}

export interface SpatialItemQuery {
  itemLabel: string;
  targetRoom?: string;
  maxDistanceMeters?: number;
}

export interface SpatialSearchResult {
  success: boolean;
  item?: SpatialNode;
  message: string;
  distanceEstimateMeters?: number;
  relativeBearingDegrees?: number;
}

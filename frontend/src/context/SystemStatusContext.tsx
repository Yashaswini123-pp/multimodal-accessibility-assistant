import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  IEdgeAiAdapter,
  ISpatialMemoryAdapter,
  IBackendAdapter,
  TelemetryMetrics,
  SystemHealthState
} from '../types';
import { defaultEdgeAiAdapter } from '../services/adapters/edgeAiAdapter';
import { defaultSpatialMemoryAdapter } from '../services/adapters/spatialMemoryAdapter';
import { defaultBackendAdapter } from '../services/adapters/backendAdapter';
import { telemetryCollector } from '../services/telemetry/telemetryCollector';

interface SystemStatusContextType {
  edgeAiAdapter: IEdgeAiAdapter;
  spatialMemoryAdapter: ISpatialMemoryAdapter;
  backendAdapter: IBackendAdapter;
  telemetry: TelemetryMetrics;
  health: SystemHealthState;
  updateHardwareState: (device: 'camera' | 'microphone', state: SystemHealthState['camera']) => void;
  setConfidenceThreshold: (threshold: number) => Promise<void>;
  reconnectAllAdapters: () => Promise<void>;
}

const SystemStatusContext = createContext<SystemStatusContextType | undefined>(undefined);

export const SystemStatusProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [edgeAiAdapter] = useState<IEdgeAiAdapter>(defaultEdgeAiAdapter);
  const [spatialMemoryAdapter] = useState<ISpatialMemoryAdapter>(defaultSpatialMemoryAdapter);
  const [backendAdapter] = useState<IBackendAdapter>(defaultBackendAdapter);

  const [telemetry, setTelemetry] = useState<TelemetryMetrics>(telemetryCollector.getMetrics());
  const [health, setHealth] = useState<SystemHealthState>(telemetryCollector.getHealth());

  useEffect(() => {
    // Initialize adapters in research standby mode
    edgeAiAdapter.initialize();
    spatialMemoryAdapter.initialize();
    backendAdapter.connect();

    // Subscribe to telemetry updates
    const unsubscribe = telemetryCollector.subscribe((newMetrics, newHealth) => {
      setTelemetry(newMetrics);
      setHealth(newHealth);
    });

    return () => {
      unsubscribe();
    };
  }, [edgeAiAdapter, spatialMemoryAdapter, backendAdapter]);

  const updateHardwareState = useCallback((device: 'camera' | 'microphone', state: SystemHealthState['camera']) => {
    telemetryCollector.updateHealth({ [device]: state });
  }, []);

  const setConfidenceThreshold = useCallback(async (threshold: number) => {
    await edgeAiAdapter.setConfidenceThreshold(threshold);
    telemetryCollector.updateMetrics({ confidenceThreshold: threshold });
  }, [edgeAiAdapter]);

  const reconnectAllAdapters = useCallback(async () => {
    await edgeAiAdapter.initialize();
    await spatialMemoryAdapter.initialize();
    await backendAdapter.connect();
    telemetryCollector.updateMetrics({ lastUpdated: Date.now() });
  }, [edgeAiAdapter, spatialMemoryAdapter, backendAdapter]);

  return (
    <SystemStatusContext.Provider
      value={{
        edgeAiAdapter,
        spatialMemoryAdapter,
        backendAdapter,
        telemetry,
        health,
        updateHardwareState,
        setConfidenceThreshold,
        reconnectAllAdapters
      }}
    >
      {children}
    </SystemStatusContext.Provider>
  );
};

export const useSystemStatus = (): SystemStatusContextType => {
  const context = useContext(SystemStatusContext);
  if (!context) {
    throw new Error('useSystemStatus must be used within a SystemStatusProvider');
  }
  return context;
};

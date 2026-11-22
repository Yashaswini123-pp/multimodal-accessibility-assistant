import React from 'react';
import { ShieldCheck, Cpu, Database, Cloud } from 'lucide-react';
import { useSystemStatus } from '../../hooks/useSystemStatus';

export const Footer: React.FC = () => {
  const { health } = useSystemStatus();

  return (
    <footer className="mt-auto border-t border-slate-900 bg-slate-950/90 py-6 px-4 lg:px-8 text-xs text-slate-400">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        {/* Project statement */}
        <div className="space-y-1 text-center md:text-left">
          <p className="font-semibold text-slate-300">
            Low-Latency, Hallucination-Safe Edge-Cloud Multimodal Web Assistant
          </p>
          <p className="text-slate-400">
            Episodic Spatial Memory & Acoustic Aiming Guidance for Visually Impaired Autonomy
          </p>
        </div>

        {/* Modular Architecture indicators for the research team */}
        <div className="flex flex-wrap items-center justify-center gap-3">
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 text-slate-300" title="Member 1: Active Frontend Application">
            <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
            <span>M1: Frontend</span>
          </div>

          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 ${
              health.edgeAi === 'connected' ? 'text-emerald-400' : 'text-slate-400'
            }`}
            title="Member 2: Edge-AI Inference (Standby for model connection)"
          >
            <Cpu className="w-3.5 h-3.5 text-cyan-400" />
            <span>M2: Edge-AI</span>
            <span className="text-[10px] uppercase font-mono">({health.edgeAi})</span>
          </div>

          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 ${
              health.spatialMemory === 'connected' ? 'text-emerald-400' : 'text-slate-400'
            }`}
            title="Member 3: Spatial Memory (Standby for graph index)"
          >
            <Database className="w-3.5 h-3.5 text-purple-400" />
            <span>M3: Spatial</span>
            <span className="text-[10px] uppercase font-mono">({health.spatialMemory})</span>
          </div>

          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 ${
              health.cloudBackend === 'connected' ? 'text-emerald-400' : 'text-slate-400'
            }`}
            title="Member 4: Cloud Backend (Standby for cloud API)"
          >
            <Cloud className="w-3.5 h-3.5 text-amber-400" />
            <span>M4: Cloud</span>
            <span className="text-[10px] uppercase font-mono">({health.cloudBackend})</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

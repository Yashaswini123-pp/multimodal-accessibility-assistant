import React from 'react';
import { Cpu, Database, Cloud, Camera, Mic, RefreshCw, CheckCircle2, ShieldAlert } from 'lucide-react';
import { useSystemStatus } from '../../hooks/useSystemStatus';
import { useAccessibility } from '../../hooks/useAccessibility';
import { Button } from '../common/Button';
import { StatusBadge } from '../common/StatusBadge';
import { Modal } from '../common/Modal';

interface ConnectionMonitorProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ConnectionMonitor: React.FC<ConnectionMonitorProps> = ({
  isOpen,
  onClose
}) => {
  const { health, telemetry, reconnectAllAdapters, setConfidenceThreshold } = useSystemStatus();
  const { announce, playFeedbackTone } = useAccessibility();

  const handleReconnect = async () => {
    playFeedbackTone('click');
    announce('Attempting system adapter reconnection...', 'polite');
    await reconnectAllAdapters();
    announce('System diagnostic scan complete.', 'polite');
  };

  const handleThresholdChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    await setConfidenceThreshold(val);
    announce(`Hallucination safety threshold adjusted to ${Math.round(val * 100)} percent`, 'polite');
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="System Diagnostics & Architecture Telemetry"
      description="Real-time link status for Edge-AI, Spatial Memory, Cloud Backend, and Sensory Harvesters."
    >
      <div className="space-y-5">
        {/* Module Health List */}
        <div className="space-y-3">
          {/* Member 1: Frontend */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-cyan-950 text-cyan-400 flex items-center justify-center">
                <CheckCircle2 className="w-4 h-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">Member 1: Accessible Web Client</p>
                <p className="text-xs text-slate-400">React 19 • PWA • Web Audio • Screen Reader</p>
              </div>
            </div>
            <StatusBadge status="connected" label="Active" />
          </div>

          {/* Member 2: Edge-AI */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-emerald-950 text-emerald-400 flex items-center justify-center">
                <Cpu className="w-4 h-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">Member 2: Edge-AI Inference</p>
                <p className="text-xs text-slate-400">On-device object detection & acoustic aiming</p>
              </div>
            </div>
            <StatusBadge status={health.edgeAi} label={health.edgeAi} />
          </div>

          {/* Member 3: Spatial Memory */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-purple-950 text-purple-400 flex items-center justify-center">
                <Database className="w-4 h-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">Member 3: Episodic Spatial Memory</p>
                <p className="text-xs text-slate-400">Topological room graph & object permanence</p>
              </div>
            </div>
            <StatusBadge status={health.spatialMemory} label={health.spatialMemory} />
          </div>

          {/* Member 4: Cloud Backend */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-amber-950 text-amber-400 flex items-center justify-center">
                <Cloud className="w-4 h-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">Member 4: Cloud Backend & VLM</p>
                <p className="text-xs text-slate-400">Fallback scene reasoning & sync endpoint</p>
              </div>
            </div>
            <StatusBadge status={health.cloudBackend} label={health.cloudBackend} />
          </div>

          {/* Sensors: Camera & Mic */}
          <div className="grid grid-cols-2 gap-3 pt-1">
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-300">
                <Camera className="w-4 h-4 text-cyan-400" />
                <span>Camera Sensor</span>
              </div>
              <StatusBadge status={health.camera} label={health.camera} />
            </div>

            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-300">
                <Mic className="w-4 h-4 text-emerald-400" />
                <span>Microphone</span>
              </div>
              <StatusBadge status={health.microphone} label={health.microphone} />
            </div>
          </div>
        </div>

        {/* Hallucination Safety Gate Slider */}
        <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between">
            <label
              htmlFor="confidence-slider"
              className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5"
            >
              <ShieldAlert className="w-4 h-4 text-amber-400" />
              <span>Hallucination-Safety Confidence Gate</span>
            </label>
            <span className="text-xs font-mono font-bold text-amber-300">
              {Math.round(telemetry.confidenceThreshold * 100)}%
            </span>
          </div>

          <input
            id="confidence-slider"
            type="range"
            min="0.5"
            max="0.99"
            step="0.01"
            value={telemetry.confidenceThreshold}
            onChange={handleThresholdChange}
            className="w-full accent-cyan-400 cursor-pointer"
            aria-label="Hallucination safety confidence threshold percentage"
          />

          <p className="text-[11px] text-slate-400 leading-normal">
            Detections below this statistical confidence are rejected to guarantee user safety and prevent AI hallucinations.
          </p>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 pt-2">
          <Button
            variant="secondary"
            size="md"
            onClick={handleReconnect}
            leftIcon={<RefreshCw className="w-4 h-4" />}
          >
            Poll Adapters
          </Button>

          <Button variant="primary" size="md" onClick={onClose}>
            Done
          </Button>
        </div>
      </div>
    </Modal>
  );
};

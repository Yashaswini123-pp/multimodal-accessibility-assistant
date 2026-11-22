import React from 'react';
import {
  Camera,
  Mic,
  Activity,
  ShieldCheck,
  Compass,
  MapPin,
  Clock,
  ArrowRight,
  Zap,
  Volume2
} from 'lucide-react';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { useAccessibility } from '../hooks/useAccessibility';
import { Card } from '../components/common/Card';
import { MetricTile } from '../components/common/MetricTile';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { NavigationTab } from '../types';

interface DashboardPageProps {
  onNavigate: (tab: NavigationTab) => void;
  onToggleCamera: () => void;
  onToggleMicrophone: () => void;
  isCameraActive: boolean;
  isMicActive: boolean;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onNavigate,
  onToggleCamera,
  onToggleMicrophone,
  isCameraActive,
  isMicActive
}) => {
  const { health, telemetry } = useSystemStatus();
  const { announce } = useAccessibility();

  return (
    <div className="space-y-6">
      {/* Welcome & Primary Mission Statement */}
      <div className="p-6 rounded-3xl bg-gradient-to-r from-slate-900 via-slate-900 to-cyan-950/40 border border-slate-800 shadow-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 text-xs font-bold border border-cyan-500/30">
                SYSTEM OPERATIONAL
              </span>
              <span className="text-xs text-slate-400">
                Member 1 Human-Interface Architecture
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
              Multimodal Assistive Dashboard
            </h2>
            <p className="text-sm text-slate-300 max-w-2xl leading-relaxed">
              Real-time sensory acquisition, acoustic aiming guidance, and episodic spatial memory
              orchestrator for independent navigation.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button
              variant={isCameraActive ? 'danger' : 'tactile'}
              size="md"
              onClick={onToggleCamera}
              leftIcon={<Camera className="w-5 h-5" />}
              aria-label={isCameraActive ? 'Stop camera sensor' : 'Activate optical camera sensor'}
            >
              {isCameraActive ? 'Stop Camera' : 'Start Camera'}
            </Button>

            <Button
              variant={isMicActive ? 'danger' : 'primary'}
              size="md"
              onClick={onToggleMicrophone}
              leftIcon={<Mic className="w-5 h-5" />}
              aria-label={isMicActive ? 'Mute microphone' : 'Activate microphone voice control'}
            >
              {isMicActive ? 'Mute Mic' : 'Voice Input'}
            </Button>
          </div>
        </div>
      </div>

      {/* Real-time Research Telemetry Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricTile
          label="Edge Sensor Pipeline"
          value={health.edgeAi === 'connected' ? telemetry.edgeLatencyMs : 'Standby'}
          unit={health.edgeAi === 'connected' ? 'ms' : ''}
          status={health.edgeAi === 'connected' ? 'optimal' : 'standby'}
          description={
            health.edgeAi === 'connected'
              ? 'Target latency < 50ms for safe mobility'
              : 'Awaiting Member 2 Edge-AI integration'
          }
          icon={<Zap className="w-4 h-4 text-emerald-400" />}
        />

        <MetricTile
          label="Hallucination Gate"
          value={Math.round(telemetry.confidenceThreshold * 100)}
          unit="%"
          status="optimal"
          description="Confidence threshold for safe actions"
          icon={<ShieldCheck className="w-4 h-4 text-cyan-400" />}
        />

        <MetricTile
          label="Optical Frame Rate"
          value={isCameraActive ? telemetry.fps : 0}
          unit="fps"
          status={isCameraActive ? 'optimal' : 'normal'}
          description={isCameraActive ? 'Live camera capture refresh frequency' : 'Camera currently inactive'}
          icon={<Activity className="w-4 h-4 text-amber-400" />}
        />

        <MetricTile
          label="Cloud Latency"
          value={health.cloudBackend === 'connected' ? telemetry.cloudLatencyMs : 'Standby'}
          unit={health.cloudBackend === 'connected' ? 'ms' : ''}
          status="standby"
          description="M4 Cloud VLM fallback pipeline"
          icon={<Clock className="w-4 h-4 text-purple-400" />}
        />
      </div>

      {/* Main Action & Inspection Hub */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Rapid Navigation Shortcuts */}
        <div className="lg:col-span-2 space-y-4">
          <Card
            title="Assistive Autonomy Modules"
            subtitle="Access primary human-machine interfaces and sensory feedback"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* Live Assistance Card */}
              <div
                onClick={() => onNavigate('live-assist')}
                className="p-5 rounded-2xl bg-slate-950 hover:bg-slate-800/80 border-2 border-slate-800 hover:border-cyan-500/60 cursor-pointer transition-all duration-150 group focus-within:ring-4 focus-within:ring-amber-400"
                tabIndex={0}
                role="button"
                onKeyDown={(e) => e.key === 'Enter' && onNavigate('live-assist')}
                aria-label="Navigate to Live Assistance mode with camera and acoustic aiming"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-cyan-950 border border-cyan-800 text-cyan-400 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <Compass className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-mono text-cyan-400 flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                    <span>Open</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </span>
                </div>
                <h3 className="font-bold text-white text-base group-hover:text-cyan-300">
                  Live Optical & Acoustic Aiming
                </h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                  Real-time video preview with directional audio panning reticle.
                </p>
              </div>

              {/* Find My Items Card */}
              <div
                onClick={() => onNavigate('find-items')}
                className="p-5 rounded-2xl bg-slate-950 hover:bg-slate-800/80 border-2 border-slate-800 hover:border-emerald-500/60 cursor-pointer transition-all duration-150 group focus-within:ring-4 focus-within:ring-amber-400"
                tabIndex={0}
                role="button"
                onKeyDown={(e) => e.key === 'Enter' && onNavigate('find-items')}
                aria-label="Navigate to Find My Items for acoustic item guidance"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-emerald-950 border border-emerald-800 text-emerald-400 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <Volume2 className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-mono text-emerald-400 flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                    <span>Open</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </span>
                </div>
                <h3 className="font-bold text-white text-base group-hover:text-emerald-300">
                  Find My Items
                </h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                  Query anchored belongings and navigate with stereo acoustic beacon chimes.
                </p>
              </div>

              {/* Spatial Memory Card */}
              <div
                onClick={() => onNavigate('spatial-memory')}
                className="p-5 rounded-2xl bg-slate-950 hover:bg-slate-800/80 border-2 border-slate-800 hover:border-purple-500/60 cursor-pointer transition-all duration-150 group focus-within:ring-4 focus-within:ring-amber-400"
                tabIndex={0}
                role="button"
                onKeyDown={(e) => e.key === 'Enter' && onNavigate('spatial-memory')}
                aria-label="Navigate to Spatial Memory topological inspection"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-purple-950 border border-purple-800 text-purple-400 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <MapPin className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-mono text-purple-400 flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                    <span>Open</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </span>
                </div>
                <h3 className="font-bold text-white text-base group-hover:text-purple-300">
                  Episodic Spatial Memory
                </h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                  Inspect persistent room topological graph and registered landmarks.
                </p>
              </div>

              {/* Voice Command Quick Help */}
              <div className="p-5 rounded-2xl bg-slate-950 border-2 border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="font-bold text-white text-base">Spoken Voice Commands</h3>
                  <p className="text-xs text-slate-400 mt-1">
                    Press <kbd className="px-1.5 py-0.5 bg-slate-800 text-amber-300 rounded font-mono text-xs">M</kbd> anytime to speak commands aloud.
                  </p>
                </div>
                <div className="pt-3">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      announce('Voice command ready. You can say: Where are my keys?, Describe room, or Stop.', 'polite');
                    }}
                  >
                    Audio Instructions
                  </Button>
                </div>
              </div>
            </div>
          </Card>
        </div>

        {/* System Module Status Summary */}
        <div className="space-y-4">
          <Card
            title="Subsystem Architecture"
            subtitle="Edge-Cloud pipeline synchronization"
          >
            <div className="space-y-3">
              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold text-white">Member 1: Frontend</p>
                  <p className="text-xs text-slate-400">Sensors, Audio, A11y UI</p>
                </div>
                <StatusBadge status="connected" label="Active" />
              </div>

              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold text-white">Member 2: Edge-AI</p>
                  <p className="text-xs text-slate-400">Detection & Obstacle Model</p>
                </div>
                <StatusBadge status={health.edgeAi} label={health.edgeAi} />
              </div>

              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold text-white">Member 3: Spatial Memory</p>
                  <p className="text-xs text-slate-400">Topological Graph</p>
                </div>
                <StatusBadge status={health.spatialMemory} label={health.spatialMemory} />
              </div>

              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold text-white">Member 4: Cloud VLM</p>
                  <p className="text-xs text-slate-400">Fallback Ingestion</p>
                </div>
                <StatusBadge status={health.cloudBackend} label={health.cloudBackend} />
              </div>
            </div>

            <div className="mt-4 p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 text-[11px] text-slate-400 space-y-1">
              <p className="font-semibold text-slate-300">Research Architecture Integrity:</p>
              <p>
                Adapters maintain zero-mock standby status to ensure genuine multi-agent verification.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

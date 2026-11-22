import React, { useRef, useEffect } from 'react';
import { Camera, AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from '../common/Button';
import { AimingCrosshairHUD } from './AimingCrosshairHUD';
import { AcousticAimingVector } from '../../types';

interface CameraPreviewProps {
  stream: MediaStream | null;
  isStreaming: boolean;
  fps: number;
  facingMode: 'environment' | 'user';
  error: string | null;
  aimingVector?: AcousticAimingVector | null;
  onStart: () => void;
  onStop: () => void;
  onSwitchFacing: () => void;
}

export const CameraPreview: React.FC<CameraPreviewProps> = ({
  stream,
  isStreaming,
  fps,
  facingMode,
  error,
  aimingVector = null,
  onStart,
  onStop: _onStop,
  onSwitchFacing
}) => {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
    }
  }, [stream]);

  return (
    <div
      role="region"
      aria-label="Live Optical Camera Feed and Acoustic Reticle"
      className="relative w-full aspect-video md:aspect-[16/10] bg-slate-950 rounded-2xl overflow-hidden border-2 border-slate-800 shadow-2xl flex items-center justify-center group"
    >
      {/* Live Video Feed */}
      {isStreaming && stream ? (
        <>
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className={`w-full h-full object-cover ${
              facingMode === 'user' ? 'scale-x-[-1]' : ''
            }`}
            aria-label="Live camera video stream"
          />

          {/* Aiming Reticle Overlay */}
          <AimingCrosshairHUD aimingVector={aimingVector} />

          {/* Real-time Telemetry Badges */}
          <div className="absolute top-3 left-3 z-20 flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-1 rounded-md bg-slate-950/80 backdrop-blur-md border border-slate-700 text-xs font-mono font-bold text-emerald-400 flex items-center gap-1.5 shadow">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>LIVE FEED</span>
            </span>

            <span className="px-2 py-1 rounded-md bg-slate-950/80 backdrop-blur-md border border-slate-700 text-xs font-mono text-cyan-300 shadow">
              {fps} FPS
            </span>

            <span className="hidden sm:inline-flex px-2 py-1 rounded-md bg-slate-950/80 backdrop-blur-md border border-slate-700 text-xs font-mono text-slate-300 uppercase shadow">
              {facingMode === 'environment' ? 'Rear / Room' : 'Front / User'}
            </span>
          </div>

          {/* Edge-AI Standby Watermark */}
          <div className="absolute bottom-3 left-3 right-3 z-20 flex items-center justify-between pointer-events-none">
            <div className="px-3 py-1.5 rounded-lg bg-slate-950/80 backdrop-blur-md border border-slate-800 text-[11px] text-slate-300">
              <span className="text-cyan-400 font-semibold">Optical Sensor Active</span>
              <span className="mx-1.5 text-slate-500">•</span>
              <span className="text-amber-300">Edge Pipeline Standby (Awaiting M2)</span>
            </div>

            <button
              onClick={onSwitchFacing}
              className="pointer-events-auto p-2 rounded-lg bg-slate-900/90 hover:bg-slate-800 text-white border border-slate-700 shadow-lg focus-visible:ring-2 focus-visible:ring-amber-400"
              aria-label="Flip between front and rear cameras"
              title="Flip Camera"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </>
      ) : (
        /* Inactive Placeholder */
        <div className="p-8 text-center max-w-md flex flex-col items-center">
          <div className="w-16 h-16 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center mb-4 text-cyan-400 shadow-inner">
            <Camera className="w-8 h-8" />
          </div>

          <h3 className="text-lg font-bold text-white mb-2">
            Optical Sensor Inactive
          </h3>
          <p className="text-sm text-slate-400 mb-6 leading-relaxed">
            Activate the camera to enable live visual capture, spatial landmark
            registration, and acoustic target aiming guidance.
          </p>

          {error && (
            <div
              role="alert"
              className="w-full mb-4 p-3 rounded-xl bg-rose-950/60 border border-rose-800 text-xs text-rose-300 flex items-center gap-2 text-left"
            >
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          <Button
            variant="tactile"
            size="lg"
            onClick={onStart}
            leftIcon={<Camera className="w-5 h-5" />}
            aria-label="Activate camera video feed (Press C)"
          >
            Start Camera (C)
          </Button>
        </div>
      )}
    </div>
  );
};

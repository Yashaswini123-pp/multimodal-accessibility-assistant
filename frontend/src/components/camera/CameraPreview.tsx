import { acousticAimingEngine } from '../../services/audio/acousticAiming';
import { recordStableSightings } from '../../services/observationMemory';
import React, { useRef, useEffect, useState } from 'react';
import { detectYoloObjects } from '../../services/edge-ai/yoloDetector';
import type { YoloDetection } from '../../services/edge-ai/yoloDetector';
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

  const [liveTarget, setLiveTarget] = useState('bottle');
  const [liveAiming, setLiveAiming] = useState(false);
  const [liveAimStatus, setLiveAimStatus] = useState('Ready');
  const liveAimTargetRef = useRef<string | null>(null);

  const toggleLiveAiming = () => {
    if (liveAimTargetRef.current) {
      liveAimTargetRef.current = null;
      setLiveAiming(false);
      setLiveAimStatus('Aiming stopped');
    } else {
      liveAimTargetRef.current = liveTarget;
      setLiveAiming(true);
      setLiveAimStatus('Searching for ' + liveTarget);
      acousticAimingEngine.playFeedbackTone('click');
    }
  };
  const [detections, setDetections] = useState<YoloDetection[]>([]);
const [aiStatus, setAiStatus] = useState('Standby');

useEffect(() => {
  if (!isStreaming) { liveAimTargetRef.current = null; setLiveAiming(false); setLiveAimStatus('Ready');
    setDetections([]);
    setAiStatus('Standby');
    return;
  }

  let cancelled = false; let previousMemoryLabels = new Set<string>(); const lastSpoken = new Map<string, number>();
  let timer: ReturnType<typeof setTimeout>;

  setAiStatus('Loading AI model...');

  const detect = async () => {
    if (cancelled) return;

    const video = videoRef.current;

    if (video && video.readyState >= 2) {
      try {
        const results = await detectYoloObjects(video);

        if (cancelled) return;

        setDetections(results);

        // Live camera-relative acoustic aiming
        const target = liveAimTargetRef.current;

        if (target) {
          const matches = results.filter(item =>
            item.label.toLowerCase() === target.toLowerCase() &&
            item.confidence >= 0.40
          );

          if (matches.length === 1 && video.videoWidth > 0) {
            const item = matches[0];
            const centerX = item.box[0] + item.box[2] / 2;

            let pan = (centerX / video.videoWidth) * 2 - 1;

            if (facingMode === 'user') {
              pan = -pan;
            }

            pan = Math.max(-1, Math.min(1, pan));

            if (Number.isFinite(pan)) {
              const centered = Math.abs(pan) <= 0.15;

              setLiveAimStatus(
                centered
                  ? 'Target centered'
                  : pan < 0
                    ? 'Target on left'
                    : 'Target on right'
              );

              acousticAimingEngine.playLiveAimingCue(pan);
            }
          } else {
            setLiveAimStatus(
              matches.length > 1
                ? 'Multiple targets - aiming paused'
                : 'Target not visible'
            );
          }
        } previousMemoryLabels = recordStableSightings(results, previousMemoryLabels);

          // Automatic object voice announcements
          if (!liveAimTargetRef.current && 'speechSynthesis' in window) {
            const now = Date.now();
            const synth = window.speechSynthesis;

            const labels = [...new Set(
              results
                .filter(item => item.confidence >= 0.40)
                .map(item => item.label)
            )];

            const fresh = labels.filter(
              label => now - (lastSpoken.get(label) ?? 0) > 10000
            );

            if (fresh.length > 0 && !synth.speaking && !synth.pending) {
              const selected = fresh.slice(0, 3);
              const speech = new SpeechSynthesisUtterance(
                'Possible objects: ' + selected.join(', ')
              );

              speech.lang = 'en-IN';
              speech.rate = 0.95;
              speech.volume = 1;

              selected.forEach(label => lastSpoken.set(label, now));
              synth.speak(speech);
            }
          }
        setAiStatus('AI Detection Active');
      } catch (error) {
        if (cancelled) return;

        previousMemoryLabels.clear(); console.error('YOLO detection failed:', error);
        setDetections([]);
        setAiStatus('AI Detection Error'); setLiveAimStatus('Detection unavailable');
      }
    }

    if (!cancelled) {
      timer = setTimeout(detect, 500);
    }
  };

  void detect();

  return () => {
    cancelled = true;
    clearTimeout(timer);
  };
}, [isStreaming, stream, facingMode]);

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

          <div className="absolute top-12 right-3 z-30 max-w-[190px] p-3 rounded-xl bg-slate-950/90 border border-cyan-700 space-y-2">

  <label htmlFor="live-aim-target" className="block text-xs font-bold text-cyan-300">
    Live Acoustic Aiming
  </label>

  <select
    id="live-aim-target"
    value={liveTarget}
    disabled={liveAiming}
    onChange={event => setLiveTarget(event.target.value)}
    className="w-full p-2 rounded bg-slate-800 text-white text-xs"
  >
    <option value="bottle">Bottle</option>
    <option value="cell phone">Mobile phone</option>
    <option value="book">Book</option>
    <option value="cup">Cup</option>
    <option value="chair">Chair</option>
    <option value="person">Person</option>
  </select>

  <button
    type="button"
    onClick={toggleLiveAiming}
    className="w-full p-2 rounded bg-cyan-700 text-white text-xs font-bold"
  >
    {liveAiming ? 'Stop Aiming' : 'Start Aiming'}
  </button>

  <p role="status" className="text-xs text-amber-300">
    {liveAimStatus}
  </p>

  <p className="text-[10px] text-slate-300">
    Camera-relative direction only.
  </p>
</div>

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
              <span className="text-cyan-300">
  {aiStatus}
</span>

<div className="mt-2 text-white">
  {detections.length > 0 ? (
    detections.map((object, index) => (
      <div key={index}>
        {object.label} - {Math.round(object.confidence * 100)}%
      </div>
    ))
  ) : (
    <span>No objects detected</span>
  )}
</div>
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




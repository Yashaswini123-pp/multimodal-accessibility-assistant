import React, { useRef } from 'react';
import { CameraPreview } from '../components/camera/CameraPreview';
import { CameraControls } from '../components/camera/CameraControls';
import { VoiceController } from '../components/voice/VoiceController';
import { CommandInput } from '../components/voice/CommandInput';
import { Card } from '../components/common/Card';
import { StatusBadge } from '../components/common/StatusBadge';
import { useCamera } from '../hooks/useCamera';
import { useMicrophone } from '../hooks/useMicrophone';
import { useAcousticAiming } from '../hooks/useAcousticAiming';
import { useAccessibility } from '../hooks/useAccessibility';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { Volume2, Cpu, Sparkles } from 'lucide-react';
import { Button } from '../components/common/Button';

export const LiveAssistancePage: React.FC = () => {
  const camera = useCamera();
  const mic = useMicrophone();
  const { announce } = useAccessibility();
  const { health } = useSystemStatus();

  // Test aiming guidance calibration hook
  const { testAimingTone } = useAcousticAiming(null);
  const commandInputRef = useRef<HTMLInputElement>(null);

  const handleCommandSubmit = (command: string) => {
    // Acknowledge command and explain pipeline state truthfully without faking detections
    announce(`Received command: "${command}". Optical sensory feed active. Edge-AI model is currently in standby awaiting Member 2 link.`, 'polite');
  };

  return (
    <div className="space-y-6">
      {/* Top Banner with Sensory State */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl bg-slate-900 border border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white">Live Assistance & Acoustic Guidance</h2>
          <p className="text-xs text-slate-400">
            Real-time camera observation, directional audio beacon aiming, and voice control
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge
            status={camera.isStreaming ? 'active' : 'inactive'}
            label={camera.isStreaming ? 'Camera Feed Live' : 'Camera Idle'}
          />
          <StatusBadge
            status={mic.isListening ? 'active' : 'inactive'}
            label={mic.isListening ? 'Mic Active' : 'Mic Muted'}
          />
        </div>
      </div>

      {/* Main Grid: Left Video Feed & Reticle / Right Voice & Command Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Live Camera & Optical Reticle (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <CameraPreview
            stream={camera.stream}
            isStreaming={camera.isStreaming}
            fps={camera.fps}
            facingMode={camera.facingMode}
            error={camera.error}
            onStart={camera.startCamera}
            onStop={camera.stopCamera}
            onSwitchFacing={camera.switchCameraFacing}
          />

          <CameraControls
            isStreaming={camera.isStreaming}
            devices={camera.devices}
            selectedDeviceId={camera.selectedDeviceId}
            isTorchOn={camera.isTorchOn}
            facingMode={camera.facingMode}
            onToggleCamera={camera.toggleCamera}
            onSwitchFacing={camera.switchCameraFacing}
            onToggleTorch={camera.toggleTorch}
            onSelectDevice={camera.selectDevice}
          />

          {/* Acoustic Guidance Calibration Card */}
          <Card
            title="Acoustic Aiming Audio Calibration"
            subtitle="Verify stereo spatial audio cues for directional guidance"
          >
            <div className="space-y-3">
              <p className="text-xs text-slate-400 leading-relaxed">
                Test the directional acoustic beacon chimes used to guide the user towards targets.
                Stereo headphones are strongly recommended for spatial binaural perception.
              </p>

              <div className="flex flex-wrap items-center gap-2 pt-1">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => testAimingTone(-0.8, false)}
                  leftIcon={<Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
                  aria-label="Test left acoustic aim cue"
                >
                  Test Left (-80°)
                </Button>

                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => testAimingTone(0.0, true)}
                  leftIcon={<Sparkles className="w-3.5 h-3.5 text-emerald-400" />}
                  aria-label="Test center target lock sound"
                >
                  Test Center (Target Lock)
                </Button>

                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => testAimingTone(0.8, false)}
                  leftIcon={<Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
                  aria-label="Test right acoustic aim cue"
                >
                  Test Right (+80°)
                </Button>
              </div>
            </div>
          </Card>
        </div>

        {/* Right Column: Voice Controller & Accessible Text Input (5 cols) */}
        <div className="lg:col-span-5 space-y-4">
          <VoiceController
            isListening={mic.isListening}
            isSpeechAvailable={mic.isSpeechAvailable}
            transcript={mic.transcript}
            interimTranscript={mic.interimTranscript}
            audioLevel={mic.audioLevel}
            error={mic.error}
            onToggleMicrophone={mic.toggleMicrophone}
            onClearTranscript={mic.clearTranscript}
          />

          <CommandInput
            ref={commandInputRef}
            onSendCommand={handleCommandSubmit}
          />

          {/* Edge-AI Pipeline Integration Card */}
          <Card
            title="Edge-AI Inference Pipeline (Member 2)"
            subtitle="Direct adapter interface status"
          >
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                  <Cpu className="w-4 h-4 text-cyan-400" />
                  <span>Adapter: StandbyEdgeAiAdapter</span>
                </span>
                <StatusBadge status={health.edgeAi} label={health.edgeAi} />
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">
                The optical canvas and camera frame pull API (<code className="text-cyan-300 font-mono">captureFrame()</code>) are ready.
                When Member 2 connects the local detection model (WebGPU / ONNX / TFLite), real-time bounding boxes will stream straight into the acoustic aiming HUD.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

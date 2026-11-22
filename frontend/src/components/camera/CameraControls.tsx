import React from 'react';
import { Camera, CameraOff, RefreshCw, Zap, ZapOff } from 'lucide-react';
import { Button } from '../common/Button';
import { CameraDeviceInfo } from '../../services/camera/cameraStreamService';

interface CameraControlsProps {
  isStreaming: boolean;
  devices: CameraDeviceInfo[];
  selectedDeviceId: string;
  isTorchOn: boolean;
  facingMode: 'environment' | 'user';
  onToggleCamera: () => void;
  onSwitchFacing: () => void;
  onToggleTorch: () => void;
  onSelectDevice: (deviceId: string) => void;
}

export const CameraControls: React.FC<CameraControlsProps> = ({
  isStreaming,
  devices,
  selectedDeviceId,
  isTorchOn,
  facingMode: _facingMode,
  onToggleCamera,
  onSwitchFacing,
  onToggleTorch,
  onSelectDevice
}) => {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 p-4 rounded-xl bg-slate-900 border border-slate-800">
      {/* Primary Camera Toggle */}
      <div className="flex items-center gap-2">
        <Button
          variant={isStreaming ? 'danger' : 'primary'}
          size="md"
          onClick={onToggleCamera}
          leftIcon={isStreaming ? <CameraOff className="w-5 h-5" /> : <Camera className="w-5 h-5" />}
          aria-label={isStreaming ? 'Stop camera feed (Hotkey C)' : 'Start camera feed (Hotkey C)'}
        >
          {isStreaming ? 'Stop Camera (C)' : 'Start Camera (C)'}
        </Button>

        {isStreaming && (
          <Button
            variant="secondary"
            size="md"
            onClick={onSwitchFacing}
            leftIcon={<RefreshCw className="w-4 h-4 text-cyan-400" />}
            aria-label="Flip between environment and front cameras"
            title="Switch Camera Facing"
          >
            Flip
          </Button>
        )}
      </div>

      {/* Auxiliary Hardware Controls */}
      <div className="flex items-center gap-2">
        {/* Flashlight / Torch */}
        {isStreaming && (
          <Button
            variant="secondary"
            size="md"
            onClick={onToggleTorch}
            aria-label={isTorchOn ? 'Turn off camera flashlight' : 'Turn on camera flashlight for dark rooms'}
            aria-pressed={isTorchOn}
            leftIcon={
              isTorchOn ? (
                <Zap className="w-4 h-4 text-amber-400 fill-amber-400" />
              ) : (
                <ZapOff className="w-4 h-4 text-slate-400" />
              )
            }
          >
            Torch
          </Button>
        )}

        {/* Device selector if multiple cameras detected */}
        {devices.length > 1 && (
          <div className="flex items-center gap-1.5">
            <label htmlFor="camera-select" className="sr-only">
              Select Optical Input Device
            </label>
            <select
              id="camera-select"
              value={selectedDeviceId}
              onChange={(e) => onSelectDevice(e.target.value)}
              className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 text-sm font-medium focus:ring-2 focus:ring-amber-400 focus:outline-none"
              aria-label="Select optical camera hardware"
            >
              <option value="">Default Camera</option>
              {devices.map((device) => (
                <option key={device.deviceId} value={device.deviceId}>
                  {device.label}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>
    </div>
  );
};

import { useState, useEffect, useCallback, useRef } from 'react';
import { cameraStreamService, CameraDeviceInfo } from '../services/camera/cameraStreamService';
import { useSystemStatus } from './useSystemStatus';
import { useAccessibility } from './useAccessibility';

export const useCamera = () => {
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [devices, setDevices] = useState<CameraDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>('');
  const [facingMode, setFacingMode] = useState<'environment' | 'user'>('environment');
  const [isTorchOn, setIsTorchOn] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [fps, setFps] = useState<number>(0);

  const { updateHardwareState } = useSystemStatus();
  const { announce, playFeedbackTone } = useAccessibility();

  const frameCountRef = useRef<number>(0);
  const lastFpsCalcRef = useRef<number>(performance.now());
  const animationFrameRef = useRef<number | null>(null);

  // Load available camera devices
  const refreshDevices = useCallback(async () => {
    try {
      const devList = await cameraStreamService.getAvailableCameras();
      setDevices(devList);
    } catch {
      // Ignore enumeration issues
    }
  }, []);

  useEffect(() => {
    refreshDevices();
  }, [refreshDevices]);

  // Measure camera frame render rate
  useEffect(() => {
    if (!isStreaming) {
      setFps(0);
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
      return;
    }

    const countFrames = () => {
      frameCountRef.current++;
      const now = performance.now();
      if (now - lastFpsCalcRef.current >= 1000) {
        setFps(frameCountRef.current);
        frameCountRef.current = 0;
        lastFpsCalcRef.current = now;
      }
      animationFrameRef.current = requestAnimationFrame(countFrames);
    };

    animationFrameRef.current = requestAnimationFrame(countFrames);

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [isStreaming]);

  const startCamera = useCallback(
    async (deviceId?: string) => {
      setError(null);
      try {
        const newStream = await cameraStreamService.startStream(deviceId || selectedDeviceId);
        setStream(newStream);
        setIsStreaming(true);
        setFacingMode(cameraStreamService.getFacingMode());
        setIsTorchOn(cameraStreamService.isTorchActive());
        updateHardwareState('camera', 'active');
        playFeedbackTone('success');
        announce('Camera activated. Live optical feed active.', 'polite');
        await refreshDevices();
      } catch (err: unknown) {
        const errorMsg = err instanceof Error ? err.message : 'Camera access failed';
        const isDenied =
          (err instanceof DOMException && err.name === 'NotAllowedError') ||
          (err instanceof Error && (err.name === 'NotAllowedError' || err.message.toLowerCase().includes('permission')));
        setError(isDenied ? 'Camera permission was denied. Please allow camera permissions in browser settings.' : errorMsg);
        setIsStreaming(false);
        updateHardwareState('camera', isDenied ? 'permission_denied' : 'error');
        playFeedbackTone('warning');
        announce(isDenied ? 'Camera permission was denied.' : `Camera error: ${errorMsg}`, 'assertive');
      }
    },
    [selectedDeviceId, updateHardwareState, playFeedbackTone, announce, refreshDevices]
  );

  const stopCamera = useCallback(() => {
    cameraStreamService.stopStream();
    setStream(null);
    setIsStreaming(false);
    setIsTorchOn(false);
    setFps(0);
    updateHardwareState('camera', 'inactive');
    playFeedbackTone('click');
    announce('Camera stopped.', 'polite');
  }, [updateHardwareState, playFeedbackTone, announce]);

  const toggleCamera = useCallback(() => {
    if (isStreaming) {
      stopCamera();
    } else {
      startCamera();
    }
  }, [isStreaming, stopCamera, startCamera]);

  const switchCameraFacing = useCallback(async () => {
    try {
      const newStream = await cameraStreamService.switchFacingMode();
      setStream(newStream);
      setFacingMode(cameraStreamService.getFacingMode());
      setIsTorchOn(false);
      const modeLabel = cameraStreamService.getFacingMode() === 'environment' ? 'rear room-facing' : 'front user-facing';
      announce(`Switched to ${modeLabel} camera.`, 'polite');
      playFeedbackTone('click');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to switch camera';
      setError(msg);
      announce(msg, 'assertive');
    }
  }, [announce, playFeedbackTone]);

  const toggleTorch = useCallback(async () => {
    const active = await cameraStreamService.toggleTorch();
    setIsTorchOn(active);
    announce(active ? 'Camera flashlight on.' : 'Camera flashlight off.', 'polite');
    playFeedbackTone('click');
  }, [announce, playFeedbackTone]);

  const selectDevice = useCallback(
    async (deviceId: string) => {
      setSelectedDeviceId(deviceId);
      if (isStreaming) {
        await startCamera(deviceId);
      }
    },
    [isStreaming, startCamera]
  );

  return {
    isStreaming,
    stream,
    devices,
    selectedDeviceId,
    facingMode,
    isTorchOn,
    error,
    fps,
    startCamera,
    stopCamera,
    toggleCamera,
    switchCameraFacing,
    toggleTorch,
    selectDevice,
    refreshDevices
  };
};

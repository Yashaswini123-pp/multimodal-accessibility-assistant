import { describe, it, expect, beforeEach } from 'vitest';
import { CameraStreamService } from '../services/camera/cameraStreamService';

describe('CameraStreamService', () => {
  let service: CameraStreamService;

  beforeEach(() => {
    service = CameraStreamService.getInstance();
  });

  it('maintains a singleton instance', () => {
    const second = CameraStreamService.getInstance();
    expect(service).toBe(second);
  });

  it('defaults to environment facing mode for room exploration', () => {
    expect(service.getFacingMode()).toBe('environment');
  });

  it('reports torch state false when inactive', () => {
    expect(service.isTorchActive()).toBe(false);
  });

  it('handles getAvailableCameras gracefully when navigator.mediaDevices is absent', async () => {
    const cameras = await service.getAvailableCameras();
    expect(Array.isArray(cameras)).toBe(true);
  });

  it('stops stream cleanly without errors', () => {
    expect(() => service.stopStream()).not.toThrow();
    expect(service.getActiveStream()).toBeNull();
  });
});

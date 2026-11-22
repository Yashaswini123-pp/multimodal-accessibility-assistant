/**
 * Camera Stream Service
 * 
 * Manages live video capture from user camera devices via MediaDevices API.
 * Provides clean frame streams and camera controls for visually impaired autonomy.
 */

export interface CameraDeviceInfo {
  deviceId: string;
  label: string;
}

export class CameraStreamService {
  private static instance: CameraStreamService;
  private currentStream: MediaStream | null = null;
  private currentDeviceId: string | null = null;
  private facingMode: 'environment' | 'user' = 'environment';
  private isTorchOn: boolean = false;

  private constructor() {}

  public static getInstance(): CameraStreamService {
    if (!CameraStreamService.instance) {
      CameraStreamService.instance = new CameraStreamService();
    }
    return CameraStreamService.instance;
  }

  public async getAvailableCameras(): Promise<CameraDeviceInfo[]> {
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.enumerateDevices) {
      return [];
    }
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      return devices
        .filter((d) => d.kind === 'videoinput')
        .map((d, index) => ({
          deviceId: d.deviceId,
          label: d.label || `Camera ${index + 1} (${d.deviceId.slice(0, 5)})`
        }));
    } catch {
      return [];
    }
  }

  public async startStream(deviceId?: string): Promise<MediaStream> {
    this.stopStream();

    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      throw new Error('MediaDevices API is not supported in this browser environment.');
    }

    const constraints: MediaStreamConstraints = {
      video: deviceId
        ? { deviceId: { exact: deviceId } }
        : {
            facingMode: { ideal: this.facingMode },
            width: { ideal: 1280 },
            height: { ideal: 720 },
            frameRate: { ideal: 30 }
          },
      audio: false
    };

    const stream = await navigator.mediaDevices.getUserMedia(constraints);
    this.currentStream = stream;
    this.currentDeviceId = deviceId || null;
    return stream;
  }

  public stopStream(): void {
    if (this.currentStream) {
      this.currentStream.getTracks().forEach((track) => {
        track.stop();
      });
      this.currentStream = null;
    }
    this.isTorchOn = false;
  }

  public getActiveStream(): MediaStream | null {
    return this.currentStream;
  }

  public async switchFacingMode(): Promise<MediaStream> {
    this.facingMode = this.facingMode === 'environment' ? 'user' : 'environment';
    return this.startStream();
  }

  public getFacingMode(): 'environment' | 'user' {
    return this.facingMode;
  }

  public getCurrentDeviceId(): string | null {
    return this.currentDeviceId;
  }

  public async toggleTorch(): Promise<boolean> {
    if (!this.currentStream) return false;
    const track = this.currentStream.getVideoTracks()[0];
    if (!track) return false;

    // Torch constraint check
    const capabilities = track.getCapabilities ? (track.getCapabilities() as { torch?: boolean }) : {};
    if (!capabilities.torch) {
      return false;
    }

    try {
      this.isTorchOn = !this.isTorchOn;
      await (track as MediaStreamTrack & { applyConstraints: (c: unknown) => Promise<void> }).applyConstraints({
        advanced: [{ torch: this.isTorchOn }]
      });
      return this.isTorchOn;
    } catch {
      return false;
    }
  }

  public isTorchActive(): boolean {
    return this.isTorchOn;
  }

  /**
   * Helper for Member 2's Edge-AI module to capture current video frame
   */
  public async captureFrame(videoElement: HTMLVideoElement): Promise<ImageBitmap | null> {
    if (!videoElement || videoElement.videoWidth === 0) return null;
    try {
      return await createImageBitmap(videoElement);
    } catch {
      return null;
    }
  }
}

export const cameraStreamService = CameraStreamService.getInstance();

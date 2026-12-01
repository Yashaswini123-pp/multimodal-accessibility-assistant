import { AcousticAimingVector } from '../../types';

/**
 * Acoustic Aiming Guidance Audio Engine
 * 
 * Generates directional acoustic cues using Web Audio API:
 * - Stereo panning matches target azimuth (-1.0 to +1.0)
 * - Pitch/Pulse rate matches angular accuracy and proximity
 * - Harmonious lock chime when target is centered within tolerance
 */
export class AcousticAimingEngine {
  private static instance: AcousticAimingEngine;
  private ctx: AudioContext | null = null;
  private isEnabled: boolean = true;
  private volume: number = 0.5;
  private isLoopRunning: boolean = false;
  private currentVector: AcousticAimingVector | null = null;
  private lastPulseTime: number = 0;

  private constructor() {}

  public static getInstance(): AcousticAimingEngine {
    if (!AcousticAimingEngine.instance) {
      AcousticAimingEngine.instance = new AcousticAimingEngine();
    }
    return AcousticAimingEngine.instance;
  }

  private initAudioContext(): AudioContext | null {
    if (!this.ctx && typeof window !== 'undefined') {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (AudioCtx) {
        this.ctx = new AudioCtx();
      }
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  public setEnabled(enabled: boolean): void {
    this.isEnabled = enabled;
    if (!enabled) {
      this.currentVector = null;
    }
  }

  public setVolume(volume: number): void {
    this.volume = Math.max(0, Math.min(1, volume));
  }

  /**
   * Play a short tactile confirmation tone (e.g. on button press or activation)
   */
  public playFeedbackTone(type: 'click' | 'success' | 'warning' | 'lock'): void {
    if (!this.isEnabled) return;
    const ctx = this.initAudioContext();
    if (!ctx) return;

    try {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const now = ctx.currentTime;

      let freq = 440;
      let duration = 0.08;

      if (type === 'click') {
        freq = 600;
        duration = 0.04;
      } else if (type === 'success') {
        freq = 880;
        duration = 0.12;
      } else if (type === 'warning') {
        freq = 280;
        duration = 0.15;
      } else if (type === 'lock') {
        freq = 1046.5; // C6 high bell
        duration = 0.2;
      }

      osc.type = type === 'lock' ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(freq, now);

      gain.gain.setValueAtTime(this.volume * 0.4, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + duration);

      osc.connect(gain);
      gain.connect(ctx.destination);

      osc.start(now);
      osc.stop(now + duration);
    } catch {
      // Audio autoplay policy fallback
    }
  }

  /**
   * Update aiming vector from Edge-AI or Spatial Memory
   */
  public updateAimingVector(vector: AcousticAimingVector | null): void {
    this.currentVector = vector;
    if (vector && !this.isLoopRunning && this.isEnabled) {
      this.startAimingLoop();
    }
  }

  private startAimingLoop(): void {
    if (this.isLoopRunning) return;
    this.isLoopRunning = true;

    const tick = () => {
      if (!this.isEnabled || !this.currentVector) {
        this.isLoopRunning = false;
        return;
      }

      const now = performance.now();
      const absAzimuth = Math.abs(this.currentVector.azimuth);
      // Closer to center = faster pulse rate (150ms when centered, 800ms when off-target)
      const pulseInterval = Math.max(120, 150 + absAzimuth * 650);

      if (now - this.lastPulseTime >= pulseInterval) {
        this.lastPulseTime = now;
        this.emitAimingPulse(this.currentVector);
      }

      requestAnimationFrame(tick);
    };

    requestAnimationFrame(tick);
  }

  public playLiveAimingCue(azimuth: number): void {
    if (!this.isEnabled || !Number.isFinite(azimuth)) return;

    const pan = Math.max(-1, Math.min(1, azimuth));

    this.emitAimingPulse({
      azimuth: pan,
      isTargetLocked: Math.abs(pan) <= 0.15
    });
  }

  private emitAimingPulse(vector: Pick<AcousticAimingVector, 'azimuth' | 'isTargetLocked'>): void {
    const ctx = this.initAudioContext();
    if (!ctx) return;

    try {
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      // Spatial stereo panning if supported
      let panner: StereoPannerNode | null = null;
      if (typeof ctx.createStereoPanner === 'function') {
        panner = ctx.createStereoPanner();
        // Clamped azimuth between -1 (full left) and 1 (full right)
        panner.pan.setValueAtTime(Math.max(-1, Math.min(1, vector.azimuth)), now);
      }

      // Base frequency: higher pitch when locked or dead center
      const baseFreq = vector.isTargetLocked ? 1046.5 : 440 + (1 - Math.abs(vector.azimuth)) * 300;
      osc.frequency.setValueAtTime(baseFreq, now);
      osc.type = vector.isTargetLocked ? 'triangle' : 'sine';

      const duration = vector.isTargetLocked ? 0.15 : 0.06;
      gain.gain.setValueAtTime(this.volume * 0.35, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + duration);

      if (panner) {
        osc.connect(panner);
        panner.connect(gain);
      } else {
        osc.connect(gain);
      }

      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + duration);
    } catch {
      // Audio context error handling
    }
  }
}

export const acousticAimingEngine = AcousticAimingEngine.getInstance();


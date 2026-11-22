/**
 * Speech Announcer Service
 * 
 * Accessible screen-reader and auditory feedback using browser Web Speech API.
 * Designed to provide low-latency, non-blocking spoken updates to visually impaired users.
 */
export class SpeechAnnouncer {
  private static instance: SpeechAnnouncer;
  private isAvailable: boolean = false;
  private currentUtterance: SpeechSynthesisUtterance | null = null;
  private enabled: boolean = true;
  private rate: number = 1.0;
  private pitch: number = 1.0;
  private volume: number = 1.0;

  private constructor() {
    this.isAvailable = typeof window !== 'undefined' && 'speechSynthesis' in window;
  }

  public static getInstance(): SpeechAnnouncer {
    if (!SpeechAnnouncer.instance) {
      SpeechAnnouncer.instance = new SpeechAnnouncer();
    }
    return SpeechAnnouncer.instance;
  }

  public setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    if (!enabled) {
      this.stop();
    }
  }

  public setConfig(rate: number, pitch: number, volume: number): void {
    this.rate = Math.max(0.5, Math.min(2.0, rate));
    this.pitch = Math.max(0.5, Math.min(1.5, pitch));
    this.volume = Math.max(0.0, Math.min(1.0, volume));
  }

  /**
   * Speak an auditory announcement.
   * @param text Message to speak
   * @param interrupt If true, cancels ongoing speech immediately for high-priority alerts
   */
  public speak(text: string, interrupt: boolean = false): void {
    if (!this.isAvailable || !this.enabled || !text.trim()) {
      return;
    }

    try {
      if (interrupt) {
        window.speechSynthesis.cancel();
      }

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = this.rate;
      utterance.pitch = this.pitch;
      utterance.volume = this.volume;

      // Select default voice or prefer English clean speech
      const voices = window.speechSynthesis.getVoices();
      const preferredVoice = voices.find(v => v.lang.startsWith('en') && !v.localService) || voices[0];
      if (preferredVoice) {
        utterance.voice = preferredVoice;
      }

      this.currentUtterance = utterance;
      window.speechSynthesis.speak(utterance);
    } catch {
      // Graceful fallback if speech synthesis throws or is blocked
    }
  }

  public stop(): void {
    if (this.isAvailable) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // Ignore
      }
    }
    this.currentUtterance = null;
  }

  public getCurrentUtterance(): SpeechSynthesisUtterance | null {
    return this.currentUtterance;
  }
}

export const speechAnnouncer = SpeechAnnouncer.getInstance();

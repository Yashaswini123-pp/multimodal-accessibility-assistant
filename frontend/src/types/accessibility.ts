export type ContrastMode = 'standard' | 'high-contrast-yellow' | 'high-contrast-white';

export type FontScale = 'normal' | 'large' | 'xlarge';

export type SpeechVerbosity = 'concise' | 'detailed';

export interface AccessibilitySettings {
  contrastMode: ContrastMode;
  fontScale: FontScale;
  screenReaderAudioEnabled: boolean;
  acousticAimingCuesEnabled: boolean;
  speechRate: number; // 0.8 to 2.0
  speechPitch: number; // 0.8 to 1.5
  speechVerbosity: SpeechVerbosity;
  soundVolume: number; // 0.0 to 1.0
  hapticFeedbackEnabled: boolean;
}

export interface AnnouncementMessage {
  id: string;
  text: string;
  priority: 'polite' | 'assertive';
  timestamp: number;
}

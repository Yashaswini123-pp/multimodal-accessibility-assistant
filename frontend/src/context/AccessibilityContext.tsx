import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  AccessibilitySettings,
  AnnouncementMessage
} from '../types';
import { speechAnnouncer } from '../services/audio/speechAnnouncer';
import { acousticAimingEngine } from '../services/audio/acousticAiming';

interface AccessibilityContextType {
  settings: AccessibilitySettings;
  announcements: AnnouncementMessage[];
  updateSettings: (partial: Partial<AccessibilitySettings>) => void;
  announce: (text: string, priority?: 'polite' | 'assertive') => void;
  playFeedbackTone: (type: 'click' | 'success' | 'warning' | 'lock') => void;
  stopAudio: () => void;
}

const DEFAULT_SETTINGS: AccessibilitySettings = {
  contrastMode: 'standard',
  fontScale: 'normal',
  screenReaderAudioEnabled: true,
  acousticAimingCuesEnabled: true,
  speechRate: 1.0,
  speechPitch: 1.0,
  speechVerbosity: 'concise',
  soundVolume: 0.6,
  hapticFeedbackEnabled: true
};

const AccessibilityContext = createContext<AccessibilityContextType | undefined>(undefined);

export const AccessibilityProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [settings, setSettings] = useState<AccessibilitySettings>(() => {
    try {
      const saved = localStorage.getItem('access_assist_settings');
      return saved ? { ...DEFAULT_SETTINGS, ...JSON.parse(saved) } : DEFAULT_SETTINGS;
    } catch {
      return DEFAULT_SETTINGS;
    }
  });

  const [announcements, setAnnouncements] = useState<AnnouncementMessage[]>([]);

  // Sync settings with audio services and HTML root attributes
  useEffect(() => {
    try {
      localStorage.setItem('access_assist_settings', JSON.stringify(settings));
    } catch {
      // Storage quota or private mode fallback
    }

    speechAnnouncer.setEnabled(settings.screenReaderAudioEnabled);
    speechAnnouncer.setConfig(settings.speechRate, settings.speechPitch, settings.soundVolume);

    acousticAimingEngine.setEnabled(settings.acousticAimingCuesEnabled);
    acousticAimingEngine.setVolume(settings.soundVolume);

    // Apply high-contrast and font-scaling classes to document root
    const root = document.documentElement;
    root.classList.remove('contrast-yellow', 'contrast-white', 'text-scale-large', 'text-scale-xlarge');

    if (settings.contrastMode === 'high-contrast-yellow') {
      root.classList.add('contrast-yellow');
    } else if (settings.contrastMode === 'high-contrast-white') {
      root.classList.add('contrast-white');
    }

    if (settings.fontScale === 'large') {
      root.classList.add('text-scale-large');
    } else if (settings.fontScale === 'xlarge') {
      root.classList.add('text-scale-xlarge');
    }
  }, [settings]);

  const updateSettings = useCallback((partial: Partial<AccessibilitySettings>) => {
    setSettings((prev) => ({ ...prev, ...partial }));
  }, []);

  const announce = useCallback(
    (text: string, priority: 'polite' | 'assertive' = 'polite') => {
      if (!text.trim()) return;

      const newMsg: AnnouncementMessage = {
        id: `ann-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
        text,
        priority,
        timestamp: Date.now()
      };

      setAnnouncements((prev) => [...prev.slice(-4), newMsg]);

      // Voice synthesis speech
      if (settings.screenReaderAudioEnabled) {
        speechAnnouncer.speak(text, priority === 'assertive');
      }

      // Haptic pulse if supported on mobile
      if (settings.hapticFeedbackEnabled && typeof navigator !== 'undefined' && 'vibrate' in navigator) {
        try {
          navigator.vibrate(priority === 'assertive' ? [100, 50, 100] : 40);
        } catch {
          // Ignore vibration permission denials
        }
      }
    },
    [settings.screenReaderAudioEnabled, settings.hapticFeedbackEnabled]
  );

  const playFeedbackTone = useCallback(
    (type: 'click' | 'success' | 'warning' | 'lock') => {
      acousticAimingEngine.playFeedbackTone(type);
    },
    []
  );

  const stopAudio = useCallback(() => {
    speechAnnouncer.stop();
  }, []);

  return (
    <AccessibilityContext.Provider
      value={{
        settings,
        announcements,
        updateSettings,
        announce,
        playFeedbackTone,
        stopAudio
      }}
    >
      {children}
    </AccessibilityContext.Provider>
  );
};

export const useAccessibility = (): AccessibilityContextType => {
  const context = useContext(AccessibilityContext);
  if (!context) {
    throw new Error('useAccessibility must be used within an AccessibilityProvider');
  }
  return context;
};

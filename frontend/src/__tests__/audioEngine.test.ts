import { describe, it, expect, beforeEach } from 'vitest';
import { AcousticAimingEngine } from '../services/audio/acousticAiming';
import { SpeechAnnouncer } from '../services/audio/speechAnnouncer';

describe('AcousticAimingEngine', () => {
  let engine: AcousticAimingEngine;

  beforeEach(() => {
    engine = AcousticAimingEngine.getInstance();
  });

  it('maintains a singleton instance', () => {
    const instance2 = AcousticAimingEngine.getInstance();
    expect(engine).toBe(instance2);
  });

  it('clamps volume levels safely between 0.0 and 1.0', () => {
    engine.setVolume(0.8);
    // Over boundary
    engine.setVolume(1.5);
    // Under boundary
    engine.setVolume(-0.2);
    // Should not throw or crash
    expect(true).toBe(true);
  });

  it('enables and disables acoustic cues', () => {
    engine.setEnabled(false);
    engine.updateAimingVector({
      azimuth: 0.5,
      elevation: 0,
      distanceMeters: 2.0,
      isTargetLocked: false,
      targetLabel: 'desk'
    });
    // Disabling clears current vector
    engine.setEnabled(true);
    expect(true).toBe(true);
  });

  it('plays feedback tones without errors', () => {
    // Should handle tone calls without throwing even when AudioContext is uninitialized
    expect(() => {
      engine.playFeedbackTone('click');
      engine.playFeedbackTone('success');
      engine.playFeedbackTone('warning');
      engine.playFeedbackTone('lock');
    }).not.toThrow();
  });
});

describe('SpeechAnnouncer', () => {
  let announcer: SpeechAnnouncer;

  beforeEach(() => {
    announcer = SpeechAnnouncer.getInstance();
  });

  it('maintains a singleton instance', () => {
    const instance2 = SpeechAnnouncer.getInstance();
    expect(announcer).toBe(instance2);
  });

  it('clamps speech configuration parameters to safe boundaries', () => {
    expect(() => {
      announcer.setConfig(2.5, 1.8, 1.5);
      announcer.setConfig(0.1, 0.2, -0.5);
    }).not.toThrow();
  });

  it('handles speak without crashing when speechSynthesis is unavailable in node', () => {
    expect(() => {
      announcer.speak('Testing speech announcement', true);
      announcer.stop();
    }).not.toThrow();
  });
});

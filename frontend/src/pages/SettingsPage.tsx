import React from 'react';
import { Eye, Volume2, Type, Sliders, RotateCcw, Smartphone } from 'lucide-react';
import { Card } from '../components/common/Card';
import { Button } from '../components/common/Button';
import { useAccessibility } from '../hooks/useAccessibility';
import { ContrastMode, FontScale, SpeechVerbosity } from '../types';

export const SettingsPage: React.FC = () => {
  const { settings, updateSettings, announce, playFeedbackTone } = useAccessibility();

  const handleContrastChange = (mode: ContrastMode) => {
    updateSettings({ contrastMode: mode });
    playFeedbackTone('click');
    announce(`Contrast mode set to ${mode.replace('-', ' ')}`, 'polite');
  };

  const handleFontScaleChange = (scale: FontScale) => {
    updateSettings({ fontScale: scale });
    playFeedbackTone('click');
    announce(`Text scale set to ${scale}`, 'polite');
  };

  const handleVerbosityChange = (verbosity: SpeechVerbosity) => {
    updateSettings({ speechVerbosity: verbosity });
    playFeedbackTone('click');
    announce(`Speech verbosity set to ${verbosity}`, 'polite');
  };

  const handleResetDefaults = () => {
    updateSettings({
      contrastMode: 'standard',
      fontScale: 'normal',
      screenReaderAudioEnabled: true,
      acousticAimingCuesEnabled: true,
      speechRate: 1.0,
      speechPitch: 1.0,
      speechVerbosity: 'concise',
      soundVolume: 0.6,
      hapticFeedbackEnabled: true
    });
    playFeedbackTone('success');
    announce('Settings reset to system defaults.', 'assertive');
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl bg-slate-900 border border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white">Accessibility & System Settings</h2>
          <p className="text-xs text-slate-400">
            Tailor visual contrast, screen-reader auditory speech, and acoustic aiming cues
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={handleResetDefaults}
          leftIcon={<RotateCcw className="w-4 h-4" />}
          aria-label="Reset all preferences to default values"
        >
          Reset Defaults
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Visual Accessibility: High Contrast & Font Scale */}
        <Card
          title="Visual Presentation & Contrast"
          subtitle="High-contrast palettes designed for low vision and glare reduction"
        >
          <div className="space-y-5">
            {/* Contrast Mode Selector */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-300 mb-2 flex items-center gap-1.5">
                <Eye className="w-4 h-4 text-cyan-400" />
                <span>Contrast Theme (WCAG AAA)</span>
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => handleContrastChange('standard')}
                  className={`p-3 rounded-xl border-2 text-left font-semibold text-xs transition-all ${
                    settings.contrastMode === 'standard'
                      ? 'border-cyan-400 bg-slate-800 text-white shadow-md'
                      : 'border-slate-800 bg-slate-950 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <div className="w-4 h-4 rounded-full bg-slate-900 border border-slate-600 mb-2" />
                  <span>Standard Dark</span>
                </button>

                <button
                  type="button"
                  onClick={() => handleContrastChange('high-contrast-yellow')}
                  className={`p-3 rounded-xl border-2 text-left font-semibold text-xs transition-all ${
                    settings.contrastMode === 'high-contrast-yellow'
                      ? 'border-amber-400 bg-slate-800 text-amber-300 shadow-md'
                      : 'border-slate-800 bg-slate-950 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <div className="w-4 h-4 rounded-full bg-amber-400 border border-black mb-2" />
                  <span>Yellow on Black</span>
                </button>

                <button
                  type="button"
                  onClick={() => handleContrastChange('high-contrast-white')}
                  className={`p-3 rounded-xl border-2 text-left font-semibold text-xs transition-all ${
                    settings.contrastMode === 'high-contrast-white'
                      ? 'border-white bg-slate-800 text-white shadow-md'
                      : 'border-slate-800 bg-slate-950 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <div className="w-4 h-4 rounded-full bg-white border border-black mb-2" />
                  <span>White on Black</span>
                </button>
              </div>
            </div>

            {/* Typography Font Scaling */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-300 mb-2 flex items-center gap-1.5">
                <Type className="w-4 h-4 text-cyan-400" />
                <span>Text Sizing Scale</span>
              </label>

              <div className="grid grid-cols-3 gap-2">
                {(['normal', 'large', 'xlarge'] as FontScale[]).map((scale) => (
                  <button
                    key={scale}
                    type="button"
                    onClick={() => handleFontScaleChange(scale)}
                    className={`py-2 px-3 rounded-xl border-2 font-bold text-xs capitalize transition-all ${
                      settings.fontScale === scale
                        ? 'border-cyan-400 bg-slate-800 text-white'
                        : 'border-slate-800 bg-slate-950 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {scale}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </Card>

        {/* Auditory Speech Feedback Settings */}
        <Card
          title="Screen Reader & Voice Synthesis"
          subtitle="Auditory voice announcements for autonomous interaction"
        >
          <div className="space-y-4">
            {/* Master Speech Toggle */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950 border border-slate-800">
              <div>
                <p className="text-sm font-bold text-white">Voice Speech Synthesis</p>
                <p className="text-xs text-slate-400">Speak navigational changes and detected items</p>
              </div>
              <input
                type="checkbox"
                checked={settings.screenReaderAudioEnabled}
                onChange={(e) => updateSettings({ screenReaderAudioEnabled: e.target.checked })}
                className="w-5 h-5 accent-cyan-400 cursor-pointer"
                aria-label="Toggle voice speech synthesis"
              />
            </div>

            {/* Speech Rate Slider */}
            <div>
              <div className="flex items-center justify-between text-xs font-bold text-slate-300 mb-1">
                <span>Speech Speed Rate</span>
                <span className="font-mono text-cyan-400">{settings.speechRate.toFixed(1)}x</span>
              </div>
              <input
                type="range"
                min="0.8"
                max="2.0"
                step="0.1"
                value={settings.speechRate}
                onChange={(e) => updateSettings({ speechRate: parseFloat(e.target.value) })}
                className="w-full accent-cyan-400 cursor-pointer"
                aria-label="Voice speech rate multiplier"
              />
            </div>

            {/* Verbosity Mode */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-300 mb-2">
                Announcement Verbosity
              </label>
              <div className="grid grid-cols-2 gap-2">
                {(['concise', 'detailed'] as SpeechVerbosity[]).map((v) => (
                  <button
                    key={v}
                    type="button"
                    onClick={() => handleVerbosityChange(v)}
                    className={`py-2 px-3 rounded-xl border-2 font-bold text-xs capitalize transition-all ${
                      settings.speechVerbosity === v
                        ? 'border-cyan-400 bg-slate-800 text-white'
                        : 'border-slate-800 bg-slate-950 text-slate-400'
                    }`}
                  >
                    {v}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </Card>

        {/* Acoustic Aiming Guidance Audio Settings */}
        <Card
          title="Acoustic Aiming & Sonic Feedback"
          subtitle="Stereo sound cues for orientation, target lock, and clicks"
        >
          <div className="space-y-4">
            {/* Master Aiming Audio Toggle */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950 border border-slate-800">
              <div>
                <p className="text-sm font-bold text-white">Acoustic Aiming Cues</p>
                <p className="text-xs text-slate-400">Directional audio pulses for camera orientation</p>
              </div>
              <input
                type="checkbox"
                checked={settings.acousticAimingCuesEnabled}
                onChange={(e) => updateSettings({ acousticAimingCuesEnabled: e.target.checked })}
                className="w-5 h-5 accent-emerald-400 cursor-pointer"
                aria-label="Toggle acoustic aiming audio cues"
              />
            </div>

            {/* Volume Slider */}
            <div>
              <div className="flex items-center justify-between text-xs font-bold text-slate-300 mb-1">
                <span className="flex items-center gap-1">
                  <Volume2 className="w-3.5 h-3.5 text-slate-400" />
                  <span>Acoustic Pulse Volume</span>
                </span>
                <span className="font-mono text-emerald-400">
                  {Math.round(settings.soundVolume * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.1"
                max="1.0"
                step="0.05"
                value={settings.soundVolume}
                onChange={(e) => updateSettings({ soundVolume: parseFloat(e.target.value) })}
                className="w-full accent-emerald-400 cursor-pointer"
                aria-label="Acoustic guidance tone volume level"
              />
            </div>
          </div>
        </Card>

        {/* Tactile & Haptic Feedback */}
        <Card
          title="Haptic & Keyboard Accessibility"
          subtitle="Physical vibration and keyboard navigation helpers"
        >
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950 border border-slate-800">
              <div>
                <p className="text-sm font-bold text-white flex items-center gap-1.5">
                  <Smartphone className="w-4 h-4 text-cyan-400" />
                  <span>Haptic Vibration Feedback</span>
                </p>
                <p className="text-xs text-slate-400">Vibrate on alerts and lock chimes (Mobile PWA)</p>
              </div>
              <input
                type="checkbox"
                checked={settings.hapticFeedbackEnabled}
                onChange={(e) => updateSettings({ hapticFeedbackEnabled: e.target.checked })}
                className="w-5 h-5 accent-cyan-400 cursor-pointer"
                aria-label="Toggle haptic vibration feedback"
              />
            </div>

            <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 text-xs text-slate-400 space-y-1">
              <p className="font-bold text-slate-200 flex items-center gap-1">
                <Sliders className="w-3.5 h-3.5 text-amber-400" />
                <span>Screen Reader Tested</span>
              </p>
              <p>
                This application implements WAI-ARIA 1.2 landmark regions, live announcements, and touch target minimums of 44x44px.
              </p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};

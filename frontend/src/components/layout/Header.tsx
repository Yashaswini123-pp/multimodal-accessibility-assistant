import React from 'react';
import { Volume2, VolumeX, Eye, HelpCircle, Activity } from 'lucide-react';
import { useAccessibility } from '../../hooks/useAccessibility';
import { useSystemStatus } from '../../hooks/useSystemStatus';
import { Button } from '../common/Button';
import { StatusBadge } from '../common/StatusBadge';

interface HeaderProps {
  onOpenShortcuts: () => void;
  onOpenDiagnostics: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onOpenShortcuts,
  onOpenDiagnostics
}) => {
  const { settings, updateSettings, announce } = useAccessibility();
  const { health } = useSystemStatus();

  const toggleContrast = () => {
    let next: typeof settings.contrastMode = 'standard';
    if (settings.contrastMode === 'standard') next = 'high-contrast-yellow';
    else if (settings.contrastMode === 'high-contrast-yellow') next = 'high-contrast-white';
    else next = 'standard';

    updateSettings({ contrastMode: next });
    announce(`Contrast mode switched to ${next.replace('-', ' ')}`, 'polite');
  };

  const toggleAudio = () => {
    const next = !settings.screenReaderAudioEnabled;
    updateSettings({ screenReaderAudioEnabled: next });
    announce(next ? 'Auditory screen reader voice enabled' : 'Voice announcements disabled', 'assertive');
  };

  return (
    <header className="sticky top-0 z-40 bg-slate-950/95 border-b border-slate-800 backdrop-blur-md px-4 lg:px-8 py-3">
      {/* Skip to Main Content Link for Screen Readers & Keyboard users */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-amber-400 focus:text-slate-950 focus:font-black focus:rounded-lg focus:shadow-xl focus:ring-4 focus:ring-black"
      >
        Skip directly to main content (Press Enter)
      </a>

      <div className="max-w-7xl mx-auto flex items-center justify-between gap-4">
        {/* App Title & Identity */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-emerald-400 flex items-center justify-center p-2 shadow-lg shadow-cyan-500/20 shrink-0">
            <span className="text-slate-950 font-black text-xl">A</span>
          </div>
          <div>
            <h1 className="text-lg font-black text-white tracking-tight flex items-center gap-2">
              AccessAssist
              <span className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
                Research MVP
              </span>
            </h1>
            <p className="text-xs text-slate-400 hidden md:block">
              Multimodal Assistive System for Visually Impaired Autonomy
            </p>
          </div>
        </div>

        {/* Quick Access Accessibility Controls & Status */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Diagnostics trigger */}
          <button
            onClick={onOpenDiagnostics}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-500 transition-colors focus-visible:ring-2 focus-visible:ring-amber-400"
            aria-label="Open System Diagnostics and Connection Health Monitor"
          >
            <Activity className="w-4 h-4 text-cyan-400" />
            <span className="hidden lg:inline">System:</span>
            <StatusBadge status={health.edgeAi} label={health.edgeAi} showDot />
          </button>

          {/* High Contrast Mode Switcher */}
          <Button
            variant="secondary"
            size="sm"
            onClick={toggleContrast}
            aria-label={`Current contrast: ${settings.contrastMode}. Click to switch theme.`}
            title="Switch High Contrast Mode"
            leftIcon={<Eye className="w-4 h-4 text-amber-400" />}
          >
            <span className="hidden sm:inline">Theme</span>
          </Button>

          {/* Voice Audio Announcer Toggle */}
          <Button
            variant="secondary"
            size="sm"
            onClick={toggleAudio}
            aria-label={settings.screenReaderAudioEnabled ? 'Mute Speech Feedback' : 'Unmute Speech Feedback'}
            aria-pressed={settings.screenReaderAudioEnabled}
            title="Toggle Voice Feedback"
          >
            {settings.screenReaderAudioEnabled ? (
              <Volume2 className="w-4 h-4 text-emerald-400" />
            ) : (
              <VolumeX className="w-4 h-4 text-rose-400" />
            )}
            <span className="hidden sm:inline">Audio</span>
          </Button>

          {/* Keyboard Shortcuts Help Dialog Trigger */}
          <Button
            variant="ghost"
            size="sm"
            onClick={onOpenShortcuts}
            aria-label="Open keyboard shortcuts help (Press ?)"
            title="Keyboard Shortcuts (?)"
          >
            <HelpCircle className="w-5 h-5 text-slate-400 hover:text-white" />
          </Button>
        </div>
      </div>
    </header>
  );
};

import React, { useState } from 'react';
import { NavigationTab } from './types';
import { Header } from './components/layout/Header';
import { Navigation } from './components/layout/Navigation';
import { Footer } from './components/layout/Footer';
import { LiveAnnouncer } from './components/common/LiveAnnouncer';
import { Modal } from './components/common/Modal';
import { ConnectionMonitor } from './components/status/ConnectionMonitor';

import { DashboardPage } from './pages/DashboardPage';
import { LiveAssistancePage } from './pages/LiveAssistancePage';
import { SpatialMemoryPage } from './pages/SpatialMemoryPage';
import { FindMyItemsPage } from './pages/FindMyItemsPage';
import { SettingsPage } from './pages/SettingsPage';

import { AccessibilityProvider, useAccessibility } from './context/AccessibilityContext';
import { SystemStatusProvider } from './context/SystemStatusContext';
import { useKeyboardShortcuts } from './hooks/useKeyboardShortcuts';
import { useCamera } from './hooks/useCamera';
import { useMicrophone } from './hooks/useMicrophone';

const AppContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavigationTab>('dashboard');
  const [isShortcutsOpen, setIsShortcutsOpen] = useState(false);
  const [isDiagnosticsOpen, setIsDiagnosticsOpen] = useState(false);

  const { stopAudio, announce } = useAccessibility();
  const camera = useCamera();
  const mic = useMicrophone();

  // Global Keyboard Shortcuts
  useKeyboardShortcuts({
    onSelectTab: (tab) => setActiveTab(tab),
    onToggleCamera: () => camera.toggleCamera(),
    onToggleMicrophone: () => mic.toggleMicrophone(),
    onFocusCommandInput: () => {
      const input = document.getElementById('assist-command-input');
      if (input) {
        input.focus();
        announce('Command input focused', 'polite');
      } else {
        // If not on Live Assistance tab, navigate there and focus
        setActiveTab('live-assist');
        setTimeout(() => {
          document.getElementById('assist-command-input')?.focus();
        }, 100);
      }
    },
    onStopAudio: () => stopAudio(),
    onToggleShortcutsModal: () => setIsShortcutsOpen((prev) => !prev)
  });

  const renderActivePage = () => {
    switch (activeTab) {
      case 'dashboard':
        return (
          <DashboardPage
            onNavigate={(tab) => setActiveTab(tab)}
            onToggleCamera={camera.toggleCamera}
            onToggleMicrophone={mic.toggleMicrophone}
            isCameraActive={camera.isStreaming}
            isMicActive={mic.isListening}
          />
        );
      case 'live-assist':
        return <LiveAssistancePage />;
      case 'spatial-memory':
        return <SpatialMemoryPage />;
      case 'find-items':
        return <FindMyItemsPage />;
      case 'settings':
        return <SettingsPage />;
    }
  };

  const shortcutsList = [
    { key: '1', description: 'Jump to Dashboard' },
    { key: '2', description: 'Jump to Live Assistance' },
    { key: '3', description: 'Jump to Spatial Memory' },
    { key: '4', description: 'Jump to Find My Items' },
    { key: '5', description: 'Jump to Settings' },
    { key: 'C', description: 'Toggle Camera feed (Start / Stop)' },
    { key: 'M', description: 'Toggle Microphone voice dictation' },
    { key: '/', description: 'Focus command text prompt' },
    { key: 'Esc', description: 'Silence ongoing voice audio / blur inputs' },
    { key: '?', description: 'Open this Keyboard Shortcuts cheat-sheet' }
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#050814] text-slate-100 font-sans">
      {/* Screen reader ARIA Live Announcer */}
      <LiveAnnouncer />

      {/* Persistent Application Header */}
      <Header
        onOpenShortcuts={() => setIsShortcutsOpen(true)}
        onOpenDiagnostics={() => setIsDiagnosticsOpen(true)}
      />

      {/* Main Tab Navigation */}
      <Navigation
        activeTab={activeTab}
        onSelectTab={(tab) => setActiveTab(tab)}
      />

      {/* Main Semantic Content Area */}
      <main
        id="main-content"
        role="main"
        tabIndex={-1}
        className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8 outline-none"
      >
        {renderActivePage()}
      </main>

      {/* Research & Modular Architecture Footer */}
      <Footer />

      {/* Keyboard Shortcuts Dialog */}
      <Modal
        isOpen={isShortcutsOpen}
        onClose={() => setIsShortcutsOpen(false)}
        title="Keyboard Navigation Shortcuts"
        description="Full keyboard control for high-speed, autonomous screen navigation."
      >
        <div className="space-y-2 mt-2">
          {shortcutsList.map((item) => (
            <div
              key={item.key}
              className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-sm"
            >
              <span className="text-slate-300">{item.description}</span>
              <kbd className="px-2 py-1 rounded bg-slate-800 text-amber-300 font-mono font-bold text-xs border border-slate-700">
                {item.key}
              </kbd>
            </div>
          ))}
        </div>
      </Modal>

      {/* Diagnostics & Connection Monitor Modal */}
      <ConnectionMonitor
        isOpen={isDiagnosticsOpen}
        onClose={() => setIsDiagnosticsOpen(false)}
      />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <SystemStatusProvider>
      <AccessibilityProvider>
        <AppContent />
      </AccessibilityProvider>
    </SystemStatusProvider>
  );
};

export default App;

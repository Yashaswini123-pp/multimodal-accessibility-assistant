import { useEffect } from 'react';
import { NavigationTab } from '../types';

interface KeyboardShortcutOptions {
  onSelectTab: (tab: NavigationTab) => void;
  onToggleCamera: () => void;
  onToggleMicrophone: () => void;
  onFocusCommandInput: () => void;
  onStopAudio: () => void;
  onToggleShortcutsModal?: () => void;
}

export const useKeyboardShortcuts = ({
  onSelectTab,
  onToggleCamera,
  onToggleMicrophone,
  onFocusCommandInput,
  onStopAudio,
  onToggleShortcutsModal
}: KeyboardShortcutOptions) => {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // If user is actively typing in an input/textarea/select, only handle Escape
      const target = e.target as HTMLElement | null;
      const isInputFocused =
        target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT');

      if (e.key === 'Escape') {
        onStopAudio();
        if (target && isInputFocused) {
          target.blur();
        }
        return;
      }

      if (isInputFocused) {
        return;
      }

      // Hotkeys when not focused on an input:
      switch (e.key) {
        case '1':
          e.preventDefault();
          onSelectTab('dashboard');
          break;
        case '2':
          e.preventDefault();
          onSelectTab('live-assist');
          break;
        case '3':
          e.preventDefault();
          onSelectTab('spatial-memory');
          break;
        case '4':
          e.preventDefault();
          onSelectTab('find-items');
          break;
        case '5':
          e.preventDefault();
          onSelectTab('settings');
          break;
        case 'c':
        case 'C':
          e.preventDefault();
          onToggleCamera();
          break;
        case 'm':
        case 'M':
          e.preventDefault();
          onToggleMicrophone();
          break;
        case '/':
          e.preventDefault();
          onFocusCommandInput();
          break;
        case '?':
          if (onToggleShortcutsModal) {
            e.preventDefault();
            onToggleShortcutsModal();
          }
          break;
        default:
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [
    onSelectTab,
    onToggleCamera,
    onToggleMicrophone,
    onFocusCommandInput,
    onStopAudio,
    onToggleShortcutsModal
  ]);
};

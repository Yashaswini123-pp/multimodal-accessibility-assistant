import React from 'react';
import { LayoutDashboard, Video, MapPin, Search, Settings } from 'lucide-react';
import { NavigationTab, TabConfig } from '../../types';
import { useAccessibility } from '../../hooks/useAccessibility';

interface NavigationProps {
  activeTab: NavigationTab;
  onSelectTab: (tab: NavigationTab) => void;
}

export const TABS: TabConfig[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    description: 'System overview, module health and telemetry',
    shortcutNumber: 1,
    iconName: 'LayoutDashboard'
  },
  {
    id: 'live-assist',
    label: 'Live Assistance',
    description: 'Real-time camera feed and acoustic aiming guidance',
    shortcutNumber: 2,
    iconName: 'Video'
  },
  {
    id: 'spatial-memory',
    label: 'Spatial Memory',
    description: 'Episodic room landmarks and spatial anchors',
    shortcutNumber: 3,
    iconName: 'MapPin'
  },
  {
    id: 'find-items',
    label: 'Find My Items',
    description: 'Acoustic guidance search for personal objects',
    shortcutNumber: 4,
    iconName: 'Search'
  },
  {
    id: 'settings',
    label: 'Settings',
    description: 'Accessibility, voice parameters and system preferences',
    shortcutNumber: 5,
    iconName: 'Settings'
  }
];

export const Navigation: React.FC<NavigationProps> = ({
  activeTab,
  onSelectTab
}) => {
  const { announce, playFeedbackTone } = useAccessibility();

  const handleTabClick = (tab: TabConfig) => {
    if (tab.id === activeTab) return;
    playFeedbackTone('click');
    onSelectTab(tab.id);
    announce(`Switched to ${tab.label}. ${tab.description}`, 'polite');
  };

  const getIcon = (id: NavigationTab, isActive: boolean) => {
    const iconClass = `w-5 h-5 shrink-0 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`;
    switch (id) {
      case 'dashboard':
        return <LayoutDashboard className={iconClass} />;
      case 'live-assist':
        return <Video className={iconClass} />;
      case 'spatial-memory':
        return <MapPin className={iconClass} />;
      case 'find-items':
        return <Search className={iconClass} />;
      case 'settings':
        return <Settings className={iconClass} />;
    }
  };

  return (
    <nav
      role="navigation"
      aria-label="Main Application Navigation"
      className="bg-slate-950/80 border-b border-slate-800/80 px-2 sm:px-6 py-2"
    >
      <div
        role="tablist"
        aria-orientation="horizontal"
        className="max-w-7xl mx-auto flex items-center justify-between sm:justify-start gap-1 sm:gap-2 overflow-x-auto no-scrollbar"
      >
        {TABS.map((tab) => {
          const isActive = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              role="tab"
              id={`tab-${tab.id}`}
              aria-selected={isActive}
              aria-controls={`panel-${tab.id}`}
              tabIndex={isActive ? 0 : -1}
              onClick={() => handleTabClick(tab)}
              className={`flex items-center gap-2 px-3 sm:px-4 py-2.5 rounded-xl font-bold text-sm sm:text-base transition-all duration-150 select-none whitespace-nowrap outline-none
                focus-visible:ring-4 focus-visible:ring-amber-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-950
                ${
                  isActive
                    ? 'bg-slate-800/90 text-white border-2 border-cyan-400/80 shadow-lg shadow-cyan-950/40'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border-2 border-transparent'
                }
              `}
            >
              {getIcon(tab.id, isActive)}
              <span>{tab.label}</span>
              <kbd
                className={`hidden md:inline-flex items-center justify-center px-1.5 py-0.5 text-[10px] font-mono rounded border ${
                  isActive
                    ? 'bg-cyan-950 text-cyan-300 border-cyan-700'
                    : 'bg-slate-800 text-slate-500 border-slate-700'
                }`}
                title={`Press hotkey ${tab.shortcutNumber}`}
                aria-hidden="true"
              >
                {tab.shortcutNumber}
              </kbd>
            </button>
          );
        })}
      </div>
    </nav>
  );
};

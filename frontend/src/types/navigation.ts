export type NavigationTab = 
  | 'dashboard'
  | 'live-assist'
  | 'spatial-memory'
  | 'find-items'
  | 'settings';

export interface TabConfig {
  id: NavigationTab;
  label: string;
  description: string;
  shortcutNumber: number;
  iconName: string;
}

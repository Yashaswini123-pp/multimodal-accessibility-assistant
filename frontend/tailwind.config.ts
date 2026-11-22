import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        assist: {
          dark: '#050814',
          surface: '#0B1120',
          card: '#111827',
          border: '#1F2937',
          accent: '#38BDF8', // Cyan 400 for high readability
          accentHover: '#0EA5E9',
          focus: '#FACC15', // High-contrast amber/yellow for focus rings
          success: '#10B981',
          warning: '#F59E0B',
          danger: '#EF4444',
          aiming: '#22C55E' // Acoustic aiming crosshair green
        }
      },
      fontFamily: {
        sans: [
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          'Oxygen',
          'Ubuntu',
          'Cantarell',
          'sans-serif'
        ]
      },
      animation: {
        'pulse-subtle': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'ping-slow': 'ping 2s cubic-bezier(0, 0, 0.2, 1) infinite'
      }
    }
  },
  plugins: []
};

export default config;

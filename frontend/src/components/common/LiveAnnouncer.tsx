import React from 'react';
import { useAccessibility } from '../../hooks/useAccessibility';

export const LiveAnnouncer: React.FC = () => {
  const { announcements } = useAccessibility();

  const politeMessage = announcements
    .filter((a) => a.priority === 'polite')
    .slice(-1)[0]?.text || '';

  const assertiveMessage = announcements
    .filter((a) => a.priority === 'assertive')
    .slice(-1)[0]?.text || '';

  return (
    <>
      {/* Invisible live regions for screen readers */}
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
        data-testid="aria-live-polite"
      >
        {politeMessage}
      </div>

      <div
        role="alert"
        aria-live="assertive"
        aria-atomic="true"
        className="sr-only"
        data-testid="aria-live-assertive"
      >
        {assertiveMessage}
      </div>
    </>
  );
};

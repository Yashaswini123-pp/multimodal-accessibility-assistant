import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { AimingCrosshairHUD } from '../components/camera/AimingCrosshairHUD';
import { Navigation } from '../components/layout/Navigation';
import { AccessibilityProvider } from '../context/AccessibilityContext';
import { AcousticAimingVector } from '../types';

describe('StatusBadge Component', () => {
  it('renders connected status with role="status" and correct aria-label', () => {
    render(<StatusBadge status="connected" label="Active Pipeline" />);
    const badge = screen.getByRole('status');
    expect(badge).toBeDefined();
    expect(badge.getAttribute('aria-label')).toBe('Status: Active Pipeline');
    expect(badge.textContent).toContain('Active Pipeline');
  });

  it('renders standby status with correct color tokens', () => {
    render(<StatusBadge status="standby" />);
    const badge = screen.getByRole('status');
    expect(badge.textContent).toContain('Standby');
    expect(badge.className).toContain('text-cyan-300');
  });

  it('renders permission_denied status cleanly for camera/mic denials', () => {
    render(<StatusBadge status="permission_denied" />);
    const badge = screen.getByRole('status');
    expect(badge.textContent).toContain('Denied');
    expect(badge.className).toContain('text-rose-300');
  });
});

describe('Button Component (WCAG Accessibility Target)', () => {
  it('ensures minimum touch target size of 44px for standard buttons', () => {
    render(
      <AccessibilityProvider>
        <Button size="md">Accessible Action</Button>
      </AccessibilityProvider>
    );
    const button = screen.getByRole('button', { name: 'Accessible Action' });
    expect(button.className).toContain('min-h-[44px]');
  });

  it('includes high-contrast focus rings for keyboard navigation', () => {
    render(
      <AccessibilityProvider>
        <Button variant="primary">Focus Ring Test</Button>
      </AccessibilityProvider>
    );
    const button = screen.getByRole('button', { name: 'Focus Ring Test' });
    expect(button.className).toContain('focus-visible:ring-amber-400');
  });

  it('calls onClick handler when activated', () => {
    const handleClick = vi.fn();
    render(
      <AccessibilityProvider>
        <Button onClick={handleClick}>Click Me</Button>
      </AccessibilityProvider>
    );
    const button = screen.getByRole('button', { name: 'Click Me' });
    fireEvent.click(button);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('does not trigger onClick when disabled', () => {
    const handleClick = vi.fn();
    render(
      <AccessibilityProvider>
        <Button disabled onClick={handleClick}>Disabled</Button>
      </AccessibilityProvider>
    );
    const button = screen.getByRole('button', { name: 'Disabled' });
    fireEvent.click(button);
    expect(handleClick).not.toHaveBeenCalled();
  });
});

describe('AimingCrosshairHUD Component', () => {
  it('renders idle reticle when no aiming vector is present', () => {
    const { container } = render(<AimingCrosshairHUD aimingVector={null} />);
    expect(container.textContent).toContain('Acoustic Aiming Reticle Active');
  });

  it('renders locked target reticle with optimal alignment text when locked', () => {
    const vector: AcousticAimingVector = {
      azimuth: 0.0,
      elevation: 0.0,
      distanceMeters: 1.5,
      isTargetLocked: true,
      targetLabel: 'Entrance'
    };
    const { container } = render(<AimingCrosshairHUD aimingVector={vector} />);
    expect(container.textContent).toContain('LOCKED');
    expect(container.textContent).toContain('ALIGNMENT OPTIMAL');
  });

  it('renders sweep guidance when vector is off-center', () => {
    const vector: AcousticAimingVector = {
      azimuth: 0.75,
      elevation: 0.0,
      distanceMeters: 2.3,
      isTargetLocked: false,
      targetLabel: 'Keys'
    };
    const { container } = render(<AimingCrosshairHUD aimingVector={vector} />);
    expect(container.textContent).toContain('SWEEP CAMERA TO ALIGN');
    expect(container.textContent).toContain('Keys');
  });
});

describe('Navigation Component', () => {
  it('renders tablist with 5 accessible tabs and aria-selected', () => {
    const onSelect = vi.fn();
    render(
      <AccessibilityProvider>
        <Navigation activeTab="dashboard" onSelectTab={onSelect} />
      </AccessibilityProvider>
    );

    const tablist = screen.getByRole('tablist');
    expect(tablist).toBeDefined();

    const tabs = screen.getAllByRole('tab');
    expect(tabs).toHaveLength(5);

    const dashboardTab = screen.getByRole('tab', { name: /dashboard/i });
    expect(dashboardTab.getAttribute('aria-selected')).toBe('true');

    const liveAssistTab = screen.getByRole('tab', { name: /live assistance/i });
    expect(liveAssistTab.getAttribute('aria-selected')).toBe('false');

    fireEvent.click(liveAssistTab);
    expect(onSelect).toHaveBeenCalledWith('live-assist');
  });
});

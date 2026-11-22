import { useEffect, useCallback } from 'react';
import { AcousticAimingVector } from '../types';
import { acousticAimingEngine } from '../services/audio/acousticAiming';

export const useAcousticAiming = (aimingVector: AcousticAimingVector | null) => {
  useEffect(() => {
    acousticAimingEngine.updateAimingVector(aimingVector);
  }, [aimingVector]);

  const testAimingTone = useCallback((azimuth: number, isLocked: boolean = false) => {
    acousticAimingEngine.updateAimingVector({
      azimuth,
      elevation: 0,
      distanceMeters: 1.2,
      isTargetLocked: isLocked,
      targetLabel: 'Test Calibration Node'
    });

    setTimeout(() => {
      acousticAimingEngine.updateAimingVector(null);
    }, 1500);
  }, []);

  return {
    testAimingTone
  };
};

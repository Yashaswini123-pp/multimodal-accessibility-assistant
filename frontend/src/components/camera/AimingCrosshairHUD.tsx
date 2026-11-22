import React from 'react';
import { Target, Compass } from 'lucide-react';
import { AcousticAimingVector } from '../../types';

interface AimingCrosshairHUDProps {
  aimingVector: AcousticAimingVector | null;
}

export const AimingCrosshairHUD: React.FC<AimingCrosshairHUDProps> = ({
  aimingVector
}) => {
  const isLocked = aimingVector?.isTargetLocked || false;
  const azimuth = aimingVector ? aimingVector.azimuth : 0; // -1 to +1

  // Compute percentage across width: -1.0 -> 10%, 0.0 -> 50%, +1.0 -> 90%
  const targetXPercent = 50 + azimuth * 40;

  return (
    <div
      aria-hidden="true"
      className="absolute inset-0 pointer-events-none flex flex-col items-center justify-between p-6 z-10"
    >
      {/* Top Compass / Azimuth Guidance Bar */}
      <div className="w-full max-w-xs px-3 py-1.5 rounded-full bg-slate-950/80 backdrop-blur-md border border-slate-700/80 flex items-center justify-between text-xs font-mono text-slate-300">
        <span className="text-[10px] text-slate-500 font-bold">LEFT</span>
        <div className="relative flex-1 mx-3 h-2 bg-slate-800 rounded-full overflow-hidden">
          {/* Center alignment notch */}
          <div className="absolute left-1/2 -translate-x-1/2 top-0 bottom-0 w-1 bg-amber-400 z-10" />

          {/* Active target vector indicator */}
          {aimingVector && (
            <div
              className={`absolute top-0 bottom-0 w-3 rounded-full transition-all duration-75 ${
                isLocked ? 'bg-emerald-400 ring-2 ring-emerald-300' : 'bg-cyan-400'
              }`}
              style={{ left: `calc(${targetXPercent}% - 6px)` }}
            />
          )}
        </div>
        <span className="text-[10px] text-slate-500 font-bold">RIGHT</span>
      </div>

      {/* Center Camera Aiming Gate & Crosshair Reticle */}
      <div className="relative flex items-center justify-center">
        {/* Static center alignment reticle */}
        <div
          className={`w-32 h-32 rounded-full border-2 transition-all duration-200 flex items-center justify-center ${
            isLocked
              ? 'border-emerald-400 bg-emerald-500/10 shadow-[0_0_30px_rgba(52,211,153,0.3)]'
              : 'border-slate-500/50'
          }`}
        >
          {/* Crosshair guide lines */}
          <div className="absolute w-6 h-0.5 bg-slate-400/60 -left-3" />
          <div className="absolute w-6 h-0.5 bg-slate-400/60 -right-3" />
          <div className="absolute h-6 w-0.5 bg-slate-400/60 -top-3" />
          <div className="absolute h-6 w-0.5 bg-slate-400/60 -bottom-3" />

          {/* Target lock ring */}
          {isLocked ? (
            <div className="flex flex-col items-center animate-pulse">
              <Target className="w-10 h-10 text-emerald-400" />
              <span className="text-[10px] font-black uppercase tracking-wider text-emerald-300 bg-emerald-950/90 px-2 py-0.5 rounded mt-1 border border-emerald-600">
                LOCKED
              </span>
            </div>
          ) : (
            <div className="w-2 h-2 rounded-full bg-cyan-400/70" />
          )}
        </div>

        {/* Dynamic Target Marker if vector is outside center */}
        {aimingVector && !isLocked && (
          <div
            className="absolute transition-transform duration-75 flex flex-col items-center"
            style={{
              transform: `translate(${azimuth * 120}px, ${aimingVector.elevation * -60}px)`
            }}
          >
            <div className="w-8 h-8 rounded-full border-2 border-cyan-400 bg-cyan-500/20 flex items-center justify-center animate-ping-slow">
              <Compass className="w-4 h-4 text-cyan-300" />
            </div>
            <span className="text-[10px] font-mono text-cyan-200 bg-slate-950/80 px-1.5 py-0.5 rounded border border-cyan-800 mt-1">
              {aimingVector.targetLabel} ({aimingVector.distanceMeters.toFixed(1)}m)
            </span>
          </div>
        )}
      </div>

      {/* Bottom Spatial Aiming Diagnostics */}
      <div className="text-center">
        {aimingVector ? (
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-950/80 backdrop-blur-md border border-slate-700 text-xs font-mono text-slate-300">
            <span>Bearing: {(aimingVector.azimuth * 90).toFixed(0)}°</span>
            <span className="text-slate-600">|</span>
            <span>Dist: {aimingVector.distanceMeters.toFixed(1)}m</span>
            <span className="text-slate-600">|</span>
            <span className={isLocked ? 'text-emerald-400 font-bold' : 'text-amber-400'}>
              {isLocked ? 'ALIGNMENT OPTIMAL' : 'SWEEP CAMERA TO ALIGN'}
            </span>
          </div>
        ) : (
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-950/60 border border-slate-800 text-[11px] font-mono text-slate-400">
            <span>Acoustic Aiming Reticle Active</span>
          </div>
        )}
      </div>
    </div>
  );
};

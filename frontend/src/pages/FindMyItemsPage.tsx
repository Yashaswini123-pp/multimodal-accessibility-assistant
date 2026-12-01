import { ObservationMemory } from '../components/common/ObservationMemory';
import React, { useState, useEffect } from 'react';
import { Search, Volume2, Target, CheckCircle2, Navigation as NavIcon, MapPin, Sparkles } from 'lucide-react';
import { Card } from '../components/common/Card';
import { Button } from '../components/common/Button';
import { StatusBadge } from '../components/common/StatusBadge';
import { useAccessibility } from '../hooks/useAccessibility';
import { useAcousticAiming } from '../hooks/useAcousticAiming';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { AcousticAimingVector, SpatialNode } from '../types';

interface SearchableItem {
  id: string;
  name: string;
  category: string;
  room: string;
  distanceMeters: number;
  bearingAzimuth: number; // -1.0 to +1.0
  isTargetLocked: boolean;
}

export const FindMyItemsPage: React.FC = () => {
  const { announce, playFeedbackTone } = useAccessibility();
  const { health, spatialMemoryAdapter } = useSystemStatus();

  const [searchQuery, setSearchQuery] = useState('');
  const [activeItem, setActiveItem] = useState<SearchableItem | null>(null);
  const [items, setItems] = useState<SearchableItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Active aiming vector state for audio engine
  const [currentVector, setCurrentVector] = useState<AcousticAimingVector | null>(null);
  const { testAimingTone } = useAcousticAiming(currentVector);

  // Fetch real anchored items from Spatial Memory Adapter
  useEffect(() => {
    let isMounted = true;
    spatialMemoryAdapter.getNodes().then((nodes: SpatialNode[]) => {
      if (isMounted) {
        const mapped: SearchableItem[] = nodes.map((node) => {
          const dist = Math.hypot(node.position.x, node.position.z);
          const azimuth = Math.max(-1.0, Math.min(1.0, node.position.x / (dist || 1)));
          return {
            id: node.id,
            name: node.label,
            category: node.tags[0] || 'Anchored Object',
            room: node.roomName,
            distanceMeters: Math.round(dist * 10) / 10,
            bearingAzimuth: Math.round(azimuth * 100) / 100,
            isTargetLocked: Math.abs(azimuth) < 0.1
          };
        });
        setItems(mapped);
        setIsLoading(false);
      }
    });

    return () => {
      isMounted = false;
    };
  }, [spatialMemoryAdapter]);

  const filteredItems = items.filter(
    (item) =>
      item.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.room.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.category.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const startAcousticAiming = (item: SearchableItem) => {
    setActiveItem(item);
    const vector: AcousticAimingVector = {
      azimuth: item.bearingAzimuth,
      elevation: 0,
      distanceMeters: item.distanceMeters,
      isTargetLocked: item.isTargetLocked,
      targetLabel: item.name
    };

    setCurrentVector(vector);
    playFeedbackTone('lock');

    const directionDesc =
      item.bearingAzimuth < -0.2
        ? 'to your left'
        : item.bearingAzimuth > 0.2
        ? 'to your right'
        : 'straight ahead';

    announce(
      `Acoustic aiming engaged for ${item.name}. Estimated ${item.distanceMeters.toFixed(1)} meters ${directionDesc}. Follow the acoustic pulse stereo panning.`,
      'assertive'
    );
  };

  const stopAcousticAiming = () => {
    setActiveItem(null);
    setCurrentVector(null);
    playFeedbackTone('click');
    announce('Acoustic aiming guidance stopped.', 'polite');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl bg-slate-900 border border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white">Find My Items & Acoustic Homing</h2>
          <p className="text-xs text-slate-400">
            Acoustic stereo beacon guidance toward anchored personal belongings
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge
            status={health.spatialMemory}
            label={`Spatial Memory: ${health.spatialMemory}`}
          />
          {activeItem && (
            <Button
              variant="danger"
              size="sm"
              onClick={stopAcousticAiming}
              leftIcon={<Volume2 className="w-4 h-4" />}
              aria-label="Stop active acoustic aiming sound"
            >
              Stop Aiming Beacon
            </Button>
          )}
        </div>
      </div>

      {/* Active Guidance Banner if an item is locked */}
      {activeItem && currentVector && (
        <div
          role="region"
          aria-label="Active Aiming Guidance HUD"
          className="p-5 rounded-2xl bg-gradient-to-r from-emerald-950/90 to-slate-950 border-2 border-emerald-500 shadow-2xl space-y-3 animate-fadeIn"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center animate-pulse">
                <Target className="w-6 h-6" />
              </div>
              <div>
                <span className="text-xs uppercase font-mono tracking-widest text-emerald-400 font-bold">
                  ACOUSTIC HOMING ACTIVE
                </span>
                <h3 className="text-lg font-black text-white">{activeItem.name}</h3>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <span className="px-3 py-1 rounded-full bg-slate-900 border border-slate-700 text-xs font-mono text-slate-200">
                Dist: {activeItem.distanceMeters.toFixed(1)}m
              </span>
              <span className="px-3 py-1 rounded-full bg-slate-900 border border-slate-700 text-xs font-mono text-cyan-300">
                Azimuth: {(activeItem.bearingAzimuth * 90).toFixed(0)}°
              </span>
            </div>
          </div>

          <p className="text-xs text-slate-300 leading-relaxed">
            Listen to the directional audio pulses. Turn towards the center until the sound pitch rises into a target lock chime.
          </p>
        </div>
      )}

      {/* Acoustic Aiming Audio Calibration Tool */}
      <Card
        title="Acoustic Aiming Audio Calibration"
        subtitle="Test directional stereo audio pulses and target lock chimes"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-400 leading-relaxed">
            Verify binaural audio playback. Wear headphones to confirm stereo panning separation between left and right channels.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                testAimingTone(-0.85, false);
                announce('Testing left acoustic pulse at -85 degrees', 'polite');
              }}
              leftIcon={<Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
              aria-label="Test left acoustic aim cue"
            >
              Test Left (-85°)
            </Button>

            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                testAimingTone(0.0, true);
                announce('Testing center target lock chime', 'polite');
              }}
              leftIcon={<Sparkles className="w-3.5 h-3.5 text-emerald-400" />}
              aria-label="Test center target lock sound"
            >
              Test Center (Target Lock)
            </Button>

            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                testAimingTone(0.85, false);
                announce('Testing right acoustic pulse at +85 degrees', 'polite');
              }}
              leftIcon={<Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
              aria-label="Test right acoustic aim cue"
            >
              Test Right (+85°)
            </Button>
          </div>
        </div>
      </Card>

      {/* Search Input */}
      <Card>
        <div className="relative">
          <label htmlFor="item-search-input" className="sr-only">
            Search for an anchored item
          </label>
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
            <Search className="w-5 h-5" />
          </div>
          <input
            id="item-search-input"
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search anchored items e.g. 'keys', 'cane', 'glasses'..."
            className="w-full pl-11 pr-4 py-3 rounded-xl bg-slate-950 border-2 border-slate-700 text-slate-100 placeholder:text-slate-500 font-medium text-base focus:outline-none focus:border-cyan-400 focus:ring-4 focus:ring-cyan-500/20"
          />
        </div>
      </Card>

      <ObservationMemory query={searchQuery} /><p className="text-amber-400 text-sm">Manual anchor coordinates below are uncalibrated. Do not use them for navigation.</p>{/* Items Section */}
      {isLoading ? (
        <div className="p-8 text-center text-slate-400">
          <div className="animate-spin w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full mx-auto mb-2" />
          <p className="text-sm">Querying anchored items from memory...</p>
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="p-8 rounded-2xl bg-slate-900 border border-slate-800 text-center space-y-3">
          <MapPin className="w-10 h-10 mx-auto text-slate-600" />
          <h3 className="text-base font-bold text-white">No Anchored Items in Spatial Memory</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
            {searchQuery
              ? `No items matching "${searchQuery}".`
              : 'Spatial Memory module is in standby mode. Anchor physical reference points in the "Spatial Memory" tab, and they will dynamically appear here for acoustic guidance.'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredItems.map((item) => {
            const isCurrentActive = activeItem?.id === item.id;
            return (
              <div
                key={item.id}
                className={`p-5 rounded-2xl border-2 transition-all duration-150 flex flex-col justify-between gap-4 ${
                  isCurrentActive
                    ? 'bg-slate-900 border-emerald-400 shadow-xl shadow-emerald-950/50'
                    : 'bg-slate-900/90 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] font-mono uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                        {item.category}
                      </span>
                      <span className="text-xs text-slate-400">{item.room}</span>
                    </div>
                    <h3 className="text-lg font-bold text-white mt-1">{item.name}</h3>
                  </div>

                  <div className="text-right shrink-0">
                    <span className="text-sm font-mono font-bold text-slate-200">
                      {item.distanceMeters.toFixed(1)}m
                    </span>
                    <p className="text-[10px] text-slate-400">calculated</p>
                  </div>
                </div>

                <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-800/80">
                  <span className="text-xs text-slate-400 flex items-center gap-1 font-mono">
                    <NavIcon className="w-3.5 h-3.5 text-cyan-400" />
                    <span>
                      {item.bearingAzimuth < -0.2
                        ? 'Left angle'
                        : item.bearingAzimuth > 0.2
                        ? 'Right angle'
                        : 'Straight ahead'}
                    </span>
                  </span>

                  <Button
                    variant={isCurrentActive ? 'danger' : 'tactile'} disabled={true}
                    size="sm"
                    onClick={() =>
                      isCurrentActive ? stopAcousticAiming() : startAcousticAiming(item)
                    }
                    leftIcon={
                      isCurrentActive ? (
                        <CheckCircle2 className="w-4 h-4" />
                      ) : (
                        <Volume2 className="w-4 h-4" />
                      )
                    }
                    aria-label={
                      isCurrentActive
                        ? `Stop aiming guidance for ${item.name}`
                        : `Start acoustic aiming guidance for ${item.name}`
                    }
                  >
                    'Aiming unavailable'
                  </Button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};


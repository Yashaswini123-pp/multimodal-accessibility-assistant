import { ObservationMemory } from '../components/common/ObservationMemory';
import React, { useState, useEffect } from 'react';
import { Database, MapPin, Plus, Trash2, Info, Compass } from 'lucide-react';
import { Card } from '../components/common/Card';
import { Button } from '../components/common/Button';
import { StatusBadge } from '../components/common/StatusBadge';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { useAccessibility } from '../hooks/useAccessibility';
import { SpatialNode } from '../types';

export const SpatialMemoryPage: React.FC = () => {
  const { health, spatialMemoryAdapter } = useSystemStatus();
  const { announce, playFeedbackTone } = useAccessibility();

  // Load genuine session anchors from adapter (starts empty until real nodes are anchored or synced)
  const [nodes, setNodes] = useState<SpatialNode[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    let isMounted = true;
    spatialMemoryAdapter.getNodes().then((stored) => {
      if (isMounted) {
        setNodes(stored);
        setIsLoading(false);
      }
    });
    return () => {
      isMounted = false;
    };
  }, [spatialMemoryAdapter]);

  const [newItemLabel, setNewItemLabel] = useState('');
  const [newRoomName, setNewRoomName] = useState('Study / Office');

  const handleAddAnchor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newItemLabel.trim()) return;

    const anchor = await spatialMemoryAdapter.anchorItem(newItemLabel.trim(), {
      x: 0.5,
      y: 0.0,
      z: 1.0
    });

    const populatedNode: SpatialNode = {
      ...anchor,
      roomName: newRoomName
    };

    setNodes((prev) => [populatedNode, ...prev]);
    playFeedbackTone('success');
    announce(`Anchored spatial landmark "${newItemLabel.trim()}" in ${newRoomName}`, 'polite');
    setNewItemLabel('');
  };

  const handleDeleteNode = (id: string, label: string) => {
    setNodes((prev) => prev.filter((n) => n.id !== id));
    playFeedbackTone('click');
    announce(`Removed landmark anchor "${label}" from spatial memory`, 'polite');
  };

  return (
    <div className="space-y-6">
      <ObservationMemory /><p className="text-amber-400 text-sm">Manual anchors below use uncalibrated demo coordinates, not measured distances.</p>{/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl bg-slate-900 border border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white">Episodic Spatial Memory</h2>
          <p className="text-xs text-slate-400">
            Topological room graph, landmark persistence, and spatial anchoring
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge status={health.spatialMemory} label={`Memory: ${health.spatialMemory}`} />
        </div>
      </div>

      {/* Grid: Anchor List & New Anchor Form */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Registered Landmarks & Memory Graph (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <Card
            title={`Registered Spatial Anchors (${nodes.length})`}
            subtitle="Topological reference nodes preserved across exploration episodes"
          >
            {isLoading ? (
              <div className="p-8 text-center text-slate-400">
                <div className="animate-spin w-8 h-8 border-2 border-purple-400 border-t-transparent rounded-full mx-auto mb-2" />
                <p className="text-sm">Querying spatial memory store...</p>
              </div>
            ) : nodes.length === 0 ? (
              <div className="p-8 text-center text-slate-400 space-y-2">
                <Database className="w-10 h-10 mx-auto text-slate-600" />
                <p className="text-sm font-semibold text-slate-300">No Spatial Anchors Recorded Yet</p>
                <p className="text-xs text-slate-500 max-w-sm mx-auto">
                  Spatial Memory is in standby mode awaiting Member 3&apos;s topological graph integration.
                  You can register a reference landmark below to test coordinates and persistence.
                </p>
              </div>
            ) : (
              <div className="space-y-3" role="list" aria-label="Spatial Landmarks List">
                {nodes.map((node) => (
                  <div
                    key={node.id}
                    role="listitem"
                    className="p-4 rounded-xl bg-slate-950 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors hover:border-slate-700"
                  >
                    <div className="flex items-start gap-3">
                      <div className="w-9 h-9 rounded-lg bg-purple-950 text-purple-400 flex items-center justify-center shrink-0 mt-0.5">
                        <MapPin className="w-5 h-5" />
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-white">{node.label}</h4>
                        <p className="text-xs text-slate-400 mt-0.5">
                          Room: <span className="text-slate-300 font-semibold">{node.roomName}</span> • Coordinates: ({node.position.x}m, {node.position.y}m, {node.position.z}m)
                        </p>
                        <div className="flex flex-wrap items-center gap-1.5 mt-2">
                          {node.tags.map((tag) => (
                            <span
                              key={tag}
                              className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-900 border border-slate-800 text-slate-400"
                            >
                              #{tag}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 self-end sm:self-auto shrink-0">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDeleteNode(node.id, node.label)}
                        aria-label={`Delete spatial anchor ${node.label}`}
                        className="text-slate-400 hover:text-rose-400"
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* Right Column: Register Landmark Form & Member 3 Architecture Note (5 cols) */}
        <div className="lg:col-span-5 space-y-4">
          <Card
            title="Anchor New Spatial Reference"
            subtitle="Register a landmark to calibrate acoustic room navigation"
          >
            <form onSubmit={handleAddAnchor} className="space-y-3">
              <div>
                <label htmlFor="anchor-label" className="block text-xs font-bold text-slate-300 mb-1">
                  Landmark / Item Label
                </label>
                <input
                  id="anchor-label"
                  type="text"
                  value={newItemLabel}
                  onChange={(e) => setNewItemLabel(e.target.value)}
                  placeholder="e.g. Dining Chair, Bedside Table, Cane Hook"
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-slate-100 text-sm focus:border-purple-400 focus:ring-2 focus:ring-purple-400/20 focus:outline-none"
                  required
                />
              </div>

              <div>
                <label htmlFor="room-select" className="block text-xs font-bold text-slate-300 mb-1">
                  Assigned Room Zone
                </label>
                <select
                  id="room-select"
                  value={newRoomName}
                  onChange={(e) => setNewRoomName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-slate-100 text-sm focus:border-purple-400 focus:ring-2 focus:ring-purple-400/20 focus:outline-none"
                >
                  <option value="Living Room">Living Room</option>
                  <option value="Study / Office">Study / Office</option>
                  <option value="Kitchen">Kitchen</option>
                  <option value="Bedroom">Bedroom</option>
                  <option value="Hallway">Hallway</option>
                </select>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="md"
                leftIcon={<Plus className="w-4 h-4" />}
                className="w-full mt-2"
                disabled={!newItemLabel.trim()}
              >
                Save Landmark Anchor
              </Button>
            </form>
          </Card>

          {/* Member 3 Graph Module Note */}
          <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
            <div className="flex items-center gap-2 text-purple-400 font-bold text-sm">
              <Compass className="w-4 h-4" />
              <span>Spatial Memory Module (Member 3)</span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              This frontend interface exposes the topological graph contracts via <code className="text-purple-300 font-mono">ISpatialMemoryAdapter</code>.
              When Member 3 integrates episodic vector clustering or SLAM keyframe indexing, anchored nodes will persist and sync automatically.
            </p>
            <div className="flex items-center gap-1.5 text-[11px] text-slate-500 pt-1">
              <Info className="w-3.5 h-3.5" />
              <span>Current adapter state: Standby (zero fake data).</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};


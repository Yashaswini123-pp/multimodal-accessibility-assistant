import React, { useEffect, useState } from 'react';
import {
  getObservationHistory,
  type Observation
} from '../../services/observationMemory';

export const ObservationMemory: React.FC<{ query?: string }> = ({
  query = ''
}) => {
  const [items, setItems] = useState<Observation[]>([]);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');

    getObservationHistory()
      .then(data => {
        if (!active) return;

        const latest = new Map<string, Observation>();

        for (const item of data.observations) {
          const old = latest.get(item.item_label);

          if (!old || item.observed_timestamp > old.observed_timestamp) {
            latest.set(item.item_label, item);
          }
        }

        setItems(
          Array.from(latest.values()).sort(
            (a, b) => b.observed_timestamp - a.observed_timestamp
          )
        );

        setStatus(data.status);
      })
      .catch(err => {
        if (!active) return;
        setItems([]);
        setError(String(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => { active = false; };
  }, [refresh]);

  const filtered = items.filter(item =>
    item.item_label.toLowerCase().includes(query.trim().toLowerCase())
  );

  const speak = (item: Observation) => {
    if (!('speechSynthesis' in window)) return;

    const time = new Date(item.observed_timestamp).toLocaleTimeString();

    const speech = new SpeechSynthesisUtterance(
      `Possible ${item.item_label} last observed at ${time}. Physical location unknown.`
    );

    speech.lang = 'en-IN';
    window.speechSynthesis.speak(speech);
  };

  return (
    <section className="p-5 rounded-2xl bg-slate-900 border border-slate-700 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-bold text-white">
          Camera Observation Memory
        </h2>
        <button
          type="button"
          onClick={() => setRefresh(value => value + 1)}
          className="px-4 py-2 bg-cyan-700 text-white rounded-lg"
        >
          Refresh Memory
        </button>
      </div>

      <p className="text-sm text-slate-400">
        Last recorded camera sightings. Object identity and current physical
        location are not verified.
      </p>

      {status === 'standby' && !error && (
        <p className="text-sm text-amber-400">
          Temporary backend demo storage. Records may disappear on server restart.
        </p>
      )}

      {loading ? (
        <p className="text-slate-300">Loading observations...</p>
      ) : error ? (
        <p role="alert" className="text-rose-400">
          Memory unavailable: {error}
        </p>
      ) : filtered.length === 0 ? (
        <p className="text-slate-300">No matching recorded sightings.</p>
      ) : (
        filtered.map(item => (
          <div
            key={item.observation_id}
            className="p-4 rounded-xl bg-slate-950 border border-slate-700"
          >
            <h3 className="text-lg font-bold text-cyan-300 capitalize">
              {item.item_label}
            </h3>
            <p className="text-sm text-slate-300">
              Last seen: {new Date(item.observed_timestamp).toLocaleString()}
            </p>
            <p className="text-sm text-slate-300">
              Detection confidence: {Math.round(item.detection_confidence * 100)}%
            </p>
            <p className="text-sm text-amber-400">
              Physical location: Unknown
            </p>
            <button
              type="button"
              onClick={() => speak(item)}
              className="mt-3 px-3 py-2 bg-slate-800 text-white rounded-lg"
            >
              Speak Last Seen
            </button>
          </div>
        ))
      )}
    </section>
  );
};

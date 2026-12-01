const API = 'http://127.0.0.1:8000/api/v1/memory';
const USER_ID = 'accessassist-demo';

type Detection = {
  label: string;
  confidence: number;
};

export interface Observation {
  observation_id: string;
  item_label: string;
  detection_confidence: number;
  observed_timestamp: number;
}

const lastAttempt = new Map<string, number>();
const pending = new Set<string>();

async function saveObservation(item: Detection) {
  const timestamp = Date.now();

  lastAttempt.set(item.label, timestamp);
  pending.add(item.label);

  try {
    const response = await fetch(`${API}/observations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: USER_ID,
        item_label: item.label,
        room_name: 'unknown',
        position: { x: 0, y: 0, z: 0 },
        detection_confidence: item.confidence,
        location_confidence: 0,
        location_source: 'unknown',
        is_personal_item_confirmed: false,
        tags: ['camera-observation', 'location-unknown'],
        timestamp
      })
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();

    if (data.status !== 'recorded') {
      throw new Error(data.message || 'Recording failed');
    }

    console.info('MEMORY RECORDED:', item.label);
  } catch (error) {
    console.error('MEMORY RECORDING FAILED:', error);
  } finally {
    pending.delete(item.label);
  }
}

export function recordStableSightings(
  detections: Detection[],
  previous: Set<string>
): Set<string> {
  const current = new Set<string>();

  for (const item of detections) {
    if (!Number.isFinite(item.confidence)) continue;
    if (item.confidence < 0.40 || item.confidence > 1) continue;
    if (item.label.toLowerCase() === 'person') continue;

    current.add(item.label);

    if (
      previous.has(item.label) &&
      !pending.has(item.label) &&
      Date.now() - (lastAttempt.get(item.label) ?? 0) >= 10000
    ) {
      void saveObservation(item);
    }
  }

  return current;
}

export async function getObservationHistory() {
  const response = await fetch(
    `${API}/history?user_id=${encodeURIComponent(USER_ID)}`
  );

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  const data = await response.json();

  if (data.spatial_memory_status === 'error') {
    throw new Error(data.spatial_memory_note || 'Memory unavailable');
  }

  if (!Array.isArray(data.observations)) {
    throw new Error('Invalid memory response');
  }

  return {
    observations: data.observations as Observation[],
    status: String(data.spatial_memory_status)
  };
}

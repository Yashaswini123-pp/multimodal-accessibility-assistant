# Episodic Spatial Memory & Teachable Personal-Item Finder (Member 3)

> **Project:** Low-Latency, Hallucination-Safe Edge-Cloud Multimodal Web Assistant with Episodic Spatial Memory and Acoustic Aiming Guidance for Visually Impaired Autonomy  
> **Role:** Member 3 — Episodic Spatial Memory & Personal-Item Finder Lead  
> **Language:** Python 3.13 | SQLite (WAL Mode) | SQLAlchemy 2.0 | Pydantic v2

---

## 1. Overview & Architectural Goals

The **Episodic Spatial Memory Module** serves as the persistent, hallucination-safe spatial reasoning engine for visually impaired autonomy. When a visually impaired user inquires about their belongings (e.g., *"Where is my white cane?"* or *"Where did I put my keys?"*), this engine retrieves the most reliable historical sighting, calculates physical decay and spatial uncertainty over time, and returns direction cues without fabricating current presence.

### Core Architectural Guarantees
- **Immutable Episodic Reality:** Sighting events (`ObservationEvent`) are append-only. When an object is moved, a new observation is logged, preserving the full timeline of user belongings.
- **Zero-Hallucination Safe Guidance:** Never claims an object is *currently present* merely because it was seen in the past. Incorporates exponential half-life confidence decay and spatial drift uncertainty radius expansion.
- **Teachable Personal Belongings:** Allows users to register personal belongings (`PersonalItem`) with descriptive cues, categories, and attributes.
- **Graceful Unknown Location Handling:** Natively models sightings where an item was recognized by Edge-AI but depth or room localization was unresolved (`LocationSource.UNKNOWN`).
- **Strict Multi-Tenant Isolation:** All database tables and queries enforce compound primary keys on `(user_id, ...)`, guaranteeing that private home layouts and items are isolated.
- **Frontend Contract Compatibility:** Exposes adapter translations adhering directly to Member 1's `ISpatialMemoryAdapter` TypeScript specifications.

---

## 2. Directory Structure

```
spatial-memory/
├── spatial_memory/
│   ├── __init__.py                # Package facade and public exports
│   ├── config.py                  # Runtime configuration and decay parameters
│   ├── models/
│   │   ├── __init__.py
│   │   ├── item.py                # Pydantic v2 PersonalItem schemas
│   │   └── observation.py         # Pydantic v2 ObservationEvent & LastSeen schemas
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py          # SQLite connection manager with WAL pragmas
│   │   └── schema.py              # SQLAlchemy 2.0 declarative ORM entities
│   ├── services/
│   │   ├── __init__.py
│   │   ├── item_service.py        # PersonalItem CRUD operations
│   │   ├── observation_service.py # Ingestion & automatic disambiguation
│   │   ├── history_service.py     # Episodic timeline & audit logging
│   │   ├── memory_search.py       # Spatial retrieval & temporal decay evaluation
│   │   └── memory_manager.py      # Unified facade implementing ISpatialMemoryEngine
│   ├── matching/
│   │   ├── __init__.py
│   │   └── item_matcher.py        # Semantic disambiguation (strictly non-visual)
│   ├── interfaces/
│   │   ├── __init__.py
│   │   └── memory_interface.py    # Formal engine interface & adapter contracts
│   └── utils/
│       ├── __init__.py
│       └── time_utils.py          # UTC datetime, decay & bearing math utilities
├── tests/
│   ├── __init__.py
│   ├── test_items.py              # PersonalItem lifecycle & validation tests
│   ├── test_observations.py       # Sighting ingestion & unknown location tests
│   ├── test_matching.py           # Disambiguation & anti-hallucination tests
│   ├── test_history.py            # Chronological observation history tests
│   ├── test_search_and_decay.py   # Temporal decay & speech announcement tests
│   ├── test_memory_manager.py     # End-to-end facade & adapter tests
│   └── test_tenant_isolation.py   # Multi-user privacy & security tests
├── examples/
│   └── demo.py                    # Comprehensive interactive simulation
├── requirements.txt               # Module dependencies (Pydantic, SQLAlchemy, Pytest)
├── .gitignore
└── README.md                      # This technical documentation
```

---

## 3. Mathematical Models & Anti-Hallucination Guardrails

### 3.1 Exponential Temporal Confidence Decay
Location confidence decays as time elapses without re-observation:
$$C(t) = C_0 \cdot 2^{-\frac{\Delta t}{t_{1/2}}}$$
Where:
- $C_0$ is the initial location confidence $[0.0 - 1.0]$.
- $\Delta t = t_{\text{current}} - t_{\text{observed}}$ in seconds.
- $t_{1/2}$ is the configurable half-life (default: $3600\text{ seconds} = 1\text{ hour}$).

### 3.2 Expanding Spatial Uncertainty Radius
As an object remains unobserved, the radius within which it might have been moved expands linearly:
$$R(t) = R_0 + (v_{\text{drift}} \cdot \Delta t)$$
Where:
- $R_0$ is the initial radius ($0.2\text{ meters}$).
- $v_{\text{drift}} = 0.00028\text{ m/s}$ ($\approx 1\text{ meter/hour}$).

### 3.3 Observation Status Classifications
1. `CONFIRMED_RECENT`: $\Delta t \le 60\text{s}$ and $C(t) \ge 0.80$.
2. `LAST_SEEN_HISTORICAL`: Valid historical sighting ($60\text{s} < \Delta t \le 24\text{ hours}$).
3. `STALE`: $\Delta t > 24\text{ hours}$. Sighting is outdated; high likelihood of relocation.
4. `UNCERTAIN`: $C(t) < 0.40$ or low initial detection confidence.
5. `UNKNOWN_LOCATION`: Object recognized on camera, but depth/room localization was unavailable.
6. `OBSERVED_ABSENT`: Camera inspected coordinate with high confidence, object was absent.

---

## 4. Getting Started & Running Locally

### Installation
Dependencies are standard and already compatible with Python 3.13:
```bash
pip install -r requirements.txt
```

### Running the Interactive Demonstration
Execute the self-contained demonstration script simulating realistic multi-room exploration and temporal decay:
```bash
python examples/demo.py
```

### Running the Test Suite
Run the comprehensive Pytest verification suite:
```bash
pytest tests/ -v
```

---

## 5. Integration Contracts & Alignment with Other Members

### 5.1 Member 1: Frontend Application (`ISpatialMemoryAdapter`)
Member 3's `MemoryManager` implements direct adapter translation methods:
- `get_nodes_adapter(user_id)`: Outputs `SpatialNode[]` array with `{ id, label, roomName, position: {x,y,z}, confidence, lastObservedTimestamp, tags }`.
- `search_item_adapter(user_id, item_label, target_room)`: Outputs `SpatialSearchResult` with `{ success, item, message, distanceEstimateMeters, relativeBearingDegrees }`.
- `anchor_item_adapter(user_id, item_label, coordinates, room_name)`: Translates frontend user anchors into registered items and user-confirmed observations.

### 5.2 Member 2: Edge-AI Inference Pipeline
When Member 2's on-device detector produces an object detection event, Member 3 ingests it via:
```python
memory.record_observation(ObservationEventCreate(
    user_id="user_123",
    object_label="cane",
    detection_confidence=0.94,
    location_confidence=0.90,
    location_source=LocationSource.EDGE_INFERRED,
    observation_source=ObservationSource.EDGE_CAMERA,
    pos_x=-0.5,
    pos_y=0.0,
    pos_z=2.1,
    room_name="Living Room"
))
```

### 5.3 Member 4: Cloud Backend (FastAPI)
Member 4 imports `MemoryManager` as a standard Python service:
```python
from spatial_memory import MemoryManager, SpatialMemoryConfig

config = SpatialMemoryConfig(db_path="/var/data/spatial_memory.db")
spatial_engine = MemoryManager(config)
```
No secondary FastAPI server is created, preserving clean architectural boundaries.

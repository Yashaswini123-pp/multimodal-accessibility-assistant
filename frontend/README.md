# Multimodal Accessibility Assistant — Frontend Application

> **Project:** Low-Latency, Hallucination-Safe Edge-Cloud Multimodal Web Assistant with Episodic Spatial Memory and Acoustic Aiming Guidance for Visually Impaired Autonomy  
> **Role:** Member 1 — Frontend & Human-Interface Architecture Lead

---

## 1. Overview & Architecture

This frontend is an industry-grade, research-oriented assistive technology web application designed to empower visually impaired individuals with spatial autonomy, acoustic directional aiming, and real-time sensory perception.

### Key Capabilities
- **React 19 & TypeScript:** High-performance, concurrent UI rendering with strict type safety.
- **WAI-ARIA & Screen Reader Support:** Dual ARIA live regions (`polite` and `assertive`), semantic landmarks, and integrated Web Speech API announcer.
- **Acoustic Aiming Guidance Engine:** Custom Web Audio API synthesizer utilizing stereo panning and dynamic pitch ramp pulses to guide user camera orientation toward physical objects.
- **Real Optical & Acoustic Sensory Feed:** Direct camera capture via `navigator.mediaDevices.getUserMedia` with rear/front switching and flashlight torch support; real-time microphone decibel VU meter and Web Speech API dictation.
- **Progressive Web App (PWA):** Offline capability, standalone manifest, installable on mobile devices with tactile haptic feedback.
- **Modular Adapter Contracts:** Clear, zero-mock API adapter interfaces for Member 2 (Edge-AI), Member 3 (Spatial Memory), and Member 4 (Cloud Backend).

---

## 2. Directory Structure

```
frontend/
├── index.html                   # HTML entry with accessible meta and theme configuration
├── package.json                 # Project dependencies and npm scripts
├── tsconfig.json                # TypeScript strict configuration
├── tsconfig.node.json           # Node configuration for Vite
├── vite.config.ts               # Vite configuration with React and VitePWA
├── tailwind.config.ts           # Tailwind configuration with accessible contrast palettes
├── postcss.config.js            # PostCSS configuration
├── README.md                    # This documentation file
├── public/
│   └── favicon.svg              # Accessible vision/acoustic icon
└── src/
    ├── main.tsx                 # React 19 DOM root mount
    ├── App.tsx                  # App root with navigation, modals, and hotkeys
    ├── index.css                # Tailwind directives & high-contrast WCAG AAA rules
    ├── types/
    │   ├── adapters.ts          # API contracts for Member 2, Member 3, and Member 4
    │   ├── telemetry.ts         # Latency, FPS, and hallucination safety types
    │   ├── navigation.ts        # Tab routing configurations
    │   ├── accessibility.ts     # A11y settings and announcement message types
    │   ├── spatial.ts           # Topological nodes, queries, and vector types
    │   └── index.ts             # Barrel type export
    ├── services/
    │   ├── adapters/
    │   │   ├── edgeAiAdapter.ts        # Standby adapter for Member 2 Edge-AI
    │   │   ├── spatialMemoryAdapter.ts # Standby adapter for Member 3 Spatial Memory
    │   │   └── backendAdapter.ts       # Standby adapter for Member 4 Cloud Backend
    │   ├── audio/
    │   │   ├── acousticAiming.ts       # Web Audio API stereo panning sound engine
    │   │   └── speechAnnouncer.ts      # Browser Web Speech synthesizer service
    │   ├── camera/
    │   │   └── cameraStreamService.ts  # MediaDevices camera capture and torch service
    │   └── telemetry/
    │       └── telemetryCollector.ts   # System stats and latency monitor
    ├── hooks/
    │   ├── useCamera.ts                # Camera stream lifecycle & FPS calculation
    │   ├── useMicrophone.ts            # Mic audio stream, VU meter, & speech dictation
    │   ├── useAcousticAiming.ts        # Directional sound triggers & orientation calibration
    │   ├── useAccessibility.ts         # Contrast, font scaling, & announcement hook
    │   ├── useSystemStatus.ts          # Module health and latency status hook
    │   └── useKeyboardShortcuts.ts     # Global hotkey listener (1-5, C, M, /, Esc, ?)
    ├── context/
    │   ├── AccessibilityContext.tsx    # Global accessibility state & persistence
    │   └── SystemStatusContext.tsx     # Centralized adapter telemetry context
    ├── components/
    │   ├── common/
    │   │   ├── Button.tsx              # Tactile, high-contrast accessible button
    │   │   ├── Card.tsx                # Accessible container with ARIA landmarks
    │   │   ├── StatusBadge.tsx         # Health & connection indicator badge
    │   │   ├── MetricTile.tsx          # Real-time latency & FPS display tile
    │   │   ├── LiveAnnouncer.tsx       # Invisible ARIA live region for screen readers
    │   │   └── Modal.tsx               # Focus-trapped accessible dialog
    │   ├── layout/
    │   │   ├── Header.tsx              # Accessible header with theme and audio toggles
    │   │   ├── Navigation.tsx          # 5-Tab bar with numeric shortcut badges
    │   │   └── Footer.tsx              # Research metadata and module architecture status
    │   ├── camera/
    │   │   ├── CameraPreview.tsx       # Live HTML5 video feed and reticle overlay
    │   │   ├── AimingCrosshairHUD.tsx  # Acoustic aiming compass & alignment reticle
    │   │   └── CameraControls.tsx      # Flip, torch, and camera selection controls
    │   ├── voice/
    │   │   ├── VoiceController.tsx     # Decibel VU meter and speech transcription
    │   │   └── CommandInput.tsx        # Accessible command prompt with suggestion chips
    │   └── status/
    │       ├── ConnectionMonitor.tsx   # Diagnostics modal for all team adapters
    │       └── ErrorBanner.tsx         # Accessible error alert banner
    └── pages/
        ├── DashboardPage.tsx           # Mission-control dashboard with telemetry
        ├── LiveAssistancePage.tsx      # Real-time camera, aiming reticle & voice controls
        ├── SpatialMemoryPage.tsx       # Topological room graph and landmark anchors
        ├── FindMyItemsPage.tsx         # Item homing with acoustic stereo guidance
        └── SettingsPage.tsx            # Full visual and auditory accessibility settings
```

---

## 3. Keyboard Shortcuts & Accessibility

| Shortcut | Action | Description |
|---|---|---|
| <kbd>1</kbd> | Jump to Dashboard | Overview of system telemetry and module health |
| <kbd>2</kbd> | Jump to Live Assistance | Camera feed, acoustic aiming HUD, and voice |
| <kbd>3</kbd> | Jump to Spatial Memory | Topological landmark anchors and room graph |
| <kbd>4</kbd> | Jump to Find My Items | Item search and acoustic stereo homing beacon |
| <kbd>5</kbd> | Jump to Settings | Accessibility, contrast, and voice speed settings |
| <kbd>C</kbd> | Toggle Camera | Start or stop live optical camera feed |
| <kbd>M</kbd> | Toggle Microphone | Activate or mute voice dictation |
| <kbd>/</kbd> | Focus Command Input | Move focus directly to user command prompt |
| <kbd>Esc</kbd> | Silence Audio | Cancel ongoing speech announcements and blur input |
| <kbd>?</kbd> | Shortcuts Cheat Sheet | Open keyboard navigation modal |

---

## 4. Inter-Module API Adapter Interfaces

The application adheres strictly to the research team's modular architecture:
- **`IEdgeAiAdapter` (Member 2):** Defines methods for streaming detections (`onDetections`), acoustic aiming vectors (`onAimingVector`), frame pulling (`processFrame`), and confidence gating (`setConfidenceThreshold`).
- **`ISpatialMemoryAdapter` (Member 3):** Defines methods for retrieving topological nodes (`getNodes`), querying item locations (`searchItem`), and anchoring new landmarks (`anchorItem`).
- **`IBackendAdapter` (Member 4):** Defines methods for cloud VLM fallback queries (`queryCloudVLM`), spatial memory cloud synchronization (`syncSpatialMemory`), and telemetry reporting (`reportTelemetry`).

All adapters run in explicit **`standby`** mode until real modules are connected, ensuring zero fake AI outputs or deceptive mock results.

---

## 5. Getting Started & Running Locally

### Prerequisites
- Node.js `v18+` or `v20+` (tested with Node `v26.x`)
- npm `v9+` or `v11+`

### Installation
From the repository root or `/frontend`:
```bash
cd frontend
npm install
```

### Development Server
Run Vite local development server:
```bash
npm run dev
```
The app will be available at `http://localhost:3000`.

### Type Checking & Build
Run TypeScript type-checker without emit:
```bash
npm run lint
```
Build for production:
```bash
npm run build
```
Preview production build:
```bash
npm run preview
```

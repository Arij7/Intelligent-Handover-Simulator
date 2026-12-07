# Intelligent Handover Simulator - Web Frontend

React + Vite dashboard to visualise and control a handover simulation between two base stations (BS1 at 0 m, BS2 at 1000 m).

## Two separate modes

The mode is chosen at start-up by `VITE_USE_LOCAL_SIMULATION` (see `.env.example`). The header badge always shows it.

| | MATLAB mode (`false`) | JS demo mode (`true`, default) |
|---|---|---|
| Who computes | **MATLAB** (`matlab -batch`) through the FastAPI backend | a simplified local JavaScript model |
| Start | one `POST /api/simulations/run`, then the browser **replays** the samples received (paced by the playback speed) | the model advances step by step in the browser |
| Analysis / Performance | `POST /api/analysis` (computed by MATLAB) | local model |
| If the API or MATLAB fails | explicit error message, **no fallback** | n/a |

In MATLAB mode no physics is computed in JavaScript: the browser only displays and replays what MATLAB returned.
Changing any parameter other than the playback speed discards the displayed trace; press Start to compute it again.

## Run

Backend (MATLAB mode only), in `web/backend`:

```powershell
.\run_backend.ps1
```

Frontend:

```powershell
npm install
npm run dev          # http://localhost:5173
npm run lint
npm run build
```

MATLAB mode: `.env.local` contains `VITE_USE_LOCAL_SIMULATION=false` and `VITE_API_BASE_URL=/api`. Restart `npm run dev` after editing it.
The first request can take several seconds: each call starts a MATLAB session.

## Stack
React, Vite, JavaScript, custom CSS, Recharts, Lucide React, SVG/CSS animations.

## Structure
- `src/config/simulationConfig.js`: single source of truth (parameters, ranges, defaults, colours).
- `src/services/simulationService.js`: REST entry points (`fetchSimulationRun`, `fetchAnalysis`, error handling) and the local demo model.
- `src/services/replay.js`: validation and replay of a MATLAB trace (no physics).
- `src/hooks/useSimulation.js`: Start / Pause / Resume / Reset, in both modes.
- `src/hooks/useAnalysis.js`: comparison of H = 0 / 3 / 5 dB (cached between pages, with `refresh()`).
- `src/components/`: reusable UI components. `src/pages/`: the six pages.

## Demo model (JS demo mode only)
PL(d) = PL(d0) + 10 n log10(d / d0), PL(d0) = 20 log10(4 pi d0 f / c) (f = 2 GHz, d0 = 1 m)
RSS = Pt - PL(d). Handover when RSS(neighbour) > RSS(serving) + H.
The noise defaults (sigma = 1.5 dB, seed 42) are those of the MATLAB experiment, but the JavaScript random generator differs
from MATLAB's, so noisy demo results do not match MATLAB's.

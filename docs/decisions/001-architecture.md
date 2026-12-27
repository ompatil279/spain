# 001 • One offline desktop runtime

Accepted for planning, 2026-12-26. Add directories only when their implementation lands. Keep acquisition separate from offline playback so an unavailable feed cannot change a recorded take.

```mermaid
flowchart TD
  A[Permitted extracts] --> B[GIS validation]
  B --> C[Versioned city package]
  B --> D[PostGIS]
  C --> E[SUMO worker]
  F[Paired scenarios] --> E
  E --> G[Tick replay]
  G --> H[Windows UE5]
  C --> H
  I[Art assets] --> H
  G --> J[Analysis]
  D --> J
  J --> K[FastAPI]
  K --> L[Operations console]
  L -->|Validated edits| F
```

|Path|Accountable owner and boundary|
|---|---|
|simulation|Unreal C++ lead owns fixed tick playback, cameras, weather, audio and pedestrians. Interpolate visuals per frame. SUMO owns vehicle poses and crossing coordination.|
|assets|Technical art owns Blender masters, rights, pivots, materials and Blueprint controls.|
|geospatial|GIS engineer owns provenance, projected geometry, conversion and QA.|
|ai|ML lead owns held-out evaluation, forecasts and simulation-only policies.|
|backend|Service lead owns authorization, run clock for connected jobs and snapshots.|
|dashboard|TypeScript lead owns operational views only.|
|database|Data engineer owns PostGIS migrations and immutable versions.|
|scenarios|Simulation scientist owns seeds, demand and reversible interventions.|
|tests|QA owns portable regressions and acceptance evidence.|
|benchmarks|Performance engineer owns traces and hardware-specific budgets.|
|infrastructure|Build engineer owns discovery, CI and packaging automation.|
|docs|Engineering lead owns decisions, blockers, progress and credits.|

## Original phase traceability

|Phase|Prompts|Required evidence|
|---|---|---|
|1 Research and architecture|00–02|Inventory, decisions, pilot map|
|2 UE project|05,20|Editor and game boot, input transitions|
|3 Barcelona GIS|02–04|Manifest, residuals, repeat hashes|
|4 Terrain and roads|06|300 m collision trace|
|5 Procedural buildings|07,18|Lot fixtures, façade inventory|
|6 Materials|08|Dry and wet comparisons|
|7 Furniture and vegetation|09|Six views and clearance review|
|8 Lighting and weather|13|Three matched times|
|9 Vehicles|10–11|Two seeded runs, tyre review|
|10 Pedestrians|12|20 crossing reviews|
|11 Public transport|19|Service exceptions and passenger ledger|
|12 Sound|14–15|Stems and two uninterrupted takes|
|13 AI prediction|23–25|Held-out baseline, model card and policy constraints|
|14 Management dashboard|21–22|Reconnect tests and paired exports|
|15 Assistant|27|Command audit and undo|
|16 Planning|16,26|Five paired runs and patch reversal|
|17 Optimization and testing|17,28|Three warmed 90 s 1080p traces, each p95 below 33.3 ms|
|18 Deployment and docs|17,29–30|Offline clean PC, credits, rollback and adjoining cell regression|

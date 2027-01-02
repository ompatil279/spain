# URBANX engineering record • 2026-12-26

## 01 • Portable foundation PASS

Prerequisite verified through GitHub connector, ompatil279/spain empty on main. Direct Git transport failed TLS validation. Initialized local main with matching origin. No prior project guidance, code, large files, history or defects to migrate. No push. AGENTS.md preserves 00.

- PASS discovery in human and JSON modes, see evidence/environment.json. Three tests passed including absent SUMO, failed binary and synthetic engine discovery. Verified LFS attributes on sample paths and ignore checks for raw, Saved and .env. Reviewed staged stat and whitespace. No assets staged.
- PASS setup and phase mapping in README and decisions/001-architecture.md. Workflow authored, hosted execution pending.
- BLOCKED Windows, SDK, UE5, GPU and VRAM validation on this Linux host. PDAL, SUMO, Docker and PostGIS unavailable or unverified. No app or performance claims. See README for workstation steps.

Next for 02 run `python -m unittest discover -s tests -v` before survey changes.

## 02 • Survey implementation 2026-12-27

Prerequisite 01 repeated before edits. See decisions/002-pilot.md for gate choices, sources, limitations and issues S1–S5.

|Check|Status and evidence|
|---|---|
|14 workbook hyperlinks, 3 originals, 4 offline inputs|PASS geospatial/manifest.json and inputs/sources.json. Private originals checked with --briefs. No raw sources in Git.|
|Missing, modified, extra inputs|PASS tests/test_integrity.py. Reproduced OSM subset from XML and checked both external ICGC files.|
|Square, nine complete review cells and buffer|PASS geospatial/pilot.geojson and pilot.svg inspected. 38 valid geometries, no interior overlap, all nine within imagery.|
|Foot graph|PASS 300.000 m horizontal WGS84 geodesic sum. Unverified on site.|
|Reference collection|PASS ten independent annotated image samples and six licensed photo links. See inputs/orthophoto.json and inputs/review.json.|
|Ground truth and camera alignment|BLOCKED field checks, dated signs, survey accuracy and calibrated current camera poses. No residual or appearance claim.|
|Windows UE5, hosted CI, performance|BLOCKED here. No assets, playable build, rendering or frame data yet.|

Next command from checkout is `python -m geospatial.integrity`, then repeat README checks. Prompt 03 can start contracts, clocks and transform fixtures. Keep the vertical datum, physical crossing decisions and survey accuracy open. Do not dispatch vehicles on either green axis or promote planning geometry to production. Stop after 02 pending the next assignment.

## 03 • 2026-12-27 • Portable checks PASS

Resumed from be60615. Verified survey inputs and all 11 prior tests before changes. Permanent player requirement in AGENTS.md. Implementation and commands in README and decisions/003-world.md.

|Check|Evidence|
|---|---|
|PASS frame and clock|simulation/frame.json, simulation/frame.py, tests/test_frame.py. Four cardinal directions, metre scaling, offset rejection, known turns, Madrid gap and fold. Maximum three-fixture geographic round-trip error below 0.000001 m. This measures arithmetic only.|
|PASS movement math|simulation/core/World.hpp and tests/world.cpp. GCC C++17 with exceptions disabled and undefined behaviour sanitizer. Irregular frame intervals agree, then 2,000 ticks of sideways movement and return on a synthetic plane.|
|PASS ten contracts|contracts/v1 and tests/test_model.py. Negative checks for duplicate keys, missing provenance references, bad units, nonfinite position, invalid height ordering and inconsistent clocks.|
|PASS offline recovery|tests/test_offline.py and contracts/offline.py. Reopened ten collections and 14 synthetic records. Separate 10 review polygons. Rejected corrupted Parquet and prevented overwrites.|
|PASS embedded PostGIS|database/001.sql and check.sql on PGlite 0.6.4 with PostGIS 3.7. Three GiST indexes, distance query, synchronized ticks, duplicate rejection, inverted roof rejection and zero remaining test rows.|
|BLOCKED native acceptance|Native database deployment, hosted CI, Windows, UE5, GPU, terrain, actual player collision, streaming and frame cost remain unverified. Vertical datum, survey accuracy and S1–S5 remain open.|

Next for 04 run `python -m geospatial.integrity` and `python -m unittest discover -s tests -v`. Preserve original OSM relations from the XML extract. Inspect LiDAR metadata before importing elevation. Keep free exploration independent of every recorded path.

## 04 • 27 December 2026 • GIS review package

User authorized publication to ompatil279/spain. Published 00–03 and 04 changes in separate commits. The GitHub connector recreated commits, so public IDs differ from prior local bundle IDs. Earlier no-push entries describe the status at their respective checkpoints.

|Check|Evidence and result|
|---|---|
|PASS topology and projection|geospatial/osm.py, tests/test_osm.py. Full XML retains 821 relations including 35 restrictions. Nine review cells and routing bounds. Quarantined 276 incomplete relations and one self-intersection. Missing lanes stay null.|
|PASS elevation import|PDAL 2.10.2, two verified ICGC v3.1 tiles, 4,380,685 relevant returns and 40,397 populated ground cells. Verified VLR despite missing WKT flag. Roof outlier and vegetation rejection tested.|
|PASS GIS export|geospatial/city.py, qa.py, audit.py. 3,402 building or part records, 941 links, 1,038 mapped trees and 523 controls across the routing area. Among 422 footprints with centroids inside the nine cells, 167 have medium support, 233 low and 22 unavailable. The full buffer has 1,626 unavailable.|
|PASS repeatability|Two crops from raw LAZ and independent imports. Both reopened feature hashes equal 421702fe7cc77389682cdf53c9f1e0d1769343cd44e006b510ea1785d67bc93c. Only GeoPackage container timestamps changed the file digest. See docs/evidence/04-manifest.json.|
|PASS regression|27 Python tests and standalone C++ checks. GitHub Actions run 52122399342 passed Windows, Ubuntu and embedded PostGIS jobs. No UE5 performance measurement.|
|BLOCKED absolute accuracy|2024 local versus 2025 territorial median image offset 0.25 m. P03 and P10 exceed 1 m. Seven matches uncertain. Ground residuals require independent corresponding survey coordinates. No sub-metre acceptance.|
|BLOCKED runtime approval|Candidate origin 25.657 m orthometric from 300 local returns. Confirm post-construction vertical tie, curbs, traffic permissions and signals. No DWG used. No collision or navigation approval.|

Next command is `python -m geospatial.audit ../city04` from the repository with the evidence pack. See decisions/004-gis.md. Prompt 05 can start the loader and free-exploration test scene independently. Windows UE5 build, player controls, collision and visual acceptance remain pending.

## 05 • 27 December 2026 • Free exploration calibration

Source and portable checks delivered. Windows acceptance remains open. See [005 build and verification](decisions/005-exploration.md) and [the source-data plan](evidence/pilot05.png).

|Check|Evidence and result|
|---|---|
|PASS offline conversion|simulation/convert.py and simulation/core/City.hpp. Two independent 04 exports produced identical bytes. 6,547 segments across 36 tiles including the origin. Missing, damaged, truncated and out-of-cell input rejected in tests/city.cpp.|
|PASS portable logic|33 Python tests including layout, spawn clearance and module boundaries. GCC 14.2 C++17 tests/world.cpp, city.cpp and clock.cpp passed with exceptions disabled and again with undefined behavior sanitizer. Includes detour, pause, one-step, reset and 1,200 ticks over 60 simulated seconds.|
|PASS CI|[Run 52124287141](https://github.com/ompatil279/spain/actions/runs/52124287141) passed Windows and Linux portable jobs and spatial database checks. No Unreal targets in CI.|
|BLOCKED editor and game|Linux host lacks UE, Windows SDK, PowerShell and GPU. UE 5.6 provisional. Build.ps1, Unreal C++ and editor Python integration remain unexecuted. No .umap generated.|
|BLOCKED live checks|Verify possession, input, pause, step, level restart, layer visibility, actual streaming, origin HUD, malformed payload and disconnected packaged launch. No measured frame cost or in-engine image.|
|BLOCKED geometry approval|The 04 survey and vertical tie issues remain open. Non-colliding review outlines and an authored flat floor only. No walkability or visual acceptance.|

Next command after setting UE_ROOT in Windows developer PowerShell is `.\simulation\UrbanX\Tools\Build.ps1 -CreateMap -Test -Package`. Resolve editor or runtime failures before accepting 05. Prompt 06 can use the frame and data contracts for greybox work. Its 300 m route and geometry checks require verified surfaces.

## 06 • 27 December 2026 • Provisional terrain and walk

PASS • simulation/greybox.py produced 36 tiles and 178 shell records. Independent city04 and city04b imports matched byte for byte. First run found 608 mismatched edges. Global noding reduced this to zero. simulation/walk.py sampled the proposed 299.898 m line 1,201 times each direction across five tile changes. No sampled wall or step flags. 37 portable tests passed. Blender 4.3.2 CPU render used 12 samples with denoising disabled because this build lacks OpenImageDenoise.

BLOCKED • No Windows UE5 run, navmesh verification, player recording, surveyed accessibility, field tie or performance acceptance. 3,391 weak grid points. Missing eastern shells. See [method, images and commands](decisions/006-greybox.md). Next independent check is `python -m simulation.walk simulation/UrbanX/Content/UrbanXData/Grey ../published06`. Art experiments stay separate pending geometry approval.

## 07–09 • 28 December 2026 • Corner experiments

PASS • Two builds and FBX reimports in Blender 4.3.2 returned 13 meshes, 11 slots and a 21.247 m frontage. art/kit.py regenerates deterministic openings and railings with override tests. art/install.py removes the obstructing façade on both tiles. The full kit has 77 collision boxes. Blender export, assembly and material commands are in [007-corner](decisions/007-corner.md).

PASS • art/compare.py generated six matched cameras. Mean dry versus damp RGB changes measured 18.97, 13.52 and 8.55 levels at 1, 10 and 30 m. art/place.py instantiated 252 trees, 24 benches, 21 rack groups and 5 bins from 308 candidates. Six excluded for conflicts. 43 portable tests passed including both walk directions and placement clearances.

BLOCKED • Exact façade and camera matches, city inventory and species, human production-hour forecast, final art, operating businesses, Unreal navmesh, collisions and shader budget. No asset fidelity approval. Rebuild with the commands in decision 007 before modifying overrides.

## 10–12 • 28 December 2026 • Synthetic mobility review

PASS • SUMO 1.26.0 and TraCI ran twice with continuous lane changes. 106 arrivals from 106 requested trips across 17,393 ticks per run. No logged teleports or collisions. Identical signal, actor and demand hashes. Alignment review caught named sidewalks treated as shared streets. Rebuilt meshes from two source exports and repeated the walk with zero unmatched edges. The updated location filter accepts 248 trees, 24 benches, 21 rack groups and 5 bins. The earlier Blender image predates this correction.

PASS • tests/replay.cpp read 27,175 samples from the packaged 19 h clip with the undefined behavior sanitizer. Five blocks rebuilt identically. Negative malformed-input and heading-wrap checks passed. tests/clock.cpp passed seek and speed changes.

PASS • Two protected trials matched 20 pedestrian events and 24 vehicle arrivals over 2,196 ticks. No sampled clipping, separation or priority violations. See [traffic reproduction and limitations](decisions/010-traffic.md).

BLOCKED • No arbitrary routing approval. Incomplete turn relations, unrelated signal warnings, 5,067 shared-surface motor samples, unknown curb levels and missing street evidence. Unreal vehicle rendering, wheel contacts, ten-minute live review and pedestrian animation remain untested. Next command is `python -m unittest discover -s tests -v`.

## 12 continuation and 13 • 28 December 2026

PASS • `python -m simulation.routines` exports a separate minute of plaza activity for 11 synthetic walkers. Tests cover blocked paths, family separation, avoidance, destination occupancy and shelter changes. Roles describe intended activity. Visual proxies do not perform full gestures or building transitions. tests/replay.cpp checks 5,064 plaza samples after interpolation. The coupled alternative rebuilt byte-identically with 5,079 pedestrian samples and rejects green-phase crossings. Use -UrbanProtected with the grey map for that trial. Traffic-only is still the default road replay. Curb heights and foot contact remain unverified.

PASS • tests/weather.cpp checks solar seasons, transitions, drying, rewind and invalid inputs. Blender CPU captures appear in [013-atmosphere](decisions/013-atmosphere.md). Offline observation tests cover historical selection, privacy and outages using synthetic data. No live key or live observations used.

BLOCKED • Windows build, in-engine shader and emitter assignment, indoor weather, performance, expanded storm presets and street-level acceptance. Use the Windows instructions in decision 006 and the offline checks in 013.

## 14–17 • 28 December 2026 • Source candidate

PASS • [Audio review](decisions/014-sound.md). A generated ambience master was trimmed into a 22 s loop. tests/sound.cpp and sound/export.py produced a 24 s indoor transition test and separate stems. Reviewed both iterations. Final peak 0.16718 and RMS 0.03072 full scale. Intelligible dialogue, full event layers and spatial playback remain unverified.

PASS • benchmarks/guide.py proposed a 63.059 m free-walk rehearsal. Initial timing conflicted with pedestrians at two locations. Revised positions cleared the offline proximity checks. K and L are trace observers, with no pawn control. benchmarks/review.py rejects interrupted, mismatched or invalid captures. These tests use labelled fixtures only.

PASS • [Paired SUMO experiment](decisions/016-intervention.md). Five matched seeds and an equal no-change control. Both arms completed 120/120 trips. Mean paired changes were +1.77 s in per-run median time and +5.0852 m in p95 queue. This is synthetic and not a forecast.

PASS • Fresh Blender rebuild and FBX reimport with the revised surfaces, placements and shop details. New 08, 09 and 13 evidence supersedes the earlier render versions. Mean 10 m display change is now 13.51 levels. The 53-file runtime preflight also passed after a clean corner regeneration. 59 Python tests and six standalone C++ executables cover portable functions. GitHub run 52162010502 passed Windows and Linux portable checks plus the spatial job.

BLOCKED • The host has no Windows SDK, UE editor or target GPU. Nothing was cooked, launched on a clean PC or filmed in Unreal. Shader quality, lighting, weather assets, signal conflicts, field measurements, performance and scene fidelity remain open. The [seven acceptance checks](decisions/017-release.md) govern release. Next command on a configured Windows Git checkout is `.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package`. Hold 18 mass production until corner review passes.

## 18 hold and 19 independent transit experiment • 28 December 2026

BLOCKED • No nine-block expansion before the corner passes the manual review. GitHub run 52162446048 passed the Windows and Ubuntu portable jobs and spatial job, including payload regeneration and Windows script parsing. This does not check Unreal compilation.

PASS • [Offline transit](decisions/019-transit.md). The seven new tests cover the fixed-trip GTFS reader, exceptions and expiry, after-midnight and DST clocks, schedule-to-passenger replay, capacity, missed transfers, unload ordering and late boarding during a hold. All 66 Python tests passed locally. Reproduce the [four-passenger evidence](evidence/transit19.json) with `python -m traffic.transit`.

BLOCKED • Real service mapping, passenger animation and live validation await a permitted timetable, reviewed route and working engine. The next on-device acceptance command remains `.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package`.

## 20 • 28 December 2026 • Free exploration and driver handoff

PARTIAL • [Controls and acceptance procedure](decisions/020-exploration.md). UrbanExploration.cpp and UrbanGameMode add anchored camera changes, third-person proxy, drone, overview, planning measurements, subject selection, photo poses, recovery, controller input and configurable movement. The diagnostics overlay is opt-in. Sequencer requires a reviewed camera track. The packaged pilot deliberately refuses driving requests in read-only replay.

PASS • 73 Python tests. Seven portable C++ executables compiled with warnings as errors and undefined-behaviour checks. All passed. The policy matrix covers all 100 ordered view pairs under three prerequisite sets. All 53 data files verified. The two 80-step synthetic SUMO trials matched and the vehicle resumed at 2.304765 m/s after one second. Run `python -m traffic.driver_trial` after installing traffic/requirements.txt. GitHub run 52222662814 passed spatial, Windows portable and Linux portable checks.

BLOCKED • No UE installation, Windows SDK, interactive Chaos vehicle, live game bridge or suitable GPU on this host. Camera and driving acceptance, hardware controls, in-engine photo reload, visual evidence and profiling remain open. Next command on a configured UE 5.6 Windows host is `.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package`. Run the expanded UrbanX.Pilot smoke test before recording the free detour. Keep the 18 expansion hold.

## 21 • 28 December 2026 • Optional control service

PASS • [Control service and screenshot](decisions/021-control.md). FastAPI, PostgreSQL, PostGIS camera migration, bounded reconnectable v1 stream, worker leases, operator receipts, revisions, audit and cancellation. The desktop remains independent. Five control integration tests and a real Uvicorn socket reconnect passed. SUMO 1.26.0 executed ten synthetic jobs and matched all five reference pairs with 240/240 completed trips. Run 52223927748 checked Docker Compose API health, database migrations, portable and spatial tests.

OPEN • Local workstation scope only. Shared role identities, no external TLS, no production load profile, weather metadata only and no live UE integration. The Docker worker requires the separately generated network. Worker execution was tested on Linux outside Docker. No changes to the 18 visual acceptance hold. Next command after the [network setup](decisions/021-control.md) is `docker compose up --build --wait`. Prompt 22 can consume the control API.

## 22 • 28 December 2026 • Operations console

PASS • [Setup, data sources, results and screenshots](decisions/022-console.md). The Next.js console uses a local north-up map and the optional control service. Paired job submission and replay frames require database/004.sql. Playback is separate from the desktop clock. The browser test launched seed 280, matched both run outcomes and the exported deltas to Prompt 16, and verified keyboard lane selection, playback, layer controls, a saved view, mobile layout, loading, empty, viewer refusal, failed arm, stale and reconnect states. Six API integration tests, 73 portable Python tests, the spatial migration, TypeScript and the production build passed. GitHub run 52281928508 passed all five jobs.

OPEN • The worker experiment remains synthetic. No independent street calibration, city-wide traffic, live weather, Unreal camera integration or AI inference. No GPU performance measurement. The Prompt 18 corner review remains mandatory. Next command after the service and migration setup is `cd dashboard && npm ci && npm run build && npm start`. Prompt 23 requires independent traffic data.

## 23 • 28 December 2026 • Independent traffic calibration

PASS • [Method, sources and commands](decisions/023-calibration.md), [browser screenshot](evidence/URBANX-Step-23.png), [audit summary](evidence/23-summary.json). Ingested 534 municipal state records, checked the archived section and itinerary definitions and found 20 candidate sections across 131 directed network edges. Tested review revisions, gaps, missing values, direction, overlap, forecast exclusion, chronological separation, paired scoring and error export. All 84 portable Python tests passed. A separate 300-second synthetic SUMO speed probe returned seven sampled edges.

BLOCKED • One unique five-minute state bin, a 2016 inventory archive, no independently approved links and no aligned holdout. Accuracy, recall and baseline improvement are unscored. Simulation remains synthetic. Keep 18 on hold. Next capture command is `python -m traffic.collect_states ../states23`. For 24, build only independent forecast tooling until dated observations and review evidence are available.

## 24 • 28 December 2026 • Traffic forecasts and anomaly detection

PASS • [Model card and commands](decisions/024-forecast.md), [browser capture](evidence/URBANX-Step-24.png). All 91 portable tests passed. The 15, 30 and 60 minute synthetic comparisons used two rolling periods and a fixed final day. Weekly forecasts beat boosting at every horizon. Isolation Forest produced 292 false alerts. Both models remain experimental. No change to player controls or UE rendering.

BLOCKED • Two municipal snapshots, zero approved mappings, no independently reviewed alerts. The observed section 274 trial refused the unapproved link. Continue collection with `python -m traffic.collect_states ../states23`. Preserve the Step 18 visual hold. Step 25 starts with verifying a signalized junction and its pedestrian movements before policy experiments in isolation.

## 25 • 28 December 2026 • Isolated signal policy trials

PASS • [Reproduction and decision](decisions/025-signals.md), [screenshot](evidence/URBANX-Step-25.png), [results](evidence/25-results.json). Verified the mapped Aragó signal and crossing against the source and SUMO topology. Ran 97 portable tests, the SB3 environment checker and two identical 90-trial offline queue comparisons including sensor loss. Fixed and responsive passed the fixture.

FAIL • PPO breached the 100-second motor wait limit in nine trials and was rejected. No live or UE connection. Real timings, linked junctions, microscopic validation and the Step 18 visual gate remain open. Reproduce with `python -m traffic.signal_trial ../core.osm ../traffic10 ../trial25` after setup. Step 26 begins with immutable network baselines and reversible scenario edits.

## 26 • 28 December 2026 • Reversible planning scenarios

PASS • [Methods and commands](decisions/026-planning.md), [screenshot](evidence/URBANX-Step-26.png), [paired results](evidence/26-planning.json). All 101 portable tests passed. The browser applied, exported and undid eleven edit types. Preflight rejected a disconnected bike link. Sixteen SUMO runs including the repeated control completed. Three of nine eligible car journeys switched at the 30% target. The 60% arm ranked first on average stopped time.

OPEN • Two modelled edit types, nine preview-only types. No walking or transit demand estimates. Synthetic corridor results only. The Step 18 visual hold remains in place. Next command after network setup is `python -m traffic.mode_trial ../traffic10 ../trial26`. Step 27 starts with a typed command registry and source-linked responses.

## 27 • 29 December 2026 • City assistant

PASS • [Setup, evidence and checks](decisions/027-assistant.md) and [browser capture](evidence/URBANX-Step-27.png). 109 portable tests passed. Verified desktop and mobile layout, all requested examples, local inference fallback, confirmation, durable undo, cited pilot results and limited coverage. On two SUMO builds all 34 trips completed and Aragó lane 0 reopened after the timed closure. Launch with `python -m assistant.server ../assistant.sqlite`.

OPEN • Local inference protocol tested with mocks and an unavailable endpoint only. Weather, tour and pedestrian proposals have no live UE integration. No Barceloneta coverage. Preserve the Step 18 visual hold. Step 28 requires a measured Unreal Insights baseline before quality changes. Begin on a UE 5.6 Windows host with `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package`.

## 28 • 29 December 2026 • Performance instrumentation and portable baseline

PASS • [Capture and review procedure](decisions/028-performance.md), [portable benchmark screenshot](evidence/URBANX-Step-28.png) and [CPU measurements](evidence/28-replay.csv). 112 Python tests and seven standalone C++ suites passed. Preflight verified 53 payloads. Three replay passes each produced 27,175 poses across 2,803 frames. Only the 100–300 m origin band was populated. Implemented trace scopes, a five-preset capture matrix, wet-night plaza repetition, a 600-second traversal option and comparison checks. The stress flags are opt-in.

BLOCKED • No Windows UE 5.6 build, GPU, PowerShell runtime or packaged Insights traces on this host. UE compilation, preset captures, outcome logs, matched close-ups, VRAM, pop-in, gameplay FPS and before/after tuning remain open. No quality changes or district release. Preserve the Step 18 hold. Next command on a configured Windows host is `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package`. Initialize the evidence folder with `python -m benchmarks.budget ../baseline28 --init` and follow the capture procedure before considering Step 29 release acceptance.

## 29 • 30 December 2026 • Internal release audit

HOLD • [Decision, issues, setup and rollback](decisions/029-audit.md), [browser capture](evidence/URBANX-Step-29.png) and [regression evidence](evidence/29-regression.json). No tag, public release, district expansion or UE acceptance. v1.0 lacks Windows and street-level evidence. v1.5 lacks independent validation and PPO remains rejected. Only the synthetic scenario robustness row passed.

PASS • Clean 64fa49c worktree, verified private brief and survey hashes, two matching GIS imports, protected replay byte match, five paired scenario seeds, nine forecast evaluations and 90 signal trials reproduced. 116 Python tests including four new audit controls, seven C++ suites, six disposable PostgreSQL API tests, separate spatial migrations, dashboard build and type check, and two Chromium checks passed. Screened 362 tracked paths. The private review archive verified with SHA-256 29b279ec28186cd863e5fd4140ae76b031962fcc40772863fc8333c2e8c4d9ce.

BLOCKED • No Windows SDK, UE 5.6, GPU or Docker here. The ZIP contains review evidence only. Preserve the Step 18 hold. Next command on a configured Windows host is `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package`. Complete the missing performance, visual, motion, ground survey, calibration and rights checks before release or expansion.

## 30 • 30 December 2026 • District preflight

PASS • [Decision, commands, queue and cost](decisions/030-expansion.md) and [GIS screenshot](evidence/URBANX-Step-30.png). The audited Step 04 import supports a 436.12 m footway trace to Passeig de Gràcia across ten cells. C++ and Python agreed on 22 transitions out and back. All 13 reloads matched. Three rebuilds matched byte for byte. Madrid fixture, disconnected sinks and failure isolation passed. All 122 Python tests, seven existing C++ suites, the corridor probe and 53 review payload checks passed.

BLOCKED • The pilot remains unchanged. No UE 5.6 Windows GPU run, live streaming proof, ground tie, complete western coverage or accepted production labour log. Keep Steps 18 and 29 on hold. Next run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on Windows and gather both street-level takes and the unscripted return before activating any neighbour.

## 31 • 30 December 2026 • Pilot continuation after the prompt book

PASS • [Shop controls, tests and limitations](decisions/031-shops.md). Added simulation-clock café and book orders, tagged counters, upgraded interiors, Catalan prompts and a UE smoke check. All 124 Python tests, eight portable C++ suites and 53 payload checks passed. The shop suite also passed with undefined-behaviour sanitization. Offline collision checks cover the authored furniture and both counter approaches. Blender previews show the [café](evidence/URBANX-Cafe-31.jpg) and [bookshop](evidence/URBANX-Books-31.jpg).

BLOCKED • Windows UE 5.6 build and GPU unavailable. The new UE automation, player interaction, frame costs and live visual gates remain untested. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on the configured Windows machine. Verify the two shops and the free detour before recording morning and wet dusk. Keep release and expansion on hold.

## 32 • 30 December 2026 • Shop employees and repeated service

PASS • [Staff design, commands and acceptance](decisions/032-staff.md). Portable animation and history tests, shared UE/Blender skeleton, counter-owned staff actors, repeat orders, station clearance and CI coverage. All 125 Python tests, nine portable C++ suites and 53 locked payload checks passed. Sanitized staff and shop checks passed. [Café](evidence/URBANX-Cafe-Staff-32.jpg) and [bookshop](evidence/URBANX-Books-Staff-32.jpg) review renders completed. No geographic or payload changes.

BLOCKED • The employees are review proxies. Skeletal art, actual handoffs, staff dialogue, Unreal compile, game interaction and GPU performance remain outstanding. Use the Windows verification sequence in the decision document before activating further districts or releasing the build.

## 33 • 31 December 2026 • Visible orders at the Girona counters

PASS • [Pickup design and verification](decisions/033-pickups.md). Added shared pickup models, tile-owned visibility, nonblocking props and Unreal automation coverage. Local checks passed for 126 Python tests, ten portable C++ suites, the sanitized pickup test and all 53 locked payloads. Blender previews show the [coffee](evidence/URBANX-cafe-33.jpg) and [reserved book](evidence/URBANX-books-33.jpg).

BLOCKED • Windows UE 5.6 and GPU testing remain unavailable. The smoke test is written and unexecuted. The employees remain proxies and there is no hand-to-hand animation. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on Windows. Retain the Step 18 and 29 holds.

## 34 • 31 December 2026 • Customer queues

PASS • [Queue logic, commands and limitations](decisions/034-queues.md). Two visitors per shop with deterministic service, waiting, collection and departure. 127 Python tests, 11 portable C++ suites, the sanitized queue test and 53 payload checks passed. Blender previews show the [café](evidence/URBANX-cafe-34.jpg) and [bookshop](evidence/URBANX-books-34.jpg).

BLOCKED • Windows UE 5.6 and GPU unavailable. Native smoke checks and frame costs remain unverified. Routes are authored and lack dynamic pedestrian avoidance. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on Windows before accepting gameplay. Retain the Step 18 and 29 holds.

## 35 • 31 December 2026 • Shop doorway clearance

PASS • [Clearance logic and reproduction](decisions/035-clearance.md). The [offline doorway test](evidence/URBANX-Doorway-35.png) measured a 2.60 s wait and resumed entry. 12 portable C++ suites, sanitized clearance checks, 127 Python tests and 53 payload checks passed.

BLOCKED • Windows UE 5.6 build, native smoke tests, gameplay capture and GPU timing remain pending. Run the native acceptance procedure above. Customers can wait but cannot reroute. Retain the Step 18 and 29 holds.

## 36 • 1 January 2027 • Interior pedestrian detours

PASS • [Route decisions, commands and limitations](decisions/036-bypass.md). Both shop queues can bypass a persistent bystander on the interior crossing lanes. The [offline C++ trace](evidence/URBANX-Bypass-36.png) records the first café visitor reaching the counter at 5.70 s. All 14 portable C++ suites passed with undefined behavior checks, 128 Python tests passed and preflight verified 53 payloads. The original doorway probe was unchanged.

BLOCKED • Windows UE 5.6, live gameplay capture and GPU timing are pending. Next run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and the native acceptance checks above. Doorways stay single file and a blocked active detour waits. Keep the Step 18 and 29 holds.

## 37 • 1 January 2027 • Adaptive plaza walking

PASS • [Route reservations, CPU measurements and commands](decisions/037-plaza.md). The [offline two-walker trace](evidence/URBANX-Plaza-37.png) shows slowing, waiting and recovery. All 16 portable C++ suites passed with undefined behavior checks, including 606,825 pairwise checks. 128 Python tests passed and preflight verified 53 payloads.

BLOCKED • Windows UE 5.6 gameplay, surface traces, visual acceptance and GPU timing remain pending. Next run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and the native checks above. Dynamic spacing is limited to the pilot plaza. Persistent obstructions still require waiting. Keep the Step 18 and 29 holds.

## 38 • 1 January 2027 • Plaza detours

PASS • [Design, reproduction and constraints](decisions/038-detours.md). The [offline café approach](evidence/URBANX-Detour-38.png) shows a walker passing a persistent player obstacle. All 18 C++ suites passed with undefined behavior checks, 129 Python tests passed and preflight verified 53 payloads. The previous two-walker fixture still matches byte for byte.

BLOCKED • Windows UE 5.6 gameplay, visual acceptance and GPU cost remain pending. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and the native checks above. The planner permits one active plaza detour and waits when no clear path exists. Retain the Step 18 and 29 holds.

## 39 • 1 January 2027 • Concurrent detours and walking companions

PASS • [Reservation rules and reproduction](decisions/039-companions.md). The [offline comparison](evidence/URBANX-Companions-39.png) shows two concurrent detours and a companion waiting. All 18 portable C++ suites passed with undefined behavior checks, including group timeout, turn rate, rewind and 606,594 spacing comparisons. 129 Python tests passed. Preflight verified 53 payloads.

BLOCKED • Windows UE 5.6 gameplay, foot contact and GPU timing await the native checks above. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package`. Companion behavior is specific to the scheduled family pair. The grid still has angular corners. Retain Step 18 and 29 holds.

## 40 • 1 January 2027 • Curved detours and plaza gait

PASS • [Movement, checks and limitations](decisions/040-gait.md). The [Blender comparison](evidence/URBANX-Gait-40.jpg) shows rest, swing and an 8 cm raised contact. All 18 portable C++ suites passed with undefined behavior checks, including 606,594 peer spacing comparisons. 129 Python tests passed and 53 payloads verified.

BLOCKED • UE 5.6 compilation, native shoe-height smoke checks, live foot contact and GPU costs remain unverified. Next run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on Windows. Walking proxies still need evaluation for sliding through turns. Retain the Step 18 and 29 holds.

## 41 • 2 January 2027 • Skeletal plaza walkers

PASS • [Character pipeline, results and commands](decisions/041-walkers.md). Three original 17-bone profiles passed Blender FBX round trips and deformation checks. [Blender preview](evidence/URBANX-Rigs-41.jpg). All 18 portable C++ suites passed including 4,320 retargeted poses, 133 Python tests passed and preflight verified 53 payloads.

BLOCKED • Windows UE 5.6 build, real editor import, live skinning, gameplay capture and GPU timing remain pending. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package` with Blender available. The optional characters are stylized and only used for regular plaza walkers. Keep Step 18 and 29 holds.

## 42 • 2 January 2027 • Head movement, idle motion and character detail

PASS • [Reproduction and limitations](decisions/042-idle.md). All three rigs passed Blender reimport, pose and skin checks. [Close-up](evidence/URBANX-Idle-42.jpg). All 18 portable C++ suites passed including 14,400 idle samples, 135 Python tests passed and 53 review payloads verified. The six-second Blender preview decoded at 20 fps.

BLOCKED • UE 5.6 import, live animation, gameplay capture and GPU cost require Windows. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package` in a clean checkout. Blender fabric bump and sheen remain preview-only. Retain Step 18 and 29 holds.

## 43 • 2 January 2027 • Plaza attention, blinks and expressions

PASS • [Implementation, checks and reproduction](decisions/043-reactions.md). All 18 portable C++ suites and 137 Python tests passed. Preflight verified 53 payloads. Three 25-bone walkers passed Blender FBX reimport and skin deformation checks. [Expression comparison](evidence/URBANX-Expressions-43.jpg) and [group preview](evidence/URBANX-Reactions-43.jpg). The six-second motion study decoded at 20 fps.

BLOCKED • UE 5.6 compilation, in-game collision traces, native import, free exploration capture and GPU cost require Windows. Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package` in a clean checkout. The character studies remain stylized. Keep the Step 18 and 29 holds.

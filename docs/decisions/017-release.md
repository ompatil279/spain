# 015–017 • Pilot verification and build

The deliverable is a 0.1 development source candidate. It lacks a cooked executable and the two real-time captures. Keep this pilot boundary until the six-view and walking reviews pass.

## Build on Windows

Use a clean Git checkout, Python 3.12, Visual Studio C++ tools, Windows SDK and Unreal Engine 5.6. Use a short directory without spaces for the checkout. Run in a developer PowerShell.

```powershell
$env:UE_ROOT = 'C:\Program Files\Epic Games\UE_5.6'
python -m pip install -r requirements.txt
python -m unittest discover -s tests
if ($LASTEXITCODE) { throw 'Portable checks failed' }
.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package
```

The wrapper generates missing paired corner data, verifies 53 approved-for-review payloads, builds Editor and Game, generates the partitioned Pilot map, runs the automation smoke test and invokes BuildCookRun. Use the same command without -CreateMap for an existing current map. It archives under simulation/UrbanX/Saved/Offline with checksums adjacent. Existing map files are protected. For the original flat fixture use [005](005-exploration.md) separately. A changed payload requires a reviewed lock update. Never transfer your private data cache.

Copy the archive to a clean Windows host without local project paths. Check every hash, disable networking, launch UrbanX.exe at 1920 × 1080 and keep the log. Test default spawn, movement, controls, continuous streaming, backtracking, audio, credits and reset. Verify the alternate run with -UrbanProtected. The extra option uses dedicated signal, pedestrian and vehicle traces. No city-wide route permissions follow from this trial.

|Keys|Function|
|---|---|
|WASD, mouse|Walk and look freely|
|P, period|Pause simulation and advance one tick|
|Left, right|Seek −5 or +5 simulation seconds|
|Up, down|Scale simulation speed from 0.25× to 4×|
|T, V|Preview time and weather|
|H, C, G, M|HUD, credits, quality preset, audio|
|K, L|Start a 60 s take trace or 90 s benchmark trace. Press either again to interrupt.|
|R|Reload the level|

## Manual visual gate

[The 63.059 m rehearsal](../evidence/15-guide.json) is an optional guide in local east and north metres. It is not loaded by the player. The first approach conflicted with two plaza users. Moving two guide points removed all sampled conflicts for a synchronized start. Walk inside the west café and seek back to tick zero before starting. Use K and a separate real-time screen and audio recorder. The trace is CSV only. Keep walking through each interval, exit the doorway, check the storefronts, turn across the plaza and look back at the western chamfer. Repeat at wet dusk, with the same inputs and no scripted camera. Verify visible wetness before tagging the recording. The weather selector is only a request. Passing combinations of keys do not prove reflections. The crossing trial does not authorize a bicycle in the signature shot. Stage that cue only after checking its connection and timing. Repeat a free detour and the separate [300 m review](006-greybox.md).

Run three warmed-up L traces over the same 90 s route with the same graphics settings. Keep the raw CSV files in Saved/Traces. Also record a hardware inventory, build commit, settings, driver and Unreal Insights CPU/GPU traces. The player logger records elapsed time, camera, tick, scenario controls, viewport and process memory. It does not measure GPU memory or provide video. Copy the traces to the checkout for review.

```
python -m benchmarks.review --seconds 60 morning.csv dusk.csv
python -m benchmarks.review run1.csv run2.csv run3.csv
```

Checks reject missing frames, drift, interruption, discontinuities, insufficient movement, duplicate runs, changes to settings recorded in the trace, route differences over 1.5 m at one-second samples and wrong benchmark resolution. Inspect eye height, orientation, full route, visibility and material state independently.

## Workbook status

|Gate|Result and missing evidence|
|---|---|
|Map alignment|BLOCKED. Independent survey residuals and changed curbs.|
|Six-view visual match|BLOCKED. Incomplete camera poses, provisional geometry, art and species.|
|Motion|PARTIAL. Repeatable synthetic replays, no ten-minute peak or real player captures.|
|Performance|BLOCKED. No named Windows GPU, three profiled runs, VRAM, frame-time or hitch evidence. Target p95 below 33.3 ms in each run.|
|Calibration|BLOCKED. No independent observations, held-out labels or baseline comparison.|
|Scenario robustness|PASS for limited synthetic tests only. [Five matched seeds](016-intervention.md).|
|Distribution|PARTIAL. Source payloads hashed, credits recorded. Clean-machine cooking, archive contents, licensing and offline launch require review.|

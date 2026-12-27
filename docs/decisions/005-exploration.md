# 005 • First-person calibration in Eixample

UE 5.6 is a provisional Win64 target. No engine was detected on the development host. The editor generates Pilot locally. No binary map, screenshot or successful Unreal build is implied.

![GIS review plan with player start and origin](../evidence/pilot05.png)

## Data and boundaries

The plan covers the central 288 m of a 384 m square. Run `python -m simulation.preview` to redraw it. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. The derived Eixample.uxcity data is available in this repository under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [GIS provenance](004-gis.md). Retain attribution in captures and distributions.

Girona × Consell de Cent uses [node 11142084213](https://www.openstreetmap.org/node/11142084213), 41.3949996 N, 2.1709084 E. The ground marker at UE XY (0,0) represents EPSG:25831 E 430689.754 m, N 4582938.882 m. +X follows grid north and +Y east. The HUD reports capsule XY. Spawn at (-350,-250,105) cm should read E 430687.254 and N 4582935.382. Floor Z is authored zero. Do not infer elevation from this scene.

The checked-in ASCII review package comes from a pinned Prompt 04 feature revision. Run `python -m simulation.convert ../city04 --check` to compare another audited export. The loader checks the header, count, CRC, IDs, layers and cell bounds. CRC catches accidental damage. Only load trusted packages. The subsystem retains the small package in memory. World Partition controls the spatial actor overlays, independently of simulation time. The engine runtime grid can group multiple 64 m source tiles. Its default loading range may keep this entire test area resident. Verify residency with the streaming debugger before claiming eviction. Larger districts will require an indexed file and measured streaming budgets.

Terrain has 36 test floor tiles and four perimeter walls. Four origin tiles stay loaded for spawn. Roads and Buildings each have 36 spatial actors that instantiate non-colliding line segments at BeginPlay. Gaps, overlapping parts and incomplete ways remain visible. Debug contains a 1 m cube, an origin marker and a north arrow. No scripted route owns the camera. The terrain, debug objects and lighting are calibration fixtures. Surveyed collision, ramps, building shells and navigation await 06.

## Windows commands

Use a clean checkout without generated assets, UE 5.6, the matching Visual Studio toolchain and Windows SDK. Close other editor sessions for this project. Use developer PowerShell at the repository root.

```powershell
$env:UE_ROOT = 'C:\Program Files\Epic Games\UE_5.6'
python infrastructure/check.py --json --require compiler windows_sdk ue5 git_lfs
if ($LASTEXITCODE) { throw 'Resolve workstation prerequisites' }
.\simulation\UrbanX\Tools\Build.ps1 -CreateMap -Test -Package
$project = (Resolve-Path .\simulation\UrbanX\UrbanX.uproject).Path
& "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor.exe" $project /Game/UrbanX/Maps/Pilot -game -log
```

The script builds UrbanXEditor and UrbanX in Development, runs import_pilot.py in a fresh editor process and checks the map receipt. It refuses to overwrite existing assets. On a partial import preserve logs and use a new clean worktree. For a previously generated map omit -CreateMap. Omit -game on the last command to inspect the scene in the editor. Logs, automation reports and archived Win64 build are under simulation/UrbanX/Saved in Logs, Tests and Offline respectively. Inspect external actor packages and Git LFS coverage before adding any generated content.

## Acceptance procedure

1. Require UrbanX.Pilot.SpawnAndClock to pass in the automation report. Verify four activated runtime data layers and enabled streaming in the editor. Check the log for 6,547 segments and a possessed walker. Capture HUD and origin marker together and compare to the plan.
2. Walk with WASD and look with mouse. Check the scale cube against 100 cm. Toggle H. Pause simulation with P and keep moving. Period advances exactly one tick per press while frozen. Press P again and verify 20 ticks per simulation second. Restart with R after moving. Check spawn, a fresh clock and single input response.
3. Cross the ±64 m boundaries, improvise a detour, turn back and compare position, overlays and tick continuity. Test floor seams and the perimeter. Record Unreal Insights CPU/GPU times, memory, loading events and hitches on the target machine.
4. Launch the archived UrbanX.exe with networking disconnected and the editor closed. Check the same origin, controls and data count. In a disposable uncooked checkout truncate a copy of the payload in place and launch with -game. Require an error log, INVALID GIS and no overlays while the floor remains usable. Restore from the verified checkout before packaging.
5. Archive logs and eye-level captures with hardware and engine versions. A headless smoke pass alone cannot accept rendering, level reload, input handling or offline packaging.

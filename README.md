# URBANX • Barcelona

Playable open-world Windows UE5 digital twin in preproduction. Free exploration is the default. The first optional acceptance route turns through Girona × Consell de Cent in Eixample. Review one continuous minute at 07:30 and repeat at wet dusk, with matched cameras, occupied storefronts, moving foliage, permitted traffic and Catalan and Spanish street sound. A separate 300 m walk checks connectivity.

Read [standing instructions](AGENTS.md), [progress](docs/PROGRESS.md) and [ownership and phases](docs/decisions/001-architecture.md) before changes.

## Current pilot

[Traffic calibration audit](docs/decisions/023-calibration.md) · [Coverage screenshot](docs/evidence/URBANX-Step-23.png)

[Open the operations console guide](docs/decisions/022-console.md) · [Desktop](docs/evidence/URBANX-Step-22.png) · [Mobile](docs/evidence/URBANX-Step-22-Mobile.png)

See the [optional control service](docs/decisions/021-control.md) for API usage and the paired traffic report.

Start with [Windows build and controls](docs/decisions/017-release.md) and [exploration controls and driving status](docs/decisions/020-exploration.md). The 0.1 development source includes the offline GIS pilot, editable experimental corner, simulated mobility, atmosphere, audio and validation tools. Unreal compilation and visual acceptance are outstanding.

[Triangle walk](docs/evidence/walk06.png) · [Blender daylight comparison](docs/evidence/daylight13.png) · [Traffic trials](docs/decisions/010-traffic.md) · [Lane restriction](docs/decisions/016-intervention.md)

## Portable setup

Use Python 3.12 and Git. From the root in PowerShell or bash run

```
git lfs install --local
python -m pip install -r requirements.txt
python infrastructure/check.py
python infrastructure/check.py --json --require git python
python -m unittest discover -s tests -v
```

Install requirements.txt for the full suite. The workstation checker itself uses only Python. A missing required field returns 1. Null covers absent, failed or unverified probes. Disk refers to the working volume, memory to OS-visible total. NVIDIA VRAM uses nvidia-smi. Check other adapters in Task Manager under Performance → GPU → Dedicated memory. For PostGIS set PGHOST, PGDATABASE and PGUSER for an approved local database with credentials in the system password file, then set URBANX_CHECK_DB=1 to enable a read-only version query. Docker reports client version only.

## Windows acceptance host

Use a Windows 11 x64 workstation with a discrete GPU. Start with 32–64 GB RAM, 12–16 GB VRAM and a 2 TB SSD as planning targets. Install Epic UE5, then the matching Visual Studio C++ game workload and Windows SDK per [Epic compatibility guidance](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine). In a VS x64 developer PowerShell, substitute the actual editor root.

```powershell
$env:UE_ROOT = Read-Host 'UE install root containing Engine'
python infrastructure/check.py --json --require compiler windows_sdk ue5 git_lfs
if ($LASTEXITCODE) { throw 'Resolve missing tools first' }
& "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor.exe" -log
```

Confirm the editor opens and record exact engine, compiler, SDK, driver and adapter before pinning a build. See [Prompt 05 build, map creation and test instructions](docs/decisions/005-exploration.md) for the provisional UE 5.6 project. For later stages expose qgis_process, pdal, blender, sumo, node, docker and psql on PATH. Inspect each with the checker. Keep licensed sources outside Git. Only reviewed binaries may enter assets/approved or Unreal Content. Inspect git lfs ls-files and staged changes before committing.

## Reproduce the pilot survey

Read [the survey decision and credits](docs/decisions/002-pilot.md). Run from the checkout.

```
python -m geospatial.integrity
python -m geospatial.plan
python -m unittest discover -s tests -v
git diff --exit-code -- geospatial
```

The optional evidence pack sits beside the checkout. Use a QGIS Python environment with GDAL and pyproj for the final command.

```
python -m geospatial.integrity --osm ../evidence/core.osm
python -m geospatial.photosheet ../evidence/pilot.jpg ../evidence/info.json ../evidence/checks.svg
python -m geospatial.validate
```

For private brief verification run `python -m geospatial.integrity --briefs PATH` with all three original files together. Do not commit them. A new snapshot is a separate review. Fetch the pinned URLs in inputs/sources.json and inputs/orthophoto.json to a separate folder. Regenerate the minimized file with `python -m geospatial.extract input.osm candidate.json` and inspect changes before updating approved checksums. Never silently refresh a lock to fix a failed check.

## Prompt 03 • Free exploration and data contracts

The survey route is an optional QA path. Read [the frame and clock decision](docs/decisions/003-world.md). No Unreal executable exists until the editor stage. From the checkout with Python 3.12, in a fresh PowerShell session run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m contracts.model
.\.venv\Scripts\python.exe -m contracts.offline ..\new-export
.\.venv\Scripts\python.exe -m contracts.offline ..\new-export --verify
git diff --exit-code
```

Use a new export directory each time. For the optional database smoke test use Node 24. From VS developer PowerShell compile the standalone test outside the checkout.

```powershell
npm ci --prefix database --ignore-scripts
node database/check.mjs
cl /std:c++17 /W4 /Fo:$env:TEMP\world.obj /Fe:$env:TEMP\world.exe tests\world.cpp
& "$env:TEMP\world.exe"
```

On Linux run `g++ -std=c++17 -fno-exceptions -Wall -Wextra -Werror tests/world.cpp -o /tmp/world && /tmp/world`.
For an isolated empty native PostGIS test database, run `psql -X -v ON_ERROR_STOP=1 -d urbanx_test -f database/001.sql -f database/check.sql`. The migration runs once and creates the schema. The check rolls back the test records. Use a separate test database, never a production connection.

## Prompt 04 • Eixample GIS import

![Eixample GIS quality review](docs/evidence/eixample.png)

This is a survey review map. The game will support free movement within validated cells. Beige footprints need additional elevation evidence. Overlapping building parts represent separate source records. Tree points indicate mapped locations, not completed vegetation assets.

[Rebuild and inspect](docs/decisions/004-gis.md) · [Package manifest](docs/evidence/04-manifest.json) · [Data gaps](docs/evidence/04-missing.json) · [All ten image checks](docs/evidence/04-residuals.json)

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0 and ICGC under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). URBANX cropped the pilot area, estimated heights and added review annotations.

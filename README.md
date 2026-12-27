# URBANX • Barcelona

Windows UE5 digital twin in preproduction. The first acceptance route turns through Girona × Consell de Cent in Eixample. Review one continuous minute at 07:30 and repeat at wet dusk, with matched cameras, occupied storefronts, moving foliage, permitted traffic and Catalan and Spanish street sound. A separate 300 m walk checks connectivity.

Read [standing instructions](AGENTS.md), [progress](docs/PROGRESS.md) and [ownership and phases](docs/decisions/001-architecture.md) before changes.

## Portable setup

Use Python 3.12 and Git. From the root in PowerShell or bash run

```
git lfs install --local
python infrastructure/check.py
python infrastructure/check.py --json --require git python
python -m unittest discover -s tests -v
```

No third-party packages for portable tests. A missing required field returns 1. Null covers absent, failed or unverified probes. Disk refers to the working volume, memory to OS-visible total. NVIDIA VRAM uses nvidia-smi. Check other adapters in Task Manager under Performance → GPU → Dedicated memory. For PostGIS set PGHOST, PGDATABASE and PGUSER for an approved local database with credentials in the system password file, then set URBANX_CHECK_DB=1 to enable a read-only version query. Docker reports client version only.

## Windows acceptance host

Use a Windows 11 x64 workstation with a discrete GPU. Start with 32–64 GB RAM, 12–16 GB VRAM and a 2 TB SSD as planning targets. Install Epic UE5, then the matching Visual Studio C++ game workload and Windows SDK per [Epic compatibility guidance](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine). In a VS x64 developer PowerShell, substitute the actual editor root.

```powershell
$env:UE_ROOT = Read-Host 'UE install root containing Engine'
python infrastructure/check.py --json --require compiler windows_sdk ue5 git_lfs
if ($LASTEXITCODE) { throw 'Resolve missing tools first' }
& "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor.exe" -log
```

Confirm the editor opens and record exact engine, compiler, SDK, driver and adapter before pinning a build. The .uproject and build targets arrive in 05. For later stages expose qgis_process, pdal, blender, sumo, node, docker and psql on PATH. Inspect each with the checker. Keep licensed sources outside Git. Only reviewed binaries may enter assets/approved or Unreal Content. Inspect git lfs ls-files and staged changes before committing.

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

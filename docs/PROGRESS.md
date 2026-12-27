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

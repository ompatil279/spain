# 029 • Eixample release decision · 30 December 2026

**v1.0 playable district — HOLD.** No verified Windows package or accepted corner. **v1.5 AI — HOLD.** The analytical tools are experimental. No distribution, release tag or geographic expansion is approved.

The clean source under review is [64fa49c](https://github.com/ompatil279/spain/tree/64fa49cebce526c5166a5ff7aa9081caa9fcc20f). The later audit utilities and this record are separate from that runtime. See [architecture](001-architecture.md), [review screenshot](../evidence/URBANX-Step-29.png) and [comparison data](../evidence/29-regression.json). The local ZIP contains review material only. Browser screenshots show the planning, command and benchmark tools. No packaged game screenshots, Unreal traces or continuous gameplay video were available to include.

## Acceptance and issue register

|ID and appendix row|Decision|Evidence and required action|
|---|---|---|
|29-01 Map alignment|BLOCKED|The Eixample pilot is centred on Girona × Consell de Cent, 41.3949996 N, 2.1709084 E. Two GIS imports in EPSG:25831 matched. The median of ten local versus territorial image offsets was 0.25 m. Obtain ten independent ground controls and test median horizontal error below 1 m. Survey accuracy and vertical tie remain unknown.|
|29-02 Visual match|BLOCKED|Recreate six permitted camera positions. Compare roofline, street width, planting, paving and shopfronts. Require continuous morning and wet-dusk minutes at eye level plus unscripted player detour and return, with no camera rail.|
|29-03 Motion|BLOCKED|The four protected chunks reproduced exactly, 2,196 ticks and 24 arrivals. Record ten continuous minutes at two junctions, examine pavement incursions, warping and clipping, and investigate the two outstanding unrelated SUMO controller warnings. A short replay cannot establish this.|
|29-04 Performance|BLOCKED|Follow [028](028-performance.md) on named hardware. Require all three 90-second 1080p walks below 33.3 ms p95 per preset and inspect wet-night and traversal evidence. The included CPU replay measurements exclude rendering.|
|29-05 Calibration|BLOCKED|Two five-minute municipal bins with no approved mappings or scored holdout. Obtain reviewed links and independent dates, then compare held-out agreement to the baseline. Municipal categories cannot establish vehicle counts.|
|29-06 Scenario robustness|PASS for synthetic fixtures|[Five paired seeds](../evidence/16-pairs.json) reproduced. Warm-up 5 s, measurement 60 s, clearance up to 175 s. Both arms completed 120/120, zero boundary spill samples. Closure increased mean per-run median journey time 1.770 s (range 0.050–3.325), queue p95 5.0852 m and mean waiting 0.1417 s.|
|29-07 Distribution|BLOCKED|Source screening found no matching credential markers or prohibited raw file types. OSM and ICGC notices and credits UI source are present. Review the cooked inventory, inspect unpacked content and verify the credits screen and asset rights individually. Pattern checks do not prove absence of secrets or rights clearance.|

## Independent regression results

A detached clean checkout passed 112 Python tests before audit tests were added, seven GCC C++17 suites, 53 review payload checks, workstation discovery, Unreal Python script compilation and the 80-step SUMO driver trial. GIS inputs, the three private brief hashes and workbook hyperlinks matched. The two imports yielded 3,402 building features including parts, 941 links, 523 controls and 1,038 trees. The nine review cells are an acquisition boundary. The only proposed playable area remains the pilot corner.

The PostGIS checks ran in PGlite with all four migrations and no leaked rows. Six API tests ran on disposable PostgreSQL with migrations 002 and 004. These covered duplicate submissions, conflicts, role limits, stale workers, atomic pairs and reconnects. The spatial view was checked separately. Docker Compose, Windows packaging, PowerShell execution and clean-machine startup were unavailable. The dashboard passed npm ci, production build and TypeScript checking. The planner and assistant passed Chromium replay, undo and disconnected-inference checks. Combined demand and lane restriction completed 34 synthetic journeys in SUMO and reopened the lane after two hours.

Weather fixtures validate the clock and cache behaviour only. No live AEMET station series, rain observations or physical wet-road appearance were validated. Analytics reproduce the checked-in results after checking canonical network equality and excluding variable inference timings. All three mode scenarios matched, including the 3/9 cycling conversion. The nine synthetic forecast evaluations and isolation alerts matched. Weekly baseline performance exceeded boosting. The 90 signal trials matched and PPO remains rejected after nine motor-wait failures. No deployed AI, live LLM, citywide traffic or live signal control claim follows.

## Rebuild and verify

Use the repository containing the Step 29 tools. Start in a clean checkout. Python 3.12, GCC 14, Node 24, SUMO 1.26.0 and the versions in the requirements files were used. Keep all private inputs and runs outside Git. Verify that runtime files match the reviewed revision before comparing. See [GIS acquisition](004-gis.md) for sources and rights. The original OSM extract must come from the authorized cache. The acquisition script verifies five raw hashes and can optionally fetch missing ICGC inputs with --download-icgc. Only the offline cache path was exercised. Retain the pinned classified point caches or regenerate them with PDAL, which was unavailable locally.

~~~bash
python -m pip install -r requirements.txt -r traffic/requirements.txt
python -m release.acquire ../cache ../raw29
python -m geospatial.integrity --briefs ../briefs --osm ../raw29/core.osm
python -m geospatial.elevation ../raw29/lidar
python -m geospatial.city ../raw29 ../gis29a
python -m geospatial.audit ../gis29a
python -m geospatial.city ../raw29 ../gis29b
python -m geospatial.audit ../gis29b
python -m unittest discover -s tests
python -m simulation.preflight --create
npm ci --prefix database --ignore-scripts
node database/check.mjs
npm ci --prefix dashboard
npm run build --prefix dashboard
npm run check --prefix dashboard
python -m traffic.network ../raw29/core.osm ../net29
python -m traffic.run ../net29 ../replay29 --hours 19 --protected
python -m traffic.protected ../replay29 ../protected29
python -m traffic.experiment ../net29 ../pair29
python -m traffic.mode_trial ../net29 ../mode29
python -m traffic.forecast_trial ../ml29 --demo
python -m pip install -r traffic/signal_requirements.txt
python -m traffic.signal_trial ../raw29/core.osm ../net29 ../signal29
python -m release.regression ..
python -m release.audit
python -m release.bundle ../review.zip
python -m release.bundle ../review.zip --verify
~~~

The ZIP inventory detects changes against its embedded checksums. Compare its outer SHA-256 with a separately retained trusted digest. Run the repository workflow for container and Windows checks. Use [017](017-release.md) to build and smoke-test on a clean Windows machine, then run the package check from the repository root.

~~~powershell
.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package
python -m release.audit --package simulation/UrbanX/Saved/Offline --revision (git rev-parse HEAD)
~~~

## Remaining launch checks and rollback

29-08 • On an isolated Windows host copy only the verified archive and inventory. Disable networking, launch twice without developer paths, check offline replay, C credits, keyboard and controller movement, sensitivity, inverted Y, comfort setting, FOV, mute, readable HUD, and recovery after a missing payload. Check a second clean installation. Save and reload a camera with F6/F7 across restart. The portable suite checks the Girona-v1-cm pose round trip and rejects truncated, wrong-city and invalid-FOV values. It cannot establish full save compatibility. No general world-save migration is approved.

29-09 • Before replacing a build, keep the previous verified folder, inventory, source revision, user settings, database snapshot and SQLite journals separately. Test upgrades only on copies. Stop optional workers before restoring a matching database snapshot. If traces regress, data changes or startup fails, quarantine the candidate with logs and revert the launcher to the retained verified folder. Recheck its hashes, launch offline and repeat the detour and saved-pose check. No earlier accepted v1 binary exists yet. For development recovery use a separate worktree at 64fa49c and regenerate review payloads. Never silently downgrade a newer save.

# 30 · District review and cost gate

Keep the Step 18 and 29 holds. This is a separate, offline horizontal probe. The playable Eixample build and its data are unchanged. Do not cook these tiles. The source is the pinned Step 04 import. Map and derived OSM features © OpenStreetMap contributors under [ODbL](https://www.openstreetmap.org/copyright). Retain the source package and attribution alongside any local tiles.

## Geography and ownership

OSM sidewalk way 887356883 on Passeig de Gràcia is 282.54 m from the pilot square at its closest point. The first adjoining review cell is (-4,-3). Reaching (-8,-5) requires a connector. The reviewed path starts at node 7515360140, passes through node 5761275825 and ends one segment along the sidewalk at 10604124433. The path uses shared footway node IDs, excludes private and explicitly restricted edges and follows the shortest available horizontal distance. It provides no assurance about signals, accessibility, construction or safe access. The west edge of the last tile has partial source coverage. Collect the missing surroundings before authoring.

The package fixes a projected metre frame, WGS84 anchor, available layers, geometry-only assets, disabled demand, player streaming window and return test. Tile geometry is local east/north in metres with original feature IDs. Use the half-open floor grid. Never instantiate a separate agent per fragment. No camera or replay drives loading in this test. The event adapters operate on immutable tuples. NEXUS gets district, cell and sequence. SENTINEL gets district and sequence. No network, commands or persisted identities. Only attach fast local sinks to this synchronous diagnostic. Madrid uses a separate synthetic UTM 30N fixture with 32 m cells.

## Reproduce outside the playable project

Use the existing GIS environment and a fresh output directory. Run from the repository root in Bash.

```sh
python -m districts.corridor ../gis29a ../review30
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions tests/corridor.cpp -o ../30_probe
../30_probe < ../review30/probe.txt > ../visits30
python -m districts.verify ../review30 ../visits30
python -m unittest discover -s tests
python -m simulation.preflight --create
python -m release.audit
```

Open the generated index.html for the [capture](../evidence/URBANX-Step-30.png). Across 29 nodes and 436.12 m each way, the tiled links covered the entire line within 1 cm. The portable world probe converted 11,660 positions to engine space and back while advancing one continuous clock. All 22 ownership changes agreed with the independent intersection calculation. The loader staged incoming files before eviction, peaked at seven tiles, loaded 23 times and matched all 13 reload hashes. This measures synchronous availability only. There is no I/O deadline or frame timing claim.

## Cost and sequence

Three repeat builds on this host took 1.636, 1.965 and 2.079 seconds including source audit, clipping and HTML generation. Output was byte-identical. Budget 0.000546 machine-hours per equivalent ten-tile review build at the median, or about 0.055 machine-hours for 100 serial repetitions. This excludes source acquisition, engine cooking, rendering, manual labour and licensing.

The Step 07 accepted-lot timing is missing. Record one total per accepted cell and task in private CSV with columns `cell,task,hours,eur_per_hour,accepted`. Use survey, art, integration and qa, include rework, and mark accepted rows yes. Run `python -m districts.estimate ../production.csv --cells 9` for the nine additional cells only when comparable measured logs exist. The tool multiplies average per-cell labour hours and euro cost by the target count. Price specialist assets and licences separately. Avoid extrapolating this corridor to the coast or landmarks.

1. On Windows UE 5.6 run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package`. Pass the continuous morning and wet dusk minutes, unscripted detour and return, performance and release checks first.
2. Survey ground and crossings. Author the first neighbour on an isolated branch. Require continuous collision, no visible seams or duplicate actors, preserved clock and agent state, matched performance captures and independent backtracking before extending the connector. Disable the experimental layer on failure.
3. Queue Plaça de Catalunya for dense transfers, La Rambla for crowds, Sagrada Família surroundings for landmark scale and the Gothic Quarter for narrow streets. Evaluate Poblenou for modern blocks and Montjuïc for slopes and long views.
4. Keep Barcelona v2 coastal work separate. Barceloneta needs beach and wave audio. Port Vell needs boats. Madrid, Valencia, Seville and any multi-city release each require independent data, permissions, calibration and acceptance.

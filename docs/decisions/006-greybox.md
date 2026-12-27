# 006 • Walkable surface review

[Overhead triangle plan](../evidence/walk06.png) • [Blender eye height](../evidence/eye06.png) • [Probe results](../evidence/06-review.json)

Keep the flat calibration scene available. In a clean Windows checkout with UE_ROOT defined, select the alternative generator before running [the build procedure](005-exploration.md).

```powershell
$env:URBANX_GREY = '1'
.\simulation\UrbanX\Tools\Build.ps1 -CreateMap -Test -Package
Remove-Item Env:URBANX_GREY
```

Generate only one variant per worktree. The same Pilot path is used for both. The grey layout replaces the flat boxes and lines with UFS JSON meshes. World Partition controls actors. Four central tiles stay resident. Static materials can override each surface key. Toggle Terrain, Roads and Buildings separately in the editor, then inspect the running game with wireframe and show collision. Roads owns all transport surfaces, so disabling it removes the walkable street floor. No baked navigation or validated pedestrian movement yet. Profile synchronous cooking and repeated parsing for each layer before increasing coverage.

## Reproduction

```
python -m simulation.greybox ../city04 ../grey06
python -m simulation.walk ../grey06 ../walk06
python -m simulation.walk simulation/UrbanX/Content/UrbanXData/Grey ../published06
blender -b -t 6 --python-exit-code 1 -P art/scene.py -- ../art06
python -m unittest discover -s tests
```

The independent export must use a new output path. Compare hashes in index.json. The route probe writes trace.json rows with distance, east, north, mesh height, surface name and horizontal distance to the nearest generated wall. All distances in metres. Rows are offline samples along the 02 proposed itinerary. No actor follows the trace. Red markers flag sampled steps above 15 cm or walls closer than 34 cm. Edge pairing tests XYZ on the whole ground surface. Trace reversal checks deterministic interpolation only.

The classification ledger is in Content/UrbanXData/Grey/index.json. Coordinates are local east, north, up. Ground uses robust weighted 8 m neighborhoods, fallback up to 40 m, three smoothing passes and bilinear interpolation on a 4 m grid. The model origin is 25.62734 m, about 3 cm below the earlier provisional median. Missing cells, especially inside roofs, are interpolated. Grid indices in gaps start at the southwest corner. This is a temporary relative frame. Ground includes stale pre-redevelopment returns.

Tagged or inferred street widths are design envelopes. A 12 cm rise in a 25 cm strip tapers near crossings, cycle facilities and shared surfaces over 2 m. This does not prove ramp compliance. Small corners follow OSM lot outlines. Shells use available roof estimates and preserve interior rings. Parent footprints take precedence over parts and overlapping areas use first source ID. East of the junction there are major coverage gaps. Wall skirts descend 30 cm below sampled ground. Barrier clearance, street restrictions, rail entrances, pavement edges, roof heights, daylight and accessible slopes need field verification. The 7.847 m minimum probe clearance considers only modeled wall segments.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. ICGC Territorial LiDAR v3.1, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cropped, classified, smoothed and triangulated. See [notice](../../simulation/UrbanX/Content/UrbanXData/NOTICE.txt).

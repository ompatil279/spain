# 007–009 • Experimental western frontage

[Corner geometry and wireframe](../evidence/corner07.png) • [Matched materials](../evidence/surfaces08.png) • [Placement review](../evidence/street09.png)

## Rebuild from the repository root

Use the pinned Python requirements and Blender 4.3.2. Each Blender script starts a dedicated background process. The output directory is disposable. Generated meshes and art are reproducible locally without committing binary assets.

```
blender -b -t 7 --python-exit-code 1 -P art/build.py -- ../kit08
blender -b -t 5 --python-exit-code 1 -P art/check.py -- ../kit08
blender -b -t 7 --python-exit-code 1 -P art/compare.py -- ../kit08
python -m art.diagnostics ../kit08 ../materials.png
blender -b -t 6 --python-exit-code 1 -P art/place.py -- ../kit08
python -m simulation.streetscape ../city04 ../placements.json
python -m unittest discover -s tests
```

Open Girona.blend, dry.blend, damp.blend or placements.blend. Girona.fbx is a standalone frontage with local pivot at the southeast endpoint. kit.json carries the world transform, dimensions, metric units and logical collision boxes. Blender modifiers and node graphs require Blender. Use `python -m art.install` once before the [grey layout](006-greybox.md) build to enable the alternative two-tile Unreal instance data. To regenerate, move the previously generated Content/UrbanXData/Corner directory away first. Keep both tiles together. The authored kit removes 24 wall triangles. UE uses basic material colours until assigned native overrides, including glass. The Blender lighting, texture graphs, furniture placements and foliage have no automatic UE conversion. Collision must be tested on Windows.

## Evidence boundaries

The western chamfer on OSM way 439865576 faces the junction between the two legs of the proposed walk. It is a candidate by sightline. Visibility ranking and identity against the photo set are pending. Its mapped edge is 21.247 m long and approximately 1.86 degrees west of grid north. LiDAR yields a provisional 24.349 m roof-minus-apron height. The 7 bays, 6 upper floors, colour scheme and businesses are authored. Edit art/corner.json. Override keys use one-based floor and zero-based bay. The sample uses straight segments only. Narrow and angled schedules have tests. Concave lot clipping, return façades and end-to-end threshold checks await survey. No reliable nine-block labour estimate is possible before an accepted lot and a timed manual modelling pass. Render time measures compute only.

Blender defaults to 1 m UV repeats with procedural object-space layers. Edge bevels provide geometric relief. Dry and damp captures share positions and 30 mm lens settings at each distance. Six 560 × 420, eight-sample CPU frames took 1.89–3.32 seconds each on the last CPU run. The revised lamp no longer exposes its light disc through the front glass. Close glass still shows path-tracing noise. The far paving visibly repeats and adjacent walls lack detail. No external image maps were loaded for these materials. Shader node counts in [08-views](../evidence/08-views.json) cannot predict runtime texture residency, draw cost or shader timing.

The [municipal catalogue](https://datos.gob.es/en/catalogo/l01080193-arbolado-viario-de-la-ciudad-de-barcelona) distribution returned HTTP 403. OSM locations stand alone. Use --inventory with an authorized normalized id,longitude,latitude,species CSV. Only unique one-to-one matches within 1 m qualify. Species-specific assets remain unavailable. Proxy trees share four canopy meshes with estimated 2.1 m radius and an authored wind loop. Placement filters check door points, generated shells, route clearance, selected transport surfaces and other accepted objects. Excluded records remain in a hidden collection. No inferred parked scooters, awnings, covers or seating were placed without verified locations.

|Reference|Missing calibration|Review|
|---|---|---|
|C1|Position, height, heading, sensor size|Blocked, historical storefront|
|C2|Position, height, heading, sensor size|Blocked, historical storefront|
|C3|Position, height, heading, sensor size|Blocked, historical storefront|
|C4|Position, height, grid heading, sensor size|Blocked, magnetic bearing only|
|C5|Height, heading, sensor size|Blocked, approximate local EN −74.76, 124.11 m|
|C6|Height, heading, sensor size|Blocked, approximate local EN 97.44, −96.93 m|

Preserve [source camera metadata](../../geospatial/inputs/review.json). All six roofline, width, tree, paving and ground-floor comparisons require calibrated poses. Severe visual gaps include missing buildings and placeholder canopies. Material noise is secondary. None of these frames is an Unreal capture.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Modified ICGC Territorial LiDAR v3.1 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

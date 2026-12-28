# 026 • Planning laboratory

[Browser evidence](../evidence/URBANX-Step-26.png) · [Paired SUMO outputs](../evidence/26-planning.json)

## Local workflow

Rebuild the [Step 10 network](010-traffic.md) from the pinned OpenStreetMap export. Use Python 3.12, SUMO 1.26.0 on PATH and new output directories. The map uses local SUMO metres and © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The HTML works offline. Use your own generated evidence to match your XML revision.

~~~bash
python -m pip install -r requirements.txt -r traffic/requirements.txt
python -m traffic.mode_trial ../traffic10 ../trial26
python -m traffic.planner ../traffic10 ../trial26/planning.json ../planner26.html
python -m unittest discover -s tests
~~~

Open planner26.html. Apply a percentage or close the reviewed Aragó lane. Export the JSON and run the comparison below. The page displays recorded results. New edits do not refresh those numbers until the experiment and export are repeated. To run the optional browser test use the default three-arm report, Playwright and a local Chromium binary.

~~~bash
python -m traffic.mode_trial ../traffic10 ../custom26 --patch ../scenario.json
python -m traffic.planner ../traffic10 ../custom26/planning.json ../custom26.html
python -m traffic.check_planner ../planner26.html ../shot26.png /path/to/chromium
~~~

The immutable baseline key is the XML SHA-256. Nonempty scenarios hash canonical ordered edits and the base revision. Undo pops an edit without modifying the source. SUMO closure uses the [Step 16](016-intervention.md) runtime permission change. Check every reviewed route for a continuous lane chain with class permissions before launching any arm. Tests rejected a stale baseline, a removed cycling connection and a visual-only submission. Connectivity here applies only to the reviewed routes. It cannot certify wider network safety.

The effects registry describes geometry, behaviour, metric and units per edit. Pedestrian streets, cycle lanes and new roads are line proposals. Signals, bus frequency, parking, housing, planting and EV charging are point proposals. All nine are visual only pending transport, service or land-use models. Their parameter values are annotations. They can be exported but block simulation submission. The browser test exercised all eleven edit types, exported the stack and undid every change.

## Selection and assumptions

Use synthetic evening ledgers for seeds 279–283. Each actor represents one journey. Preserve IDs and scheduled departure ticks. Only ordinary car trips on Aragó qualify. The reviewed bike corridor starts 7.68 m and ends 18.39 m from the motor endpoints in the local projection. Assume common origin and destination catchments within 20 m. Actual access links, parking and transfer times are absent. Bruc has no reviewed parallel route, so 11 unmatched car journeys remain unchanged. No EV, taxi or bus switches.

Pool nine eligible trips across the five seeds. Round the target count half up. Allocate floors per seed, then largest fractional remainders, breaking ties by ascending seed. Select by ascending SHA-256 of seed/id. The 30% target switched three trips (33.3% eligible, 15% of 20 cars). The 60% target switched five (55.6% eligible). Seeds 282 and 283 had no switches at 30%. Per-seed selections and unmatched IDs are in the evidence.

## Results and trade-offs

All arms completed 120/120 requests with zero teleports. The repeated first baseline matched exactly. Scheduled departures and identities matched across arms. Trip medians, mean stopped seconds and approach queue p95 reproduced Step 16 controls. Rank by lowest average stopped time then lowest average queue p95. Five runs per arm have equal weight. Times use seconds, queue uses metres, bike distance uses km per run and emissions use grams per run. Bike counts are pooled.

|Rank|Target|Mean stopped|Mean queue p95|Mean trip median|Bike trips|Bike km|Car CO₂|
|---|---|---:|---:|---:|---:|---:|---:|
|1|60%|20.333|18.614|43.575|24|0.998|400.15|
|2|30%|20.500|18.681|44.375|22|0.915|460.59|
|3|Baseline|20.538|20.126|43.600|19|0.790|562.39|

At 30%, the three switched journey times changed by −22.95, +44.10 and +45.50 seconds. Shorter queues can coexist with longer individual journeys. Cycling kilometres proxy route usage. SUMO tripinfo integrates HBEFA3/PC_G_EU4 tailpipe CO₂ for ordinary cars only. This uniform petrol assumption excludes other vehicles, upstream emissions and lifecycle impacts. No pedestrian agents or passenger boarding model participated, so walking delay and transit demand are null. Two unrelated network signal warnings remain open. This small synthetic sample cannot establish a Barcelona policy effect. No changes to UE gameplay.

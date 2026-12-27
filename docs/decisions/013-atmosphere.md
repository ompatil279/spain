# 013 • Atmospheric controls and their limits

The [fixed-view experiment](../evidence/daylight13.png) uses the Blender placement scene and the same solar equations as the C++ simulation. From left to right the Madrid times are 07:30, 14:00 and 21:15 on 21 June 2026. The third frame uses damp materials, lower ambient intensity, brighter shop lighting and an authored selection of lit apartments. No frame is a UE screenshot. The final Blender comparison uses the rebuilt sidewalk classifications and 298 accepted placements.

Use [the Blender procedure](007-corner.md) first, then run the following in bash.

```
g++ -std=c++17 art/sun.cpp -o ../sun13
../sun13 > ../kit08/sun.txt
blender -b -t 6 --python-exit-code 1 -P art/daylight.py -- ../kit08
```

The [NOAA fractional year equations](https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF) give geometric altitude without refraction. Apply −0.54826° meridian convergence at the junction. The default dates yield altitudes 11.27°, 71.99° and 1.22°. June uses UTC+2. Use the actual local offset when entering another UTC date. Low sun requires independent validation.

In the grey scene, T offsets the editable StartUTC by 0, 390 and 825 minutes. V cycles five authored weather states. The track uses the simulation clock, smooth 12 s rain and wind changes, 35 s wetting and 460 s drying time constants. Editing after a seek branches the weather history. Time-of-day offsets are a visual preview only. Traffic retains its original schedule. No weather-driven change to braking or trip decisions. The optional Niagara component expects User.RainMmH and User.WindMps. A roof trace suppresses the camera emitter. SurfaceControls accepts Wetness, WindMps and RainMmH. Actual Niagara emitters and UE material graphs are missing. Verify door transitions and precipitation clipping before acceptance.

## Observation cache

Consult [AEMET OpenData](https://opendata.aemet.es/dist/) for station IDs and access. Set AEMET_API_KEY in a private environment and pass a station code to `python -m simulation.observations STATION --refresh`. Omit --refresh for offline history. Pass --utc with an ISO time to inspect historical data. No credentials are stored. Network refresh is explicit. Distances above 75 km and observations from the future are rejected. Records older than 90 minutes fall back to manual mode. Cache under Saved/Weather is ignored by Git. Precipitation retains its observation interval. No live feed was used to set the authored weather.

Map data © OpenStreetMap contributors, ODbL 1.0. ICGC Territorial LiDAR v3.1, CC BY 4.0, modified. See [notice](../../simulation/UrbanX/Content/UrbanXData/NOTICE.txt).

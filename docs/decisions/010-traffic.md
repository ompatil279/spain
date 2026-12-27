# 010–012 • Bounded traffic and pedestrian trials

## Reproduction

From a clean checkout with the 04 source export beside it, use Python 3.12 on Linux and SUMO 1.26.0. All run folders must be new.

```
python -m pip install -r requirements.txt -r traffic/requirements.txt
python -m traffic.network ../core.osm ../traffic10
python -m traffic.run ../traffic10 ../runA
python -m traffic.run ../traffic10 ../runB
python -m traffic.review ../runA ../runB ../comparison.json
python -m traffic.alignment ../runA ../alignment.json
python -m traffic.pack ../runA ../review-clip
python -m traffic.run ../traffic10 ../protectedA --hours 19 --protected
python -m traffic.run ../traffic10 ../protectedB --hours 19 --protected
diff ../protectedA/19/people.jsonl ../protectedB/19/people.jsonl
diff ../protectedA/19/frames.jsonl ../protectedB/19/frames.jsonl
```

## Network boundaries

The pilot projection uses UTM 31 with GRS80, then removes the SUMO offset and project origin. Inspect network.json for lane source IDs, stop-line candidates, signal strings and speed in m/s. The loader checks class permissions and consecutive SUMO links. It rejects changed source bytes. Test routes are straight-through only on Aragó at Girona, Bruc at Consell de Cent and the parallel Aragó cycle path. The primary route limits speed to 50 km/h and residential to 30. Heavy, emergency, bus and delivery demand uses only Aragó. Every departure is synthetic. EV and taxi are labels on traffic types. No real emergency, delivery or turn permissions are established. No through route at Girona × Consell de Cent.

The imported network has 1,904 edges and 2,330 external lanes. netconvert logged incomplete restrictions, dropped transit stops, bicycle lane conflicts and discarded signal groups. SUMO warned of conflicting green links on unrelated controllers with ID fragments 11371077071 and 12202040159. Do not expand or use arbitrary routing. Both selected controllers have synthetic 90 s cycles. Aragó durations in seconds are 26, 3, 27, 3, 27, 3, 1. Bruc uses 26, 3, 27, 3, 1, 27, 3. Confirm true phases and approach positions independently.

The 05, 07, 10, 13, 16, 19, 22 and 01 Madrid windows are separate one-minute departure bursts with a drain period. These are scenario probes, without daily calibration. The initial SUMO default changed lanes instantly, jumping up to 3.232 m in 50 ms. A three-second change duration reduced the maximum to 0.7256 m. Two corrected runs matched actor, signal and trip hashes. [Metrics](../evidence/10-traffic.json) and [surface classifications](../evidence/10-align.json) use front positions. No sample fell on a pavement. 5,067 motor and 949 bike samples fall on inferred shared areas. Audit swept footprints, clearance and measured markings before acceptance.

## Unreal replay

The checked-in 19 h synthetic traffic-only clip spans 2,803 ticks. The optional 06 grey layout spawns UrbanTraffic. Its worker loads five ordered CRC-checked blocks, bounded at 4,800 frames and 32 concurrent IDs. Samples preserve discrete signals and births, interpolate heading over the shorter arc and derive steering and wheel phase. The visual pool uses non-colliding primitive proxies, including a yellow and black taxi. Front and rear support traces hide actors on missing surfaces. Monitor missing support and wheel alignment in-engine. The HUD exposes the two complete signal strings. There are no signal mast assets. Left/right seek five seconds, up/down scale the simulation from 0.25× to 4×. R restarts. Walking stays live while P pauses simulation. The finite clip ends without looping. No ten-minute peak acceptance or frame-budget measurement.

## Coupled crossing test

The --protected trial starts a new empty SUMO simulation and forces both controllers to all red before tick 1. Twenty synthetic crossings on OSM ways 1185524854 and 1192962000 use a staggered queue with decreasing speed, then a two-second clearance and release on tick 689. The controller checks both signals every occupied tick, person separation and oriented vehicle rectangles. [Actor event log](../evidence/12-crossings.json) records start and end ticks. Replay data from this separate coupled trial must never be combined with the independent traffic-only clip. The trial does not validate curb heights, accessibility or real traffic controls. Pedestrian rendering in Unreal remains pending.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Modified ICGC Territorial LiDAR v3.1, CC BY 4.0 for the alignment mesh.

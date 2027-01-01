# 37 · Adaptive plaza walking

The eleven synthetic plaza walkers follow the existing obstacle-aware paths from simulation/routines.py. PlazaRoutes.hpp indexes the 5,064 poses in the locked plaza clip on the loader thread. For every pair of swept 50 ms path rectangles closer than 60 cm, it records the last earlier interval the later walker must wait for. This produced 1,694 nonzero release entries. Equal or adjacent conflicting intervals fail validation. An unsupported replacement dataset must be replanned before loading.

PlazaCrowd.hpp advances each walker independently at 20 Hz. An approaching walker slows within 150 cm of the grounded player, reduces its rate in quarter steps and tests the proposed segments against a 75 cm personal space radius. On release it regains one quarter of normal speed per tick. Followers also brake before a reserved interval. Travel distance drives the existing gait. A rolling 1,201-state history supports rewind. An older seek or forward gap over 80 ticks resumes the original schedule. Catch-up steps use the latest player position.

UrbanTraffic.cpp uses the physical character's feet and a surface trace within 90 cm of that height. Camera movement never drives avoidance. The traffic signal replay and wet-night stress replay retain their original timing. Independent plaza routes can finish late. This is a finite pilot population and does not spawn citywide traffic. Walkers wait at persistent obstructions. They cannot move the player, prevent a player from entering their space or select an alternate plaza path. The personal space and speed thresholds are tuning choices.

## Reproduction

From the repository root in the pilot environment run

```sh
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../37_$n && ../37_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -O2 -std=c++17 -Wall -Wextra -Werror art/crowd_probe.cpp -o ../probe37
../probe37 > ../crowd37.csv
python -m art.crowd_review ../crowd37.csv ../crowd37.html
../probe37 --benchmark
```

The [offline screenshot](../evidence/URBANX-Plaza-37.png) shows two family members approaching a synthetic stationary player at local east −21.80 m, north 5.40 m. Both are stationary from 11 to 12 seconds and resume after tick 240. The sampled centre distances reached minima of 75.4 cm to the player and 62.9 cm between the walkers. A separate 36-position sweep made 606,825 pairwise checks at three-quarter tick phase. Tests cover waiting, restart, spawn occupancy, batching, rewind, conflict rejection and unchanged unimpeded movement.

Three optimized Linux CPU trials each sampled 100 one-minute runs with 520,900 poses. Index build took 28.2–37.0 ms. Mean sample time ranged from 0.74 to 0.83 microseconds including inactive ticks. These timings exclude UE surface traces, actor updates, rendering and GPU work.

## Native acceptance pending

On Windows UE 5.6 run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and `UrbanX.Pilot.SpawnAndClock`. In regular exploration stand at the indicated location during the first 12 seconds, then leave and return freely. Confirm that both walkers wait, recover, and retain foot contact. Switch cameras and verify that only the physical pawn affects walkers. Test pause, reset, protected crossings and the wet-night profile separately. Record UrbanX_PlazaSpacing in Unreal Insights and compare game thread and GPU costs before acceptance.

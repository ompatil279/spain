# 40 · Plaza turns, strides and foot contact

## Movement

PlazaDetour.hpp trims 10 cm from each side of an interior right-angle grid turn and samples a quadratic curve in four chords. All chords stay inside the existing cleared 25 cm cell. Each chord must pass the player clearance check. The planner reserves the resulting segments for other walkers. Short endpoint links and the scheduled baseline tracks retain their original geometry. In the café test, walker 6 reached the same position after 13.80 s with a minimum player distance of 75 cm and 1266.26 cm of total travel, down from 1274 cm.

PlazaCrowd.hpp stores a walking weight with each rewind state. The target reaches full weight at 4 cm per 50 ms tick and changes by at most 0.125 per tick. A full stop settles within 0.4 seconds. Replay.hpp carries this derived value without changing clip bytes. PlazaGait.hpp moves the supporting foot backward by the root's travel while walking straight at full weight. Swing starts and ends at the same velocity as stance. The 120 cm cycle, 8 cm lift and 96 cm rest hip height are authored proxy dimensions.

## Unreal integration

UrbanTraffic.cpp passes the gait weight to regular plaza walkers. UrbanPedestrian.cpp traces 16 cm above and below each foot, ignores the player and accepts pilot ground with an upward normal component of at least 0.8 and height offset within 12 cm. A missing or unsuitable hit falls back to the root floor. Hip height is limited by the reach of two 45 cm leg segments. The wet stress profile, signal crossing replay, shop staff, customers and player avatar keep their existing pose behavior.

This is procedural movement for the existing segmented characters. There is no world-space foot lock through turns, shoe rotation to match slopes, skeletal retargeting or full stair climbing. Ground changes and weight transitions can still produce sliding. Two new traces per regular plaza walker per frame require profiling.

## Portable checks and visual evidence

Run from the repository root with the pilot dependencies and Blender installed.

```sh
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd detour plaza_navigation; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../40_$n && ../40_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -O2 -std=c++17 -Wall -Wextra -Werror art/gait_probe.cpp -o ../gait40
../gait40 > ../gait40.csv
blender -b -t 8 --python-exit-code 1 -P art/gait_review.py -- ../gait40.csv ../URBANX-Gait-40.jpg
g++ -O2 -std=c++17 art/crowd_probe.cpp -o ../bench40
../bench40 --detour > ../detour40.csv
../bench40 --benchmark
```

[Three Blender poses](../evidence/URBANX-Gait-40.jpg) show rest, swing and one foot on an authored 8 cm support, left to right. The preview uses C++ joint inputs with contrasting review colors. The first render revealed a torso gap and excess knee flexion at rest. The revised render took 7.31 s. Tests cover curved segments, clearance, stride continuity, stance slip on straight level travel, rest, terrain bounds, reach and rewind. One Linux benchmark of the existing 100-run crowd probe measured a 22.84 ms route index build and 1.52 microseconds per mean sample including inactive ticks. This excludes UE traces and rendering.

## Native checks pending

On Windows UE 5.6 run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and `UrbanX.Pilot.SpawnAndClock` on the Pilot map. UrbanSmoke.cpp checks both shoe heights away from ground and the standing fallback. Follow a walker near the café, interrupt a turn, resume and rewind. Inspect shoe contact from the side on flat pavement and changes in level. Capture UrbanX_PlazaFeet, game thread and GPU timings in Unreal Insights. Keep the Step 18 and 29 holds until the live gates are met.

# 39 · Concurrent detours and walking companions

The plaza now permits several walkers to leave their scheduled routes at the same time. Requests on one simulation tick are resolved in stable walker ID order. Each new plan accounts for other walkers’ remaining scheduled routes and the complete paths of active detours, including paths just accepted on this tick. A reservation lasts until the walker rejoins the original path. A conflict can still cause waiting even after the walker has passed part of a path.

The planner excludes centres within 85 cm of the start, endpoints and midpoints of reserved legs. A leg is at most 25 cm, so the nearest reserved sample is within 6.25 cm of any point on it. With up to 17.68 cm for a new path’s endpoint link, that leaves over 60 cm between walkers. The 75 cm player rule is unchanged.

## Companion behavior

The pilot schedule identifies walkers 3 and 4 as family. When their predicted gap exceeds 220 cm and is increasing, the one contributing more to the separation waits. They resume within 175 cm or after 60 waiting ticks, whichever comes first. A timeout prevents indefinite group waiting. This is a soft target and does not enforce a maximum physical separation. A player can still step into an actor’s space.

The crowd clock stores heading and wait state alongside the path history. Facing moves through the shortest angle by up to 12 degrees per tick at 20 Hz. Fractional sampling interpolates that heading. The positions still use the existing grid path. Sharp corners may show foot sliding and need in-engine inspection.

## Reproduction

From the repository root with pilot dependencies installed run

```sh
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd detour plaza_navigation; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../39_$n && ../39_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -O2 -std=c++17 -Wall -Wextra -Werror art/pair_probe.cpp -o ../pair39
../pair39 > ../pair39.csv
../pair39 --delayed > ../late39.csv
python -m art.pair_review ../pair39.csv ../late39.csv ../pair39.html
g++ -O2 -std=c++17 art/crowd_probe.cpp -o ../bench39
../bench39 --benchmark
```

The [offline comparison](../evidence/URBANX-Companions-39.png) uses two synthetic parallel paths on the pilot grid and the production controller. Moving the player by 50 cm changes the interaction. Both detours run together for 39 ticks in the first trial. In the second, the unobstructed walker waits 2.85 s. The closest sampled player distance is 75 cm. The existing 36-position pilot sweep passed 606,594 pair checks. The optimized Linux benchmark of the existing crowd scenario measured 22.73 ms to index and 1.25 microseconds per sample on average including inactive ticks, across 100 minutes of simulated time. This excludes Unreal rendering and traces.

## Native acceptance pending

On Windows with UE 5.6 run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and `UrbanX.Pilot.SpawnAndClock`. In normal exploration follow the family approaching the bookshop, block one walker, then step aside. Inspect heading, stride, foot contact and separation. Rewind, switch camera and walk back freely. Check the UrbanX_PlazaSpacing scope and GPU frame times. The two synthetic tracks are test inputs only. They do not replace the pilot clip. Keep the existing district and release holds.

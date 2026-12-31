# 36 · Passing a stationary pedestrian in the Girona interiors

The shared shop layout has space for customers to change lanes on the two horizontal legs. The doorway remains single file. After ten blocked ticks (0.50 seconds) the shop tests parallel paths in increasing 5 cm increments on both sides. The first feasible route wins. Each of the three segments must clear the other visitor and observed pedestrians by at least 75 cm. If none fits, the shop waits and retries every ten blocked ticks. Player controls and pickup remain independent.

The centre envelope spans X −108 to 22 cm and Y 70 to 260 cm in counter coordinates. The kit regression checks both interiors against solid fixtures at counter height with a 35 cm margin. These bounds and timing are authored for this pilot. The Unreal observer now includes the additional 75 cm below the lowest candidate lane. Counters with different layouts will need separate bounds.

QueueClearance records turns against motion time and subtracts lateral steps from the service clock. Added travel carries through the rest of the visit for gait continuity. The world retains up to 1024 turns and 1024 hold runs per shop. Rewind discards future decisions. Earlier seeks outside retained history reset the queue. The runtime checks the current segment again every tick. A new obstruction on a detour causes a wait. It cannot route around a second persistent blockage mid-turn or prevent a player walking into the customer.

## Offline verification

Run from the repository root with the existing pilot dependencies.

```sh
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute; do
  g++ -std=c++17 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../36_$n && ../36_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -std=c++17 -Wall -Wextra -Werror art/clearance_probe.cpp -o ../probe36
../probe36 --bypass > ../door36.csv
python -m art.clearance_review ../door36.csv ../door36.html
```

[Offline screenshot](../evidence/URBANX-Bypass-36.png) shows the first visitor with a fixed synthetic pedestrian at (−55, 162) cm. The visitor stops for 10 ticks, shifts 20 cm, returns to the original lane and reaches the counter at 5.70 seconds. Closest sampled centres are 76.0 cm. Running the probe without arguments reproduces the Step 35 CSV byte for byte.

## Windows acceptance pending

Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` with UE 5.6 and execute `UrbanX.Pilot.SpawnAndClock` on the Pilot map. Verify both interiors on foot. Block entry and exit lanes, interrupt a bypass and clear it, then check pickup order and walk away and back unscripted. Inspect the turns for foot sliding and clipping. Measure GPU and game thread timing with a crowd. The search tests at most 76 candidate offsets per retry and scales linearly with nearby actors. Frame costs are unmeasured.

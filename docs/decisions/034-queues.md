# 34 · Customers in the Girona shops

Two synthetic visitors per shop enter the doorway, queue on the right, order in arrival order, collect and exit on the left. The café repeats every 40 seconds and the bookshop every 47 seconds, with a separate start offset. These timings are authored. The two locations use the Step 31 opening hours and existing preparation durations. The counter-local paths are sampled directly from the simulation clock, so pause, seek and tile reload do not need a second simulation clock or a persistent NPC ledger.

Player orders retain priority for staff gestures. The player may approach, order and collect at any time during regular service. The ambient visits continue independently and cannot take the player's item. The four placeholder actors are owned by their shop tiles. They have no collision, so they can overlap a player or unrelated pedestrian who steps into their path. No citywide pedestrian routing, dynamic avoidance, physical handoff or payment is implemented. Visibility changes at opening and closing. The actors use the shop floor height on the short approach outside, pending terrain alignment.

## Checks and reproduction

Run from the repository root in the existing pilot environment.

```sh
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions -fsanitize=undefined tests/queue.cpp -o ../queue34
../queue34
g++ -std=c++17 art/queue_probe.cpp -o ../visitors
g++ -std=c++17 art/staff_probe.cpp -o ../poses
../visitors > ../visitors.csv
../poses > ../staff.csv
../poses idle > ../idle.csv
for shop in books cafe; do
  blender -b -t 8 --python-exit-code 1 -P art/staff_review.py -- ../staff.csv ../URBANX-$shop-34.jpg "$shop" ../visitors.csv ../idle.csv
done
```

The C++ suite checks quarter-tick samples across both cycles, two orders and pickups in sequence, a minimum 65 cm separation, travel continuity, repeatability and player priority. The Python test sweeps a 30 cm radius along both visitors' paths against the authored solid furniture. [Café](../evidence/URBANX-cafe-34.jpg) and [bookshop](../evidence/URBANX-books-34.jpg) are Blender staging views of the sampled queues and representative preparation gestures. Render times were 39.87 and 40.84 seconds. Native frame costs remain unknown.

## Windows gate

Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` with Windows UE 5.6. Check the pilot smoke test for four owned, nonblocking customers hidden at closing time. At midday observe each counter for a minute. Order during an NPC visit, leave, return and collect. Verify rewind, closing time, doorway clearance, player movement and no duplicate actors after a tile reload. Keep the release and expansion holds.

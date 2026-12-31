# 33 · Visible shop pickups

The Step 32 barista and bookseller now have a visible order on the counter when service is ready. The player remains free to leave and return. No new input or route is required. The existing world order history controls visibility, including rewind, reset and closing time. Collection hides the item. This step stops at counter collection. It adds no inventory, physical grasp, payment or scripted camera.

Each shop tile creates one hidden anchor and six noncolliding components per counter on load. The anchor uses the counter rotation and top height without inheriting the block scale. The cup and coaster rest on the raised café display, 45 cm above the solid counter. The blue book sits beside the existing stack. Only visibility changes during service. The employee and props share the same service state. Rebuilding a tile requires no order history migration.

## Reproduce the offline checks

Run in the repository root with the existing GIS environment and Blender 4.3.

```sh
python -m unittest discover -s tests
python -m simulation.preflight --create
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions -fsanitize=undefined tests/pickup.cpp -o ../pickup-test
../pickup-test
g++ -std=c++17 art/staff_probe.cpp -o ../staff-probe
g++ -std=c++17 art/pickup_probe.cpp -o ../pickup-probe
../staff-probe ready > ../ready.csv
../pickup-probe > ../items.csv
for shop in cafe books; do
  blender -b -t 8 --python-exit-code 1 -P art/staff_review.py -- ../ready.csv ../URBANX-$shop-33.jpg "$shop" ../items.csv
done
```

The Python fit check compiles the C++ geometry exporter where g++ is available. It checks support and clearance against the authored furniture, including the espresso machine and book stack. The portable state test covers pause, closing, reopening, collection and rewind. These [café](../evidence/URBANX-cafe-33.jpg) and [bookshop](../evidence/URBANX-books-33.jpg) previews use Blender review lighting with the shared geometry and staff pose. The renders took 30.47 and 38.30 seconds. Engine frame costs remain unmeasured.

## Windows verification

Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` on Windows with UE 5.6. The grey pilot smoke test checks two pickup anchors, part counts, visibility and collision before readiness, after preparation, after collection and after a one-second rewind. In the midday preset, approach each counter and press Enter or controller A. Check the coffee appears after six simulation seconds and the blue book after two. Walk away and return, then collect. Confirm no item blocks the interaction ray. Check switching to dusk and back, repeated orders after 30 seconds, and the unscripted walking detour. Verify native materials and sightlines before accepting the visuals. Keep the release and expansion holds.

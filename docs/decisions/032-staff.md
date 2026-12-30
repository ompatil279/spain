# 32 · Clock-driven shop employees and repeat service

Continuation of Step 31. Keep the Step 18 and 29 holds. The two employee assets are authored anatomical-scale sphere proxies with no collision, face rig, imported mesh, dialogue, cash system or item transfer. They are not photorealistic characters. The existing promenade geometry, routes and data locks remain intact.

## Behaviour and ownership

The clock-driven portable pose helper samples bounded tick phases and interpolates with the simulation blend. It supports an idle stance, preparation, pickup offer and acknowledgement. Both shops have independent history. After collection, a 30 simulation-second acknowledgement prevents immediate duplicate orders. Further orders are available during opening hours. The limit is 128 orders per counter per world session. Restart resets this history. Seeking backwards removes later orders and pickups. Each employee follows the existing opening hours and hides when closed. The tile owns the actor, which is destroyed on unload and reconstructed from current state when loaded again. The movement of the player and traffic never depends on employees.

The station is 80 cm behind the tagged counter at furniture-derived ground height. The café station additionally shifts 55 cm along the frontage to avoid hiding the employee behind the espresso equipment from the entry. The sphere proxy has no collision. The portable fixture checks anatomical reach ranges, time invariance under pause and seek, order boundaries, history truncation and capacity. Python checks the 30 cm standing envelope against authored solid furniture. Neither test proves arm contact with equipment or native collision.

## Reproduce

From the repository root with the existing Python environment:

```sh
python -m unittest discover -s tests
python -m simulation.preflight --create
for t in world city clock replay weather sound exploration shops staff; do
  g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions tests/$t.cpp -o ../$t && ../$t || exit 1
done
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions art/staff_probe.cpp -o ../staff_probe
../staff_probe > ../staff-pose.csv
blender -b -P art/staff_review.py -- ../staff-pose.csv ../cafe.jpg cafe
blender -b -P art/staff_review.py -- ../staff-pose.csv ../books.jpg books
python -m release.audit
```

[Barista review](../evidence/URBANX-Cafe-Staff-32.jpg) and [bookshop review](../evidence/URBANX-Books-Staff-32.jpg) use the shared 13-segment skeleton and the same metric furniture kit, with Blender review materials. Both 900 × 650, 64-sample renders completed (38.93 s and 41.21 s). Unreal costs remain unmeasured. The first café view revealed occlusion; the station shift cleared the sightline in the revised render.

## Windows acceptance

Use `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` in UE 5.6 Windows. Run the existing pilot automation. It now checks two tile-owned nonblocking employee actors. Walk to both shops during operating hours, order and collect, pause mid-preparation and verify the pose freezes, wait 30 simulation seconds and order again. Seek back through both orders and verify staff state, leave the tile and return. Switch to dusk and verify employees hide; check the 60-second take with no interaction. Confirm staff gestures do not intersect shelves, equipment or other characters. Native GPU and build verification are blocked on this host. Keep the release hold until the established street-level and performance gates pass.

# 43 · Plaza attention and facial expressions

[Expression comparison](../evidence/URBANX-Expressions-43.jpg) · [Three walkers](../evidence/URBANX-Reactions-43.jpg)

## Attention

Regular plaza walkers react to the grounded player's physical location, independent of camera choice. Each 50 ms tick resolves movement and turns before checking attention. A visible player within 3 m takes priority over the nearest visible peer within 1.75 m. The forward cone extends 72 degrees either side. Equal distances use stable route order. These are authored pilot settings.

The Unreal adapter checks both ground surfaces and casts between points 158 cm above them on the visibility channel. It ignores the player capsule. Unsupported endpoints fail closed. Only candidates that could win trigger a query. Each such query can cost two support traces and one sight trace. Geometry without visibility collision cannot block sight. Eye height is approximate and other collision-disabled walkers do not occlude each other. Portable tests inject a visibility function. Without one, the test assumes clear sight.

Each history entry holds both endpoints of the reaction, so paused and fractional frames issue no extra sight traces. From 125 cm down to 85 cm a walker raises their brows and relaxes their smile. The head turns at most 0.62 radians either side. Reactions leave player movement, collision, route progress and foot placement alone. A seek outside retained history starts with neutral reactions.

## Rig and evidence

Eight child controls on the head drive the eyelids, brows and mouth corners. The clock staggers blinks by actor with a 100 ms close, 50 ms hold and 150 ms opening. Mirrored imports reverse local yaw for child placement. Full 17-bone legacy assets retain head motion without facial controls. A partial face set fails binding. Wet-night proxies, shop staff and road-crossing actors retain their previous behavior.

The comparison shows idle, a smile and a blink with raised brows. It aligns yaw for comparison. The group still and six-second clip use three synthetic subjects and a scripted visitor crossing their view. Only the offline probe supplies that path. These are Blender studies of stylized geometry. Gameplay capture, speech animation and independent pupil tracking remain outstanding.

An initial close-up revealed a bright seam across closed eyes. Uniform weights around each lash ring now preserve thickness. The FBX checks measure aperture, lash depth, brow and mouth motion in head space on both sides after reimport. Meshes have 8,488, 7,288 and 8,212 vertices. All three reimported with 25 bones and seven material slots. Eye surface height fell from 1.341–1.484 cm open to 0.054–0.059 cm closed.

## Reproduce from the repository root

Use the pilot dependencies, a C++17 compiler, Blender 4.3.2 and FFmpeg.

```sh
set -e
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd detour plaza_navigation; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../43_$n
  ../43_$n
done
python -m unittest discover -s tests
python -m simulation.preflight --create
python -m release.audit
g++ -std=c++17 -O2 -Wall -Wextra -Werror art/rig_probe.cpp -o ../probe43
../probe43 | cmp - art/rig_poses.csv
../probe43 --reaction > ../motion43.csv
blender -b -t 4 --python-exit-code 1 -P art/walker_assets.py -- ../rig43_alt ../verify43.jpg ../URBANX-Expressions-43.jpg
blender -b -t 8 --python-exit-code 1 -P art/walker_assets.py -- ../rig43_assets ../URBANX-Reactions-43.jpg ../motion43.csv ../frames43final
ffmpeg -framerate 20 -i ../frames43final/%04d.jpg -frames:v 120 -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart ../URBANX-Motion-43.mp4
ffmpeg -v error -xerror -i ../URBANX-Motion-43.mp4 -f null -
```

All 18 C++ suites passed with undefined behavior checks. Coverage includes 57,600 blink samples, 14,400 idle poses, 4,320 retargeted poses and 606,594 peer spacing checks. Clear sight produced 565 actor samples with nonzero peer interest. Blocking every view produced zero. Tests cover stable ties, angle wrap, a hidden player, frame batching, fractional pause, rewind and release. The Python suite passed 137 tests including probe replay and pose table comparison. Preflight verified 53 payloads.

## Windows verification pending

Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package` in a clean Windows checkout with UE 5.6 and Blender configured. The importer refuses existing walker folders. The native smoke test exercises mouth and brow controls on compatible rigs. Walk toward and past a pedestrian, switch cameras without moving the pawn, interrupt sight with a solid wall, pause mid-turn and rewind. Check brow motion, glasses clearance, turn direction and foot contacts. Profile UrbanX_PlazaSight and UrbanX_WalkerSkin. Retain the Step 18 and 29 holds.

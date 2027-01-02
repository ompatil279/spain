# 42 · Idle motion and close-up detail

## Movement

WalkerMotion.hpp samples yaw, pitch, breathing and arm relaxation from the simulation tick, fractional blend and actor ID. A paused timestamp returns the same pose. Walking reduces head travel and fades the idle lean and arm offsets. The glances are procedural and do not track nearby actors. WalkerRig.hpp rotates the upper chain about the spine base and keeps the lower body on its existing foot targets. UrbanWalkerSkin.cpp applies the extra head rotation about the up axis after pitch. The optional skeletal pack is still restricted to regular plaza walkers.

## Character generation

The new [Blender close-up](../evidence/URBANX-Idle-42.jpg) uses the C++ idle pose at tick 28. The three generated rigs have shaped jaws and noses, layered eyes, brows, ear detail, lip contours and different hair and accessories. Clothing includes ribbing, raised pockets and zipper pulls. Meshes keep seven material slots. Blender reimport measured 8,472, 7,272 and 8,196 vertices. The round-trip checks exercise the walking pose and compare head orientation and foot contacts at two idle timestamps.

The Blender and Unreal import scripts share roughness values in art/walker_finish.json. Blender adds procedural fabric bump and sheen for review. These extra shader nodes do not transfer over FBX. The editor script only connects roughness to newly imported materials local to the variant. Unrecognized or shared assets fail validation. A fresh generation is needed for the new clothing and face geometry. Existing imported assets are not overwritten.

## Reproduction

Run from the repository root with the pilot dependencies, Blender 4.3.2 and FFmpeg.

```sh
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd detour plaza_navigation; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../42_$n && ../42_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
python -m release.audit
g++ -std=c++17 -O2 -Wall -Wextra -Werror art/rig_probe.cpp -o ../pose42
../pose42 | cmp - art/rig_poses.csv
../pose42 --idle > ../motion42.csv
blender -b -t 8 --python-exit-code 1 -P art/walker_assets.py -- ../rig42_assets ../still42.jpg ../motion42.csv ../frames42
ffmpeg -framerate 20 -i ../frames42/%04d.jpg -frames:v 120 -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart ../URBANX-Motion-42.mp4
```

The last two Blender arguments are optional and enable the six-second preview. The 800 × 464 H.264 clip decoded successfully with 120 frames. It uses six samples per pixel and has visible grain. The higher-quality still took 11.12 s on the final offline run. Decoded pixels matched the earlier render despite metadata differences. Tests covered 14,400 idle poses, limb lengths, maximum head turn rate, actor variation, replay, fixed contacts and importer safeguards using a simulated editor.

## Windows checks pending

In a clean Windows checkout with Blender and UE 5.6 configured, run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package`. Verify material connections, left/right turns, visible ground contacts and runtime cost in the packaged game. Observe the same actors in free exploration and while paused, then rewind. Inspect collars, hair and glasses for clipping. The models are stylized. There are no animated eyelids, facial expressions or speech shapes. Native import, gameplay capture and GPU timing remain unverified. Keep the Step 18 and 29 holds.

# 41 · Skeletal plaza walkers

[Blender review of three original rigs](../evidence/URBANX-Rigs-41.jpg)

## Character pipeline

The project has no approved photorealistic human scans or motion capture. These three stylized characters are generated locally from original geometry. They have different body proportions, jacket and trouser cuts, face and hair details, footwear and accessory colors. The clothing shares a skinned mesh with the body. No external downloads are required during generation.

WalkerRig.hpp converts PlazaGait targets into seventeen named links with fixed limb lengths. The three variants use leg segments of 44, 41.36 and 45.76 cm. The solver lowers the pelvis as needed to keep both feet reachable. Foot offsets remain in physical centimetres. This is procedural retargeting to the three project skeletons. Arbitrary external rigs, motion clips and facial animation are outside this implementation.

The checked-in rig_poses.csv supplies rest and review poses so Windows builds do not need a standalone C++ compiler for Blender. Regenerate it with rig_probe.cpp when the solver changes. The generator creates meshes, armatures and seven material slots per profile. It exports FBX to the ignored Saved directory, reimports and validates each skeleton, checks normalized skin weights and exercises deformation. Blender infers bone connections on reimport, so the verification rig disconnects pelvis translation from the stationary root and uses the original link directions. The studio image shows the generated rigs posed from C++ samples. Raw FBX and generated Unreal content remain outside Git.

## Runtime behavior

For regular plaza walkers the actor selects one of three variants by stable ID. UrbanWalkerSkin.cpp checks the skeleton hierarchy, unit scale, rest joint locations and facing axes before replacing the segmented actor. The head offset identifies forward and the hip span identifies lateral orientation. Mirrored imports swap foot and terrain samples. Component-space rotations transfer the rest directions onto the solved directions while retaining imported bone roll. The original proxy remains available for missing or invalid assets and non-plaza roles. Player movement, crossing replay, shop staff and the wet stress profile are unchanged.

The first use of an installed variant loads its asset synchronously. Profile that first frame and the UrbanX_WalkerSkin scope before increasing population. These characters have no collisions or physics simulation. Clothing deformation, contact on slopes, shadow quality and frame costs still require native evaluation.

## Reproduction and evidence

From the repository root with Blender 4.3.2 and pilot dependencies available, run

```sh
g++ -std=c++17 -Wall -Wextra -Werror art/rig_probe.cpp -o ../probe41
../probe41 | cmp - art/rig_poses.csv
blender -b -t 8 --python-exit-code 1 -P art/walker_assets.py -- ../rig41_assets ../URBANX-Rigs-41.jpg
for n in world city clock replay weather sound exploration shops staff pickup queue clearance bypass reroute routes crowd detour plaza_navigation; do
  g++ -std=c++17 -O2 -fno-exceptions -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/$n.cpp -o ../41_$n && ../41_$n || exit 1
done
python -m unittest discover -s tests
python -m simulation.preflight --create
python -m release.audit
```

The generated CSV matched byte for byte. All 4,320 combinations of body size, stride phase and opposing ground offsets preserved bone lengths and foot targets. The FBX imports passed with 4,180, 4,300 and 4,280 vertices. Blender rendered the adjusted preview in 9.14 seconds. Four Python tests with a simulated editor cover task configuration, missing files, refusal to overwrite existing assets and rejection of incomplete imports. They do not exercise UE.

## Windows acceptance pending

Use a clean checkout with UE_ROOT pointing at UE 5.6 and Blender on PATH or BLENDER_EXE pointing at blender.exe. In PowerShell run

```powershell
./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Walkers -Package
```

The optional Walkers switch runs Blender and the editor import before creating the map. It refuses existing walker assets. On later builds omit Walkers and CreateMap. Check Saved/WalkerSource/Walkers.ready, the three skeletal meshes under /Game/UrbanX/Walkers, UrbanX.Pilot.SpawnAndClock and the packaged executable. The smoke check tests proxy visibility, binding and collision state for installed variants. Follow each profile on foot, pause, reverse the clock, interrupt a detour, and inspect shoulder, knee and shoe motion. Compare clothing materials, left and right contact and first-use timing in the packaged build. Retain the district and public release holds.

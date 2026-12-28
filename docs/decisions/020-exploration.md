# 020 • Player exploration and traffic ownership

Open the [pilot build instructions](017-release.md) first. Use a clean Windows checkout. The existing player character stays possessed. The camera mode never resets the simulation clock or seeks a replay. Move freely with no route file. H toggles diagnostics, which start hidden. C still opens credits. K and L require first person and a running trace blocks camera changes and recovery. A rejected change leaves the current mode intact.

## Controls to verify in Unreal

|Key|Expected result|Scope|
|---|---|---|
|1|First person, WASD and mouse|Return to the walker from a remote camera|
|2|Third person with a camera collision sweep|Uses the articulated scale proxy for now|
|3|Driving request|Denied in this pilot. No interactive Chaos pawn or live transport is connected|
|4|Drone, WASD and Q/E down/up|Camera sweeps against loaded geometry|
|5|Play an explicitly tagged camera sequence|Requires an authored camera-only asset. Press 1 to leave early|
|6|North-up overview, WASD to pan and Q/E to change altitude|Perspective rendering of the loaded city. No satellite image layer|
|7|Planning view, Enter to place or replace a pin|Crosshair coordinates and horizontal separation in metres. No zoning edits|
|8 / 9|Observe a replay vehicle or pedestrian, Tab for next|Independent weak selections. A hidden or destroyed subject returns the observer to walking|
|0|Photo camera with slower travel|F6 saves a pose, F7 restores it. Use a separate screenshot command for images|
|Home|Return to a checked walking position|Validates the loaded floor and capsule. If both points fail, move away or use R to reload|

The left stick moves, the right stick looks, shoulders change altitude, top face cycles views, right face returns to walking, left face selects the next subject and bottom face places a pin. Cycling skips driving and Sequencer. Check stick drift and camera direction on the real controller.

Edit the following section of the active GameUserSettings.ini with the application closed. Use unique movement keys from A B D E F I J N O Q S U W X Y Z. Invalid or duplicate bindings restore the default movement set. The other shortcuts and gamepad mapping are fixed. FOV accepts 35–110 degrees and sensitivity 0.1–4. Comfort slows turning and remote travel.

```ini
[UrbanX.Controls]
Forward=W
Back=S
Left=A
Right=D
Rise=E
Descend=Q
FOV=90
Sensitivity=1
InvertY=False
Comfort=False
```

The single saved photo slot stores local centimetres, pitch, yaw and FOV under UrbanX.Photo. A mismatched format, bad numbers, obstruction or missing support rejects recall. Verify F6, R, F7 over loaded terrain and compare the camera, walker position and simulation time. Saved pose validation does not preserve weather, time of day or visible actors.

## Interactive driving boundary

`traffic.driver.Driver` accepts a dedicated TraCI session, projected network offset and explicit interactive flag. The coordinator must own simulationStep exclusively. Obtain a lease only for a stationary passenger vehicle within 2 m of the door. Pass the chassis centre in UE centimetres, yaw clockwise from grid north and speed in m/s at the next 50 ms tick. The adapter projects the front bumper, holds the route and reads back the placement. It quarantines a session on target loss, drift, collision, teleport or excessive placement error. Discard that connection on failure. For a normal exit, first stop, validate the exit capsule in the world and request release. Only after acknowledgement should the player return to walking. SUMO then resumes speed control.

This adapter assumes forward motion, a centred chassis, the same wheel heading convention and a single coordinator. The pilot uses deterministic recordings. None of the replay actors can become an interactive vehicle. A production path still needs a licensed rig, Chaos suspension and input, a live UE-to-TraCI connection with a shared step clock, verified lanes and safe entry and exit on both sides of the car. Never run the interactive coordinator on a recording.

## Reproduce the checks

```bash
python -m pip install -r requirements.txt -r traffic/requirements.txt
python -m unittest discover -s tests
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions tests/exploration.cpp -o ../exploration
../exploration
python -m traffic.driver_trial
python -m simulation.preflight --create
```

The C++ policy test covers 100 ordered pairs with all prerequisites, with capture locked and with prerequisites absent. It includes malformed shot records and a serialization round trip. It does not render a view. The synthetic straight-road test ran twice on SUMO 1.26.0 with seed 279. Each trial advanced 80 steps. Maximum longitudinal placement discrepancy rounded to six decimals was 0.000000 m. One second after release the speed was 2.304765 m/s. The commands are synthetic and the straight line gives no evidence of steering quality or real-world accuracy.

## Acceptance outstanding

Run the editor smoke test via Pilot.ps1. Check camera occlusion, invalid spawns, animation and streaming around an unscripted detour and return. Inspect remote views for missing cells and verify time and subject identity across transitions. Disable autoplay, tag one reviewed Level Sequence actor UrbanCameraOnly, include camera cuts only and leave player input enabled. Verify completion and early cancellation. Check all shortcuts and gamepad mappings in a packaged build, replay pause and seek, photo reload, performance, and an unobstructed first-person view after the temporary hint fades. No UE capture or performance measurement exists for this change.

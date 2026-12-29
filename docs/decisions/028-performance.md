# 028 • Profiling before optimization

**Packaged UE performance remains unmeasured.** [Portable report](../evidence/URBANX-Step-28.png) and [raw probe results](../evidence/28-replay.csv). No scalability, AI cadence, material or geometry settings were changed. Keep the Step 18 hold.

## Portable replay measurement

On a Linux guest reporting AMD EPYC 7763, GCC 14.2.0, a warm-up pass followed by three in-memory decodes of five traffic chunks produced 27.48, 25.38 and 44.66 ms. Per-frame sample p95 was 711, 722 and 591 ns respectively. Each sample uses the real decoder at half-tick interpolation. The clock call overhead is included. File reads, actor transforms and rendering are excluded. These numbers cannot establish an FPS target. All 27,175 poses per pass were 100–300 m from the fixed origin. No other distance band is covered by that probe. Runtime counts instead measure successfully placed actors relative to the player, including pedestrians. Neither counter tests occlusion.

~~~bash
g++ -O2 -std=c++17 -Wall -Wextra -Werror -fno-exceptions benchmarks/replay_probe.cpp -o ../probe28
../probe28
python -m benchmarks.probe_report ../report28.html
python -m unittest discover -s tests
~~~

## Windows capture procedure

Use the [packaging checklist](017-release.md) with UE 5.6 and a Development build. Create the pilot only in a clean checkout. Keep evidence outside source control. The [Epic tracing guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/developer-guide-to-tracing-in-unreal-engine) explains CPU events and [Insights](https://dev.epicgames.com/documentation/en-us/unreal-engine/trace-quick-start-guide-in-unreal-engine) covers tracing channels.

~~~powershell
.\simulation\UrbanX\Tools\Pilot.ps1 -CreateMap -Package
python -m benchmarks.budget ..\baseline28 --init
$exe = (Get-ChildItem simulation\UrbanX\Saved\Offline -Filter UrbanX.exe -Recurse | Sort-Object { $_.FullName.Length } | Select-Object -First 1).FullName
~~~

Fill manifest.json with the exact source revision, CPU, GPU, driver and installed RAM and VRAM. Record the effective settings as strings keyed by nanite, lumen, virtual_shadows, hlod, texture_streaming, instancing, occlusion, pooling, async_load, animation and distant_ai. Include preset-dependent overrides, inactive systems and an external settings dump. Keep one folder per build and resolution. Start at 1920×1080. Only collect 2560×1440 or 3840×2160 with a named capable device.

~~~powershell
.\simulation\UrbanX\Tools\Profile.ps1 -Executable $exe -Folder ..\baseline28 -Preset 0 -Scene walk1
~~~

Repeat for each G quality level 0–4 and scene walk1, walk2, walk3, wet and traversal. Use the HUD to confirm the selected preset. Keep the display mode, render scale, frame caps, driver, background load, clock, seed 279, default replay and FOV fixed. Wait for shader work to settle and warm up for at least 30 seconds. Align the starting simulation ticks as closely as possible. Use a fresh process each time. Press L in first person and walk manually. Do not drive player input from a recorded camera path. Keep the three 90-second routes within 1.5 m at each one-second checkpoint. Repeat the same route across presets. Rehearse a separate 600-second out-and-back traversal across streamed cells with backtracking. Save cell-load observations. Current finite traffic cannot provide sustained traversal density.

The wet flag uses the default June pilot origin plus 990 minutes (22:00 UTC), storm preset 4 and repeated 60-second plaza clips. Wait for rain to settle. This is a bounded synthetic stress case. The checker requires five successfully placed pedestrians for at least ten cumulative seconds. Inspect the recording for visibility, roof leakage, reflections and shadows. Beyond 1 km, missing content remains untested. K still captures 60 seconds. Never use wet stress output for the normal visual gate.

After each run exit normally and copy the matching full CSV from the packaged game's Saved/Traces folder beside the trace as q0-walk1.csv, changing the stem for each run. Confirm the CSV is complete. Retain the matching q0-walk1.utrace. Review the UrbanX Begin and End bookmarks. Use the same time interval for game, render and GPU tracks. In insights_ms record the mean per-frame milliseconds for each, plus summed UrbanX_TrafficActor and UrbanX_PlazaActor scope durations divided by frame count for actors. Record storage and replay as startup totals in ms from UrbanX_ReadTraffic plus UrbanX_ReadPlaza and UrbanX_DecodeTraffic plus UrbanX_DecodePlaza respectively. Check file activity separately. UrbanX_TrafficSample and UrbanX_PlazaSample measure sampling during play. Do not add overlapping threads or compare startup totals with frame budgets. Missing tracks block review.

Enter warmup_s, peak_vram_bytes from device telemetry, visible pop_in event count, close_detail boolean and review notes with references to matched stills, trace selections and timestamps. Compare façade rails, shop signage, foliage, crossings and pedestrian silhouettes inside 30 m. Process memory is sampled once a second and may miss spikes. Include a per-run q0-walk1.trips.json array of records with string id, status (arrived, unfinished or rejected) and integer last_tick from the full corresponding simulation outcome log. Compare identical simulation windows, including unfinished requests. No inferred arrivals from invisible actors. The capture component does not emit outcome logs or GPU data. Without the independent log, retain the traces but leave the comparison blocked.

~~~powershell
python -m benchmarks.budget ..\baseline28
python -m benchmarks.budget ..\candidate28 --init
python -m benchmarks.budget ..\baseline28 ..\candidate28 > ..\comparison28.json
~~~

After reviewing the baseline, choose one bottleneck and set candidate change to exactly one settings key. Keep everything else fixed and repeat the matrix. For GPU pressure inspect Nanite, Lumen and virtual shadow costs separately. For storage test HLOD, texture residency and async loads individually. For game or render thread pressure isolate instancing, occlusion, pooling, animation budgets and distant AI frequency. Do not change the fixed simulation clock. Start with distance bands [0,30), [30,100), [100,300), [300,1000) and [1000,infinity) metres. Retain close interactions and collision. Do not trial reductions without coverage in the affected band.

The reader rejects reused files, inconsistent routes, changed outcomes and failed close-detail checks. It hashes raw trace files and consumes human-reviewed metrics. It does not decode or certify .utrace contents. Deltas are candidate minus baseline. Report p50, p95, p99, >50 ms hitches, peak memory, drift and pop-in by run. The walk target requires each p95 below 33.3 ms. Reject regressions in close detail, trip outcomes, visible pop-in or stability even if frame time improves. No optimization is approved automatically.

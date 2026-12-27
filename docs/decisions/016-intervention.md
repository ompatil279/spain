# 016 • Experimental lane restriction

The benchmark tests a synthetic lane restriction on the SUMO approach to Aragó × Girona. It does not predict observed Barcelona congestion. The source motor way has five mapped lanes. The simulated outer lane 1408524841#1_0 permits test vehicles in the baseline. No physical lane inspection has been made.

Reproduce [the network](010-traffic.md) then run `python -m traffic.experiment ../traffic10 ../paired16`. The additional arm changes the permissions of only that lane to authority-only at 5 s before the first departure. None of the ten generated types is an authority vehicle. Both arms recompute each vehicle's route on insertion. The three reviewed corridors are enforced. Vehicles used other lanes. No route changed edges. This is a lane substitution experiment with sparse traffic.

Both arms start with five seconds of empty warm-up, one minute of synthetic evening departures, then up to 175 s to clear. End early only if no vehicles remain after measurement. Sample the greatest upstream distance to the rear of any stopped vehicle on the five approach lanes at 1 Hz for 60 samples. Queue p95 uses nearest rank. A boundary sample is within one metre of the upstream limit. Wait is accumulated at 0.5 s intervals below 0.1 m/s through clearance divided by inserted trips. Completion divides arrivals by requests. Trip time starts at the scheduled departure. Travel time median includes completions only. Compare rates alongside times to detect survivor bias. Illegal route or collision aborts the experiment. Uninserted requests remain in missing_ids. No pre-rejections were needed.

|Seed|Requests per arm|Median time change (s)|Queue p95 change (m)|Mean wait change (s)|
|---|---:|---:|---:|---:|
|279|24|+0.750|+4.499|+0.229|
|280|24|+2.100|+5.202|+0.167|
|281|24|+2.625|+7.001|+0.104|
|282|24|+0.050|+4.320|+0.125|
|283|24|+3.325|+4.404|+0.083|

[Machine-readable results](../evidence/16-pairs.json) include per-arm counts, hashes, version and ranges. Both arms completed 120 of 120 trips each. The unchanged seed 279 control reproduced the baseline. tests/test_experiment.py also demonstrates why losing slower trips can misleadingly reduce median travel time. The per-seed means are not a pooled estimate. Validate realistic warm-up queues, control logic, physical access and external demand before policy use.

# 025 • Offline signal comparison

[Browser capture](../evidence/URBANX-Step-25.png) and [90 trial summaries](../evidence/25-results.json).

## Scope and reproduction

The pinned Step 04 export (© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)) identifies signal node 10021413757 and signalized crossing node 3184416461 on primary way 1408524842, Carrer d’Aragó at Girona. Crossing way 611728239 measures 22.47 m along the mapped centreline. The adjacent Girona way 1185524854 is tagged uncontrolled and excluded. Verify source and network hashes, signal membership, path length and straight motor and cycle links on each run. This is map verification only. The [Step 10](010-traffic.md) SUMO network supplies topology. A separate aggregate queue model executes all policies. No live controller interface, exact phase reconstruction, microscopic collision model, physical inspection, turn movements, field demand or UE integration.

From the repo root use Python 3.12 on Linux, a fresh output directory and the Step 10 network. Use the CPU Torch wheel where available.

~~~bash
python -m pip install -r requirements.txt
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r traffic/signal_requirements.txt
python -m unittest discover -s tests
python -m traffic.signal_trial ../core.osm ../traffic10 ../trial25
python -m traffic.signal_trial ../core.osm ../traffic10 ../repeat25
cmp ../trial25/results.json ../repeat25/results.json
cmp ../trial25/events.jsonl ../repeat25/events.jsonl
python -m traffic.signal_report ../trial25/results.json ../report25.html
~~~

Events include each second's phase index and rejected or overridden requests as time, phase, request and reason. The policy archive is a local diagnostic only. Both events and results matched byte for byte on this host. Training versions and input hashes are recorded in results. The tested environment used Torch 2.8.0+cpu and Stable-Baselines3 2.7.1.

## Experiment assumptions

All timing values are authored for this fixture. Hold and advance are the only requests. The independent guard serves motor then cycle then walk, without skipping. Each vehicle group receives 8–20 seconds, three seconds amber and two seconds all red. Walk admits starts for seven seconds then blocks all service for 25 seconds at an assumed 1 m/s. An independent trace check verifies transitions, durations and at most 75 consecutive seconds without a service opportunity. A synthetic priority request at seconds 119 and 419 has first motor service and shortens cycle green only after its minimum. Clearance always wins. Invalid inputs and sensor loss use fixed timing while retaining phase age. Sensor outages suppress policy calls from second 100 through 199. Priority detection is independent.

The fixed plan uses 16 and 10 seconds of green. The responsive policy releases after minimum service when empty or exceeded by another queue by over three requests. CPU PPO seed 25 trains for 8,192 seconds on two other load vectors with randomized seeds above 99,999. It sees phase, elapsed time and three queue sizes before arrivals. Reward is negative total backlog divided by 30. The reloaded model acts deterministically. All policies share identical arrival sequences across five unseen seeds and three unseen Bernoulli load vectors. No tuning on these results.

Service capacity per second is two motor vehicles, one cycle or five pedestrian starts. An emergency uses its motor second exclusively and is counted separately. Queue p95 uses nearest rank on total post-service backlog. Throughput counts ordinary admissions over 600 seconds. Unfinished trips are still queued at cutoff. Delays include censored waits through cutoff, so final waits could be longer. Report the worst mean group delay and the range between group means for fairness. A service opportunity does not guarantee discharge. The independent acceptance check rejects any policy with a wait above 100 seconds, priority timeout or phase violation in any run.

## Decision

Under normal sensing the responsive plan reduced average pedestrian delay by 2.83 seconds but served 3.27 fewer requests per trial than fixed. Mean worst-group waits were 27.73 s fixed, 28.41 s responsive and 43.36 s PPO. Pedestrians were worst in eight fixed runs, cyclists in eleven responsive and nine PPO runs. Maximum priority waits across both conditions were 17, 45 and 45 seconds respectively. No phase violation occurred. PPO exceeded the motor wait limit in five normal and four outage runs, reaching 193 seconds. Reject PPO and retain fixed as the reference. No deployment or coordination. A second connected signal and link travel times require separate verification before coordination.

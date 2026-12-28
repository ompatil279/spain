# 027 • Local city assistant

[Browser capture](../evidence/URBANX-Step-27.png)

## Start and review

Use Python 3.12 and a private journal outside the checkout. Launch from the repository root.

~~~bash
python -m pip install -r requirements.txt
python -m assistant.server ../assistant.sqlite
~~~

Open http://127.0.0.1:8727 in a local browser. This is a single-operator development tool. Do not proxy or expose the port. The database contains local request text, context, results, preview tokens and undo history. Recent activity lists the last 20 requests. An identical request ID with the same fields returns the recorded response. A different payload with that ID is refused. A fresh question supersedes a pending preview. Applying the same setting again does not compound it. Undo restores the previous snapshot. Keep the journal private and use a fresh one when changing experiments.

The default preview date matches the 21 June 2026 lighting study. Use --day YYYY-MM-DD to choose another weather date. Nonexistent or ambiguous Madrid times are rejected. The evening SUMO ledger keeps its independent 28 December 2026 schedule. The player controls movement at all times.

|Example|Effect|
|---|---|
|Show heavy rain at 18:30|Preview weather preset 4 at 16:30 UTC on the default date|
|Increase demand by 40%|Round half up from 24 to 34 synthetic requests, an actual 41.67% increase|
|Close this lane for two hours|Require selected Aragó lane 0, export a SUMO interval from 0 to 7200 seconds|
|Show the five most congested intersections|One comparable approach only, SUMO seeds 279–283|
|Pedestrianize this street|Resolve a selected or named street, record a visual proposal only|
|Compare fixed and AI signals|Read the paired trials for seeds 2511–2515, including PPO rejection|
|Create a sunset tour|Save ten optional local metre positions and the authored June dusk time|
|Follow a tourist to Barceloneta|Explain missing coverage without starting tracking|
|Show the forecast model|Read the synthetic weekly scores from the Step 24 model card|

The assistant uses a closed grammar by default. Optional --model-port PORT calls a local chat-completions server at 127.0.0.1 using model alias local, only for unmatched text. The adapter sends user text and grammar, never the journal or retrieved sources. Treat the local model as untrusted and check the preview. It cannot send confirmation or undo commands. Only files pinned in assistant/sources.json are read for evidence. Responses select specific fields or a constrained numerical excerpt. Source links point to the repository. A changed evidence file requires review before updating its digest.

## Run confirmed traffic edits

Build the [Step 10 network](010-traffic.md) using SUMO 1.26.0 and put the executables on PATH. Use a new output folder.

~~~bash
python -m pip install -r traffic/requirements.txt
python -m assistant.export ../assistant.sqlite ../traffic10 ../assistant-run
sumo -n ../traffic10/eix.net.xml -r ../assistant-run/scenario.rou.xml -a ../assistant-run/scenario.add.xml --step-length 0.05 --lanechange.duration 3 --seed 279 --time-to-teleport -1
~~~

The exporter checks the network before writing files. Regenerated XML may differ in build timestamps and paths. For changed bytes require the same canonical XML digest after excluding comments and stripping surrounding whitespace, plus Step 26 network and routing checks. The scenario JSON retains both hashes. Added requests deterministically copy evenly spaced original modes and routes, with evenly spaced additional departures. No demand calibration is implied. Undo changes the next export only. The other presets are journal metadata without a UE or live traffic bridge.

## Checks

~~~bash
python -m unittest discover -s tests
python -m assistant.check_sumo ../traffic10
python -m pip install playwright
python -m assistant.check_browser /path/to/chromium ../assistant.png
~~~

109 portable tests passed. The browser exercised desktop and narrow layouts, reload, confirmations, repeat requests, undo, origin rejection and disconnected inference. The adapter contract used simulated model responses. No live language model was tested. The SUMO check passed on the original network and a fresh rebuild. All 34 trips finished, with zero observed collisions or teleports. The closed lane stayed empty during traffic and rejected passenger access at second 7199. Access returned by 7201. Demand lasted only one minute. Two pre-existing unrelated controller warnings remain. No GPU or UE performance claim.

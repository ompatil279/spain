# 022 • Barcelona operations console

[Desktop screenshot](../evidence/URBANX-Step-22.png) · [Mobile screenshot](../evidence/URBANX-Step-22-Mobile.png)

This is an optional Next.js application for the reviewed Eixample traffic experiment. The primary application remains the offline UE 5.6 pilot. Playback changes the console cursor only. The map covers a bounded extract. Only the five SUMO approach lanes are selectable and the reviewed restriction applies to lane zero.

## Start locally

Follow [control setup](021-control.md) including the network build and secret initialization. New Compose volumes install all migrations. For an existing control volume, back up and apply database/004.sql once before rebuilding the API and worker. The existing desktop does not use these tables.

```bash
docker compose up --build --wait
cd dashboard
npm ci
npm run build
npm start
```

Use Node 24. Open http://127.0.0.1:3000 and enter the local viewer or operator token. The server forwards authorized requests to the local API on port 8021. Set URBANX_API in the Next.js process for a different trusted upstream. The token stays in browser memory. Keep both services on loopback. Existing registered datasets appear in New pair. If there is no dataset, register the network from the repository root on the host with the operator credential using the following once.

```python
from pathlib import Path
import json, urllib.request, uuid
network = json.loads(Path("geospatial/cache/traffic10/network.json").read_bytes())["network"]
request = urllib.request.Request("http://127.0.0.1:8021/v1/datasets",
    data=json.dumps(dict(name="eixample-16",network=network)).encode(),
    headers={"Authorization":"Bearer "+Path("secrets/operator").read_text().strip(),
             "Content-Type":"application/json","Idempotency-Key":str(uuid.uuid4())})
with urllib.request.urlopen(request) as response:
    print(json.load(response)["id"])
```

## Review a pair

1. Select a lane on the map or use Tab and Enter. Pan with the arrow keys and zoom with plus and minus. Layers toggles footprints, labels, trees and vehicles.
2. Open New pair. Choose the reviewed lane, network, seed and weather label. Submit both runs in one operation. The operator must have two available queue slots.
3. Switch between baseline and restriction at the same second. Play or drag the timeline across the 60 one-second measurements from second 6 to 65. A striped approach indicates a queue of at least 25 m. This is a display threshold only. The measurement covers the approach, not each individual lane.
4. Export JSON after both runs finish. The file includes run IDs, input hashes, settings, frames, both outcomes and the API comparison. No export is enabled for incomplete or stale data.

The console polls the API every 1.2 seconds during processing and every 15 seconds at rest. A refresh failure suspends playback and triggers retries. After 30 seconds without a successful refresh the last result is marked stale. The database retains up to 240 frames per arm in a separate review table. The existing stream keeps its bounded history. The selector lists the 50 latest pairs. Runs started before 004 lack this history and require a new pair. Avoid reusing a dataset for repeated identical seeds when using the older dataset report, which rejects ambiguous pairs.

Urban Planning saves an overhead view. City Analytics reads paired differences. Weather Studio sets metadata only. Cinematic Studio requires a UE camera sequence. AI Assistant requires a connected inference service. No controls in this console write to the desktop simulation.

## Sources and tests

The embedded map includes simplified projected building footprints, names, street trees and approximate street widths. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The extract was retrieved on 26 December 2026. The map data in dashboard/app/map.json are distributed under ODbL 1.0. The lane geometry comes from the reviewed SUMO conversion. Run `python -m geospatial.console_map ../core.osm ../net21` with the pinned extract and corresponding network folder to regenerate the plan. Vehicle symbols are oriented at simulated positions. They are not surveyed vehicle footprints.

For the browser check use an isolated local service with an idle worker, a single registered network and a fresh or completed pair list. Install Playwright for Python and Chromium. Set OPERATOR_TOKEN and VIEWER_TOKEN in the test environment, optionally CHROMIUM for a local browser binary and CAPTURE_DIR for screenshots. Run `python dashboard/check_browser.py` from the root. This launches real jobs, saves a planning view and downloads JSON. Empty, stale, unavailable and failed-run states use intercepted responses and a controlled browser clock. No fake rows or observations ship in the console.

The captured seed 280 matched both Prompt 16 outcomes and their comparison. At second 54 the queue was 21.0 m in the baseline and 26.2 m with the restriction. Across the run the median trip time changed by +2.10 s. Both arms completed 24 trips. Existing network signal warnings remain. These results are synthetic.

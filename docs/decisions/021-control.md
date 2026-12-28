# 021 • Optional control service

The UE pilot still runs offline. The service executes the bounded [Prompt 16 experiment](016-intervention.md) separately. The worker owns its own 20 Hz clock. No web command drives the player or alters a desktop replay.

![Chromium capture of the five live comparison results](../evidence/control21.png)

## Local deployment

Use Linux, Docker Compose v2, Python 3.12 and the permitted pinned 04 OSM export. Use a new output directory. Keep the raw export and generated network outside version control.

```bash
python -m pip install -r requirements.txt -r traffic/requirements.txt
mkdir -p geospatial/cache
python -m traffic.network ../core.osm geospatial/cache/traffic10
python -m backend.bootstrap
docker compose up --build --wait
curl -fsS http://127.0.0.1:8021/health
```

Use a fresh volume for initial setup. For existing databases back up first and apply only missing numbered migrations in order with psql and ON_ERROR_STOP. The 003 camera view uses EPSG:25831. Compose reads local files under secrets, mounts the network read-only and publishes only the API on loopback. Use `docker compose down` to retain history. Do not expose this development configuration publicly. It uses shared role credentials, the bootstrap database user and no external TLS gateway. Plan per-user identity, least-privilege database roles, retention and external limits before deployment beyond the workstation. The audit records the role, resource, revision and action. Token values do not belong in URLs or logs.

## Client protocol

Use bearer authorization in a request header for HTTP and WebSocket. The operator and viewer credentials are distinct. Browser clients need an authenticated same-origin bridge for WebSockets. Use the local /openapi.json schema. Every POST or PUT requires a new UUID in Idempotency-Key. Reuse the same key and payload after a lost reply. A changed payload under the same key returns 409. Supply the integer revision in If-Match on cancel and view replacement.

|Route under /v1|Operation|
|---|---|
|datasets|Register the eixample-16 network SHA-256 from network.json. The worker checks the local artifact and pinned source.|
|scenarios|Specify dataset UUID, seed 279–283, closed boolean and clear or wet authored weather. Weather is metadata only.|
|runs|Queue a scenario UUID. The immutable settings travel with the job. Twelve outstanding jobs maximum.|
|runs/{id}/cancel|Cancel a queued or running job. The lease becomes invalid immediately. SUMO closes at the next publication boundary.|
|views|Save a named local camera in metres and degrees. PUT views/{id} replaces it.|
|comparisons/{baseline}/{closure}|Read paired changes for completed runs with matching inputs.|
|reports/{dataset}|HTML for one baseline and one closure per seed. Use a fresh dataset for each batch.|
|audit/{id}|Read the last 100 audit entries.|
|runs/{id}/stream|Receive a v1 snapshot, then deltas and an end event. Reconnect with ?after=last_sequence.|

GET the four resource collections or append /{id} for one item. GET the final run for the outcome. A snapshot replaces all actor state. For consecutive deltas apply removed IDs then merge changed. The clock tick is in 50 ms intervals, independent of wall time. Each frame includes authored weather, signal strings and current metrics. Null queue means outside measurement. The worker samples every ten ticks and at termination. A gap outside the last 64 frames receives a fresh snapshot. The API reads at most eight deltas per batch. Slow sends time out after three seconds. Workers claim by locked row, renew a 30-second lease with monotonic ticks and fail closed on expiry. Submit a new run to retry a failed job.

## Evidence and repeatability

Use a dedicated empty test database with 002 applied, no active worker, DATABASE_URL and independent OPERATOR_TOKEN and VIEWER_TOKEN values. Use the backend and traffic requirements, pyproj and httpx 0.29.0. Never aim the test harness at a shared queue.

```bash
CONTROL_TEST=disposable python -m unittest backend.test_control -v
python -m backend.verify geospatial/cache/traffic10
```

Five integration tests covered two subscribers, competing owners, identical command retries, stale writes, simulated lease expiry, cancellation, unauthorized writes, invalid inputs, queue limits and recovery within and beyond history. A separate live Uvicorn test used a standalone worker and two authenticated WebSocket clients. Both received sequence 78. Resuming at 78 reached 282 and saw all 24 vehicles for seed 279. Sequence numbers seen at connection depend on timing.

All ten worker outputs and all five comparison responses matched the archived metrics including input hashes. The regenerated network has a different file checksum from 16. The netconvert header includes generation time and local paths. No byte identity or independent street validation is claimed. Existing SUMO signal warnings persist outside the reviewed movements. This experiment cannot establish real traffic effects. The screenshot records API results on the test database. No UE graphics or GPU timing were measured.

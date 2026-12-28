# 024 • Model card for section forecasts and alerts

Experimental offline analysis only. No game, signal controller or public alert consumes these results. [Screenshot](../evidence/URBANX-Step-24.png), [evaluation](../evidence/24-summary.json) and [municipal coverage](../evidence/24-coverage.json).

## Reproduce

Use Python 3.12 at the repository root and a fresh output directory.

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m traffic.forecast_trial ../trial24 --demo
python -m traffic.forecast_report ../review24.html
~~~

The report reads the committed diagnostics. The runner writes summary.json plus predictions.jsonl and alerts.jsonl for inspection. The synthetic v1 fixture uses seed 24 and 12 days of five-minute readings with a daily dropout, weekday-independent traffic waves, artificial rain and injected disruptions. Its strong periodicity favours a seasonal baseline. The metadata records the source, code hashes, lock and sklearn version. Wall times vary by host.

For measured data, archive the section choice, collection window and final cutoff before inspecting labels. Rebuild the [Step 23 audit](023-calibration.md) with approved links and the exact snapshot set. Example only, using an assumed future period and section number:

~~~bash
python -m traffic.forecast_trial ../trial-observed --audit ../reviewed-audit --states ../states23/*.dat --segment 274 --lock 2027-02-01T00:00:00Z --annotations ../tags.csv
~~~

Run separately per approved section. Optional CSV columns are slot,segment,rain,anomaly,reviewer. Use an ISO timestamp with offset at the five-minute bin start. Both flags take 0, 1 or blank for unknown. Require an independent reviewer for each anomaly judgement, including negatives. Rain is matched at the target, anomaly at the current slot. Neither enters the feature matrix. Archive source and review provenance with the CSV. Audit files must be trusted. A changed snapshot hash or missing approval blocks the run. The two 28 December snapshots were 25 minutes apart. No reviewed mapping existed for section 274, and the observed command correctly refused it.

## Timing and safeguards

Predict the current municipal category 1–5 for a bin ending 15, 30 or 60 minutes after the latest completed bin. Rows use bin starts in UTC. Treat current readings as available by bin close, an assumption that requires arrival logs before live use. The municipal forecast field is ignored. Missing readings and closures cannot be targets or origins. Require exact section lags of 0, 5, 15, 30 and 60 minutes plus the known target weekday and minute in Madrid. Missing history or absent model falls back to persistence. Missing current data abstains. The weekly comparator uses the previous week's local target slot, otherwise persistence.

Two consecutive 24-hour expanding-window checks precede a fixed 24-hour final period beginning at the lock. Fit only on targets strictly before each window, test only origins and targets inside it. Earlier observations in a test period can inform later forecasts. No model updates within a period. The cutoff is procedural and recorded, not an access control. Never retune on the final day. Require at least 100 complete examples and two training classes for boosting. Fixed 24 stages, depth two, seed 24. All methods share eligible targets. Macro F1 averages five classes with absent classes scored zero. Sparse slices can depress this metric. Maximum predicted probability is uncalibrated and omitted for fallback. Correlated bins and one final day cannot support reliable confidence intervals.

## Findings and release decision

Final synthetic weekly F1 was 0.5781, 0.5733 and 0.5751 in horizon order. Boosting with fallback scored 0.4280, 0.5275 and 0.4960. Four missing-history cases per horizon used persistence. Local single-call p95 including feature extraction was 0.423–0.438 ms, excluding training and I/O. At 60 minutes the candidate scored 0.0174 on 52 wet bins versus 0.5680 on 222 dry bins, and 0.1915 on 71 weekday peak bins versus 0.3639 elsewhere. Peak hours are 07–10 and 17–20 local, end exclusive. These associations describe only the fixture.

Isolation Forest uses 64 trees on current and earlier categories, default automatic threshold, negative decision score for an alert. Across 849 labelled synthetic bins it detected 15 of 15 injected anomalies but produced 292 false alerts (4.9% precision). No independent anomaly reviews were available. Keep both models experimental. A sequence model is unjustified until a longer independently reviewed series supports repeatable gains over the weekly baseline.

# 023 • Traffic calibration and independent validation

**Status remains synthetic.** [Browser capture](../evidence/URBANX-Step-23.png) and [machine-readable audit](../evidence/23-summary.json).

## What was observed

On 28 December 2026 the [Barcelona municipal state feed](https://www.bcn.cat/transit/dades/dadestrams.dat) returned 534 unique IDs with one common timestamp, 12:10:51 interpreted as Europe/Madrid. Repeated downloads delivered identical bytes. Current code 0 was present on 187 rows and code 6 on two. The remaining 345 rows had congestion categories. A repeat of this live request will usually have a different checksum. The [format reference](https://sigon.gitlab.io/post/2016-04-07-barcelona-live-traffic-map/) separates current conditions from the 15-minute prediction. Only current conditions enter the audit. Never derive vehicle counts from categories.

The catalogued [segment](https://datos.gob.es/en/catalogo/l01080193-relacion-de-tramos-de-la-via-publica-de-la-ciudad-de-barcelona), [itinerary](https://datos.gob.es/en/catalogo/l01080193-definicion-de-itinerarios-de-la-ciudad-de-barcelona-y-especificacion-de-los-tramos-que-los-componen) and [traffic](https://datos.gob.es/en/catalogo/l01080193-informacion-del-estado-del-transito-en-los-tramos-de-la-ciudad-de-barcelona) download attempts returned HTTP 403. We used the two XLS inventories in the [April 2016 mirror](https://github.com/sigon426/transit-bcn/tree/7da9aaa5b70f59222faeb44495b2d0313296e58d/data) for candidate matching only. The archive date is a revision marker. The original survey date is unknown. There are 43 more IDs in the newer feed than the 491 archived sections. Shared identifiers do not guarantee unchanged boundaries or directions.

## Reproduce locally

Use Python 3.12 and the reviewed network from [010](010-traffic.md). Keep the original data outside Git. Check current reuse terms before redistributing any source data. The two archived workbooks should be named TRANSIT_RELACIO_TRAMS.xls and TRANSIT_RELACIO_TRAM_PER_ITINERARI.xls. Compare their SHA-256 values with 23-summary.json for this specific experiment.

```bash
python -m pip install -r requirements.txt -r traffic/requirements.txt
python -m traffic.collect_states ../states23
python -m traffic.calibrate ../traffic10 ../inventory23 ../audit23 --states ../states23/*.dat --vintage 2016-04-07 --holdout 2026-12-28
python -m unittest discover -s tests
```

Use a fresh output folder. Open index.html. Review links.json and intervals.json. The scope is the passenger edge bounding box plus 14 m, not an administrative boundary. The join uses local projected metres. Five samples at 10–90% of each edge must be within 14 m of the section. The signed fraction of progress along the section must have magnitude at least 0.80. Reverse candidates are never accepted. Confidence is absolute progress capped at one, multiplied by one minus mean distance divided by 20 m. This heuristic is not a probability. The candidate threshold is 0.60. Overlapping alternatives over 40% of the shorter edge trigger manual review.

Of 28 sections in this scope, 20 had forward candidate chains across 131 distinct edges. Ten chains had itinerary membership. Seven sections were unmatched, one below threshold and none ambiguous by this rule. Of 20 available section slots, five lacked a current code and 15 await review. Aragó section 274 belongs to itinerary 1. Its 14 candidates span about 529 m in aggregate against a 672 m section. The largest edge endpoint gap is 47.2 m. Junction geometry may account for part of that gap. Verify through connections and the current street layout before acceptance.

Copy review.json outside the result folder. Keep the revision hashes. Populate decisions keyed by section ID with an ordered array named edges and a nonempty reason. An empty array explicitly rejects the section. Include a reviewer, date, and supporting evidence in the reason. Changed source hashes invalidate review. The SUMO network contains generated time and path metadata, so even regenerated files may require a new review. The software checks direction and candidate order. The reviewer must check road identity, topology, endpoint gaps and direction independently.

## Testing later dates

Freeze the cutoff date before inspecting test labels. Use offset-aware ISO timestamps for --start and --end, with end exclusive. The default interval is the first through last observed five-minute bin. Missing slots outside that range require explicit bounds. Ambiguous or nonexistent local times and conflicting values within a slot are rejected. Duplicate readings do not add samples. Code 0 and closure code 6 are excluded from the five congestion classes.

For SUMO edgeData XML use a 300-second aggregation period, passenger traffic, a known simulation epoch and the same network. Run the converter with that epoch, for example:

```bash
python -m traffic.edge_speeds ../traffic10/eix.net.xml ../mean.xml 2026-12-01T19:00:00+01:00 ../speeds.csv
```

The date in the example is a synthetic test epoch. Never assign an arbitrary date to an old replay to manufacture alignment. A 300-second independent SUMO smoke run using the seed 279 evening ledger produced seven sampled passenger edges. No independent matching time series was available. Shorter Step 16 runs cannot stand in for complete five-minute samples. The existing two signal warnings remain open.

For evaluation append --review and --speeds paths to the calibration command. Speeds CSV requires slot, network, edge, speed_mps and free_mps. Use one time-aligned record per edge per interval. All reviewed edges must have positive sampling. The free-flow proxy is maximum permitted passenger-lane speed. The predictor uses length-weighted speed ratios capped at one and rounded speed loss in percentage points. Training-only dynamic programming maximizes classification agreement under a nondecreasing category constraint. Ties prefer the lexicographically smaller class sequence. The comparison predicts the most frequent training category at the Madrid hour, falling back to the global training mode. Mode ties prefer the lower code.

Two training days, two training classes and at least one later paired observation are the minimum for a diagnostic score. That is not a statistical adequacy guarantee. Both methods receive identical held-out segment slots. The confusion CSV uses actual classes in rows and predicted classes in columns. Missing support gives blank recall. errors.geojson is WGS84 and uses null for unscored rates. No claim about real congestion agreement, generalization, superiority to the baseline or causal traffic impact follows from this snapshot.

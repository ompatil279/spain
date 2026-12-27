# 003 • Player control, spatial frame and simulation time

## Player ownership

Spawn into free exploration. No route asset is required. Forward and right are analog inputs rotated by player heading, with a unit cap to avoid diagonal speed gain. The C++ math returns movement intent only. UE CharacterMovement will resolve slope, gravity and collision. A committed player pose selects the streaming cell by floor division, including west and south of zero. 64 m is a test choice pending World Partition profiling. Never derive player position from a replay tick. NPCs can follow trajectories while a player stops or changes direction.

Acceptance for 05–06 requires keyboard and mouse control, a spontaneous turn off Consell, an adjacent cell crossing and return without snapping, world reset or loss of control. Move walking speed and collision authority into the UE character. Keep actors, weather and street state alive independently of camera cuts. In 15 record a minute of live play. Optional cinematic captures cannot pass the free-exploration check. Retain the separate 300 m connectivity test. Limit playable bounds to validated cells until additional districts are built.

## Coordinates

The ICGC chip specifies EPSG:25831. OSM source positions are longitude then latitude. Use ETRS89 / UTM 31N projected east and north in metres for all geometry. See [CRS definition](https://epsg.io/25831) and geospatial/inputs/orthophoto.json. simulation/frame.json pins the projected footway node and transform version. Subtract its east and north for local positions. Pass up as a relative distance only. Vertical datum and absolute origin height remain null until LiDAR metadata and a ground tie establish both. Synthetic zero cannot be used as a sea-level observation.

Local (east, north, up) maps to UE (100 north, 100 east, 100 up). Heading is clockwise from grid north. A turn of exactly 180 degrees resolves to -180. SUMO network XY equals projected XY plus the declared netOffset. Subtract that offset before subtracting the pilot origin. Reject mismatched projections and never infer an offset from the display. The actual SUMO network remains pending.

## Time and records

Use a 50,000 microsecond fixed step. UTC start plus tick times step determines each instant. sim_time_s is derived. Pause freezes accumulated time and seek clears sub-tick remainder. Rendering reads the residual fraction. One owner supplies monotonic elapsed microseconds and processes all elapsed ticks. Display Europe/Madrid. Reject missing local times and require a fold for ambiguous times.

Keys are stable source-qualified identifiers, independent of row order. Samples use composite run, tick and actor or junction/link keys. Preserve multiple directed mappings. Source IDs resolve to a manifest. Null denotes unknown or unobserved, never free flow. Numeric fields use the declared SI units. Validate through contracts.model before writing to SQL. SQL column names carry units, timestamp columns use timestamptz and sample seconds are generated. CSV cells contain JSON scalars or objects to preserve null and units. GeoPackage spatial layers carry typed IDs and JSON attributes. Parquet tick columns are int64.

The offline package contains a separate OSM review GeoPackage. The three object layers and replay records are synthetic tests. Their IDs, origin-relative elevations and clock examples must not enter the real city. The synthetic source checksum covers sorted sample JSON with source_manifest replaced by an empty array. Its example timestamp is synthetic. The manifest hashes all exported payloads for corruption detection. Preserve OSM attribution and ODbL terms in decision 002.

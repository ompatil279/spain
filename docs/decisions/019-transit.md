# 019 • Offline bus and entrance transfers

The corner review prevents district production. This is an isolated network experiment. No TMB timetable, route identification, operational approval, street link, live observation or Unreal bus animation is included.

Run from the project root with Python 3.12 and the project dependencies.

```
python -m unittest discover -s tests -p "test_t*.py"
python -m traffic.transit
```

The [recorded example](../evidence/transit19.json) uses fictional stops and times. Two people board A at service second 90000. A third cannot board the full bus and a fourth arrives late. The bus departs seven seconds behind plan and reaches B at 90607. An entrance connection allows walking in at least 35 seconds. The 45-second transfer makes the next bus with eight seconds to spare. The 60-second transfer misses it by seven. The successful rider reaches C at 90905. Three boardings reconcile to three exits and both vehicles finish empty.

Dwell uses three seconds for doors, one per alighting and two per boarding. The boarding cutoff is the later of actual arrival and scheduled departure. A late boarding within that window can extend dwell. FIFO ties use rider ID. Missed and denied trips need subsequent replanning. These assumptions await calibration.

## Local feed review

Keep the permitted ZIP under geospatial/raw. Record permission, collection time and checksum before use. Select a service day and known trip IDs from that version. Follow the [GTFS Schedule reference](https://gtfs.org/documentation/schedule/reference/) for service dates. Use elapsed seconds from local noon minus twelve absolute hours for Madrid DST transitions.

```python
from datetime import date
from traffic.timetable import load
from traffic.transit import Journey, Leg, replay

trip = input("Reviewed bus trip ID > ")
day = date.fromisoformat(input("Service day YYYY-MM-DD > "))
services, stops = load("geospatial/raw/tmb.zip", day, {trip})
if trip in services:
    calls = services[trip].calls
    print(calls, stops)
    rider = Journey(calls[0].arrival, (Leg(trip, 0, len(calls)-1),))
    print(replay(services, {trip: 1}, {"synthetic": rider}))
```

Only fixed times, route type 3, explicit shapes and normal pickup and dropoff are supported. Stop indices are zero-based after ordering. Review agency and route access separately. Fixed walking times represent travel to an entrance. No underground path is inferred. Frequency trips require expansion first. Next verify the service geometry against the buffered network, transfer permissions, fleet capacities and stop accessibility before exporting to the pilot.

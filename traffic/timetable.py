"""Offline fixed-stop GTFS subset. Import only explicitly selected bus trips."""
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import TextIOWrapper
import re
from zipfile import ZipFile
from zoneinfo import ZoneInfo


def seconds(value):
    if not re.fullmatch(r"[0-9]{1,2}:[0-5][0-9]:[0-5][0-9]", value):
        raise ValueError(f"Missing or invalid fixed time {value!r}")
    h, m, s = map(int, value.split(":"))
    return 3600*h + 60*m + s


def instant(day, elapsed):
    noon = datetime(day.year, day.month, day.day, 12, tzinfo=ZoneInfo("Europe/Madrid"))
    return noon.astimezone(timezone.utc) + timedelta(seconds=elapsed - 43200)


def rows(feed, name):
    with feed.open(name + ".txt") as source:
        reader = csv.DictReader(TextIOWrapper(source, encoding="utf-8-sig", newline=""))
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed {name} row {reader.line_num}")
            yield row


def index(data, key):
    result = {}
    for row in data:
        if not row[key] or row[key] in result:
            raise ValueError(f"Missing or duplicate {key}")
        result[row[key]] = row
    return result


def services(feed, day):
    def date(value):
        return datetime.strptime(value, "%Y%m%d").date()

    names = feed.namelist()
    if "feed_info.txt" in names:
        for info in rows(feed, "feed_info"):
            if info.get("feed_end_date") and day > date(info["feed_end_date"]):
                raise ValueError("Expired schedule")
            if info.get("feed_start_date") and day < date(info["feed_start_date"]):
                raise ValueError("Schedule not active yet")
    weekday = "monday tuesday wednesday thursday friday saturday sunday".split()[day.weekday()]
    active, coverage = set(), []
    if "calendar.txt" in names:
        for key, row in index(rows(feed, "calendar"), "service_id").items():
            start, end = date(row["start_date"]), date(row["end_date"])
            coverage.extend([start, end])
            if start <= day <= end and row[weekday] == "1":
                active.add(key)
    if "calendar_dates.txt" in names:
        changed = set()
        for row in rows(feed, "calendar_dates"):
            current = date(row["date"])
            coverage.append(current)
            if current == day:
                key = row["service_id"]
                if key in changed or row["exception_type"] not in ("1", "2"):
                    raise ValueError("Conflicting service exception")
                changed.add(key)
                (active.add if row["exception_type"] == "1" else active.discard)(key)
    if not coverage or not min(coverage) <= day <= max(coverage):
        raise ValueError("Outside timetable coverage")
    return active


@dataclass(frozen=True)
class Call:
    stop: str
    arrival: int
    departure: int
    pickup: bool
    dropoff: bool


@dataclass(frozen=True)
class Service:
    route: str
    calls: tuple
    shape: tuple


def point(row, prefix):
    lat, lon = (float(row[prefix + suffix]) for suffix in ("_lat", "_lon"))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lon


def load(path, day, selected):
    """Return planned services and stop coordinates in (latitude, longitude) order."""
    with ZipFile(path) as feed:
        if len(feed.namelist()) != len(set(feed.namelist())):
            raise ValueError("Ambiguous archive")
        if {r["agency_timezone"] for r in rows(feed, "agency")} != {"Europe/Madrid"}:
            raise ValueError("Expected Barcelona agency timezone")
        active = services(feed, day)
        routes = index(rows(feed, "routes"), "route_id")
        trips = index((r for r in rows(feed, "trips") if r["trip_id"] in selected), "trip_id")
        if set(trips) != set(selected):
            raise ValueError("Unknown trip")
        if "frequencies.txt" in feed.namelist():
            if any(r["trip_id"] in trips for r in rows(feed, "frequencies")):
                raise ValueError("Frequency service requires expansion")
        calls = {k: {} for k, r in trips.items() if r["service_id"] in active}
        shapes = {trips[k]["shape_id"]: {} for k in calls}
        for row in rows(feed, "shapes"):
            if row["shape_id"] in shapes:
                shape = shapes[row["shape_id"]]
                seq = int(row["shape_pt_sequence"])
                if seq < 0 or seq in shape:
                    raise ValueError("Invalid shape sequence")
                shape[seq] = point(row, "shape_pt")
        for row in rows(feed, "stop_times"):
            if row["trip_id"] not in calls:
                continue
            table = calls[row["trip_id"]]
            seq = int(row["stop_sequence"])
            if seq < 0 or seq in table:
                raise ValueError("Invalid stop sequence")
            table[seq] = Call(row["stop_id"], seconds(row["arrival_time"]),
                              seconds(row["departure_time"]), row.get("pickup_type", "") in ("", "0"),
                              row.get("drop_off_type", "") in ("", "0"))
        required = {c.stop for table in calls.values() for c in table.values()}
        stops = index((r for r in rows(feed, "stops") if r["stop_id"] in required), "stop_id")
        if set(stops) != required:
            raise ValueError("Missing stop")
        planned = {}
        for key, table in calls.items():
            route = trips[key]["route_id"]
            shape = shapes[trips[key]["shape_id"]]
            if routes[route]["route_type"] != "3" or len(shape) < 2 or len(table) < 2:
                raise ValueError("Expected bus with shape and two or more stops")
            ordered = tuple(table[i] for i in sorted(table))
            timeline = [t for c in ordered for t in (c.arrival, c.departure)]
            if timeline != sorted(timeline):
                raise ValueError("Backwards service clock")
            planned[key] = Service(route, ordered, tuple(shape[i] for i in sorted(shape)))
        return planned, {k: point(r, "stop") for k, r in stops.items()}

"""Validate matched packaged-build captures and independently reviewed Insights data."""
import argparse
import csv
from hashlib import file_digest
import json
from math import dist, isfinite
from pathlib import Path

from benchmarks.review import read

CHANGES = ("nanite", "lumen", "virtual_shadows", "hlod", "texture_streaming",
           "instancing", "occlusion", "pooling", "async_load", "animation", "distant_ai")
TRACKS = ("game", "render", "gpu", "storage", "actors", "replay")
SCENES = {"walk1": 90, "walk2": 90, "walk3": 90, "wet": 90, "traversal": 600}
RESOLUTIONS = ((1920, 1080), (2560, 1440), (3840, 2160))
METRICS = ("p50_ms", "p95_ms", "p99_ms", "peak_process_ram_bytes", "peak_vram_bytes",
           "max_drift_s", "pop_in", "over_50ms")


def template():
    return dict(hardware=dict.fromkeys(("cpu", "gpu", "driver", "ram", "vram")),
                resolution=list(RESOLUTIONS[0]), build=None, change="baseline",
                settings={}, runs={f"q{preset}-{scene}": dict(
                    warmup_s=None, peak_vram_bytes=None, pop_in=None, close_detail=None,
                    review=None, insights_ms=dict.fromkeys(TRACKS))
                    for preset in range(5) for scene in SCENES})


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0


def fingerprint(path):
    require(path.is_file() and path.stat().st_size > 0, f"missing {path}")
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def outcomes(path):
    trips = json.loads(path.read_bytes())
    require(isinstance(trips, list) and len(trips) > 0, "missing trip outcomes")
    ids = set()
    for row in trips:
        require(set(row) == {"id", "status", "last_tick"} and type(row["id"]) is str
                and row["id"] and row["id"] not in ids
                and row["status"] in ("arrived", "unfinished", "rejected")
                and type(row["last_tick"]) is int and row["last_tick"] >= 0, "invalid outcomes")
        ids.add(row["id"])
    return sorted(trips, key=lambda r: r["id"])


def capture(folder, key, info, resolution):
    preset, scene = key.split("-")
    path = folder/(key+".csv")
    require(set(info) == set(template()["runs"][key]), key+" metadata")
    stats = read(path, SCENES[scene], resolution)
    wet = scene == "wet"
    require(stats["scenario"] == [0, 4 if wet else 0], key+" scene")
    peaks = [0]*5
    occupied = 0
    with path.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            require(int(row["preset"]) == int(preset[1]) and int(row["night"]) == wet,
                    key+" preset or night changed")
            require(0 < int(row["ram_bytes"]) and float(row["elapsed_s"]) <= SCENES[scene]+1,
                    key+" memory or duration")
            bands = [int(row["band"+str(i)]) for i in range(5)]
            crowd = int(row["crowd"])
            require(min(bands) >= 0 and 0 <= crowd <= sum(bands), key+" invalid population")
            peaks = list(map(max, peaks, bands))
            if wet:
                require(float(row["rain_fraction"]) >= .95, key+" storm not settled")
                if crowd >= 5:
                    occupied += float(row["frame_ms"])/1000
    require(not wet or occupied >= 10, key+" inadequate crowd coverage")
    require(number(info["warmup_s"]) and info["warmup_s"] >= 30, key+" warmup")
    require(type(info["peak_vram_bytes"]) is int and info["peak_vram_bytes"] > 0, key+" VRAM")
    require(type(info["pop_in"]) is int and info["pop_in"] >= 0 and
            type(info["close_detail"]) is bool and isinstance(info["review"], str)
            and info["review"].strip(), key+" visual review")
    timings = info["insights_ms"]
    require(set(timings) == set(TRACKS) and all(number(x) for x in timings.values())
            and min(timings[k] for k in ("game", "render", "gpu")) > 0, key+" Insights")
    return dict(**stats, **info, peak_actors_by_band=peaks, crowd_s=round(occupied, 3),
                trace=fingerprint(folder/(key+".utrace")),
                outcomes=outcomes(folder/(key+".trips.json")))


def same_route(a, b):
    points = zip(a["position_samples"], b["position_samples"], strict=True)
    require(max(dist(x, y) for x, y in points) <= 1.5, "different routes")


def audit(folder):
    data = json.loads((folder/"manifest.json").read_bytes())
    expected = template()
    resolution = tuple(data["resolution"])
    require(resolution in RESOLUTIONS, "resolution")
    require(set(data["hardware"]) == set(expected["hardware"]) and
            all(type(v) is str and v.strip() for v in [*data["hardware"].values(), data["build"]]),
            "name the build, hardware and driver")
    require(set(data["settings"]) == set(CHANGES) and all(
        type(v) is str and v.strip() for v in data["settings"].values()), "record settings")
    require(set(data["runs"]) == set(expected["runs"]), "incomplete preset matrix")
    runs = {k: capture(folder, k, info, resolution) for k, info in data["runs"].items()}
    for field in ("trace", "digest"):
        require(len({r[field] for r in runs.values()}) == len(runs), "duplicate "+field)
    for key, r in runs.items():
        scene = key.split("-")[1]
        ref = runs["q0-"+("walk1" if scene.startswith("walk") else scene)]
        same_route(ref, r)
        require(ref["outcomes"] == r["outcomes"], key+" inconsistent trip outcomes")
    data["runs"] = runs
    data["frame_target_met"] = all(r["p95_ms"] < 33.3 for k,r in runs.items() if "-walk" in k)
    return data


def compare(before, after):
    require(before["change"] == "baseline" and after["change"] in CHANGES, "identify one change")
    for k in ("resolution", "hardware"):
        require(before[k] == after[k], k+" mismatch")
    changed = {k for k in CHANGES if before["settings"][k] != after["settings"][k]}
    require(changed == {after["change"]}, "change exactly one setting")
    require(before["runs"].keys() == after["runs"].keys(), "unmatched runs")
    for field in ("trace", "digest"):
        require(not {r[field] for r in before["runs"].values()}.intersection(
            r[field] for r in after["runs"].values()), "reused "+field)
    deltas = {}
    for k, a in before["runs"].items():
        b = after["runs"][k]
        same_route(a, b)
        require(a["outcomes"] == b["outcomes"], k+" trip mismatch")
        require(a["close_detail"] and b["close_detail"], k+" close detail failed")
        deltas[k] = {m: b[m]-a[m] for m in METRICS}
        deltas[k]["insights_ms"] = {t: b["insights_ms"][t]-a["insights_ms"][t] for t in TRACKS}
    return deltas


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("baseline", type=Path)
    cli.add_argument("candidate", type=Path, nargs="?")
    cli.add_argument("--init", action="store_true")
    args = cli.parse_args()
    if args.init:
        args.baseline.mkdir(parents=True, exist_ok=False)
        (args.baseline/"manifest.json").write_text(json.dumps(template(), indent=2))
    else:
        base = audit(args.baseline)
        require(base["change"] == "baseline", "baseline required")
        result = dict(baseline=base)
        if args.candidate:
            other = audit(args.candidate)
            result.update(candidate=other, deltas=compare(base, other))
        print(json.dumps(result, indent=2, allow_nan=False))

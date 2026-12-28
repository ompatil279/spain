"""Run a fixed diagnostic or a hash-matched Step 23 section audit."""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from random import Random

import sklearn

from geospatial.integrity import digest
from simulation.frame import MADRID
from traffic.calibration import STEP, observations
from traffic.forecast import DAY, evaluate, windows


def demo():
    lock = datetime(2026, 6, 16, tzinfo=timezone.utc)
    rng = Random(24)
    series, rain, labels = {}, {}, {}
    for i in range(-288*11, 288):
        t = lock + STEP*i
        hour = t.astimezone(MADRID).hour
        rain[t] = i % 420 < 64
        peak = hour in (7, 8, 9, 17, 18, 19)
        labels[t] = 140 <= i % 288 < 145
        value = 1 + 2*peak + rain[t] + rng.choice([0, 0, 0, 1])
        if i % 288 != 92:
            series[t] = 5 if labels[t] else value
    return lock, series, rain, labels


def annotations(path, section):
    rain, labels = {}, {}
    if path:
        with path.open(encoding="utf8") as source:
            for row in csv.DictReader(source):
                t = datetime.fromisoformat(row["slot"])
                if t.tzinfo is None or int(row["segment"]) != section:
                    raise ValueError("wrong segment or missing offset")
                t = t.astimezone(timezone.utc)
                list(windows(t))
                for field, values in (("rain", rain), ("anomaly", labels)):
                    if row[field] == "":
                        continue
                    if row[field] not in ("0", "1") or t in values:
                        raise ValueError("invalid or duplicate annotation")
                    if field == "anomaly" and not row["reviewer"].strip():
                        raise ValueError("reviewer required")
                    values[t] = row[field] == "1"
    return rain, labels


def observed(audit, paths, section, lock, annotation):
    manifest = json.loads((audit/"summary.json").read_bytes())["manifest"]
    if sorted(map(digest, paths)) != sorted(manifest["states"]):
        raise ValueError("states differ from audit")
    row = json.loads((audit/"links.json").read_bytes())[str(section)]
    packet = json.loads((audit/"review.json").read_bytes())
    decision = packet["decisions"].get(str(section))
    if (row["state"] != "reviewed" or not row["edges"] or not manifest["review"]
            or not decision or decision != row["review"] or decision["edges"] != row["edges"]
            or packet["revisions"] != manifest["revisions"]):
        raise ValueError("section lacks an approved Step 23 mapping")
    start, end = (datetime.fromisoformat(manifest[k]) for k in ("start", "end"))
    if lock.tzinfo is None or not start <= lock-2*DAY or end < lock+DAY:
        raise ValueError("audit must cover validation and final windows")
    series = {t: value for (t, sid), value in observations(paths).items()
              if sid == section and start <= t < end}
    return series, *annotations(annotation, section), manifest


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--audit", type=Path)
    cli.add_argument("--states", nargs="+", type=Path)
    cli.add_argument("--segment", type=int)
    cli.add_argument("--lock", type=datetime.fromisoformat)
    cli.add_argument("--annotations", type=Path)
    args = cli.parse_args()
    if args.demo:
        if any(v is not None for v in (args.states, args.segment, args.lock, args.annotations)):
            cli.error("demo takes no observation inputs")
        lock, series, rain, labels = demo()
        meta = dict(source="synthetic-v1", seed=24)
    else:
        if not (args.states and args.segment and args.lock and args.lock.tzinfo):
            cli.error("provide --states, --segment and an offset-aware --lock")
        lock = args.lock.astimezone(timezone.utc)
        series, rain, labels, manifest = observed(args.audit, args.states, args.segment,
                                                  lock, args.annotations)
        meta = dict(source="Barcelona", segment=args.segment, manifest=manifest,
                    annotations=digest(args.annotations) if args.annotations else None)
    result = evaluate(series, lock, rain, labels)
    meta.update(lock=lock.isoformat(), sklearn=sklearn.__version__, slots=len(series),
                code=digest(Path(__file__).with_name("forecast.py")), runner=digest(Path(__file__)))
    args.output.mkdir(parents=True, exist_ok=False)
    for key in ("predictions", "alerts"):
        records = result.pop(key)
        with (args.output/(key+".jsonl")).open("w", encoding="utf8") as out:
            for record in records:
                print(json.dumps(record, allow_nan=False), file=out)
    (args.output/"summary.json").write_text(json.dumps(dict(meta=meta, **result),
                                                       allow_nan=False, indent=2)+"\n")


if __name__ == "__main__":
    main()

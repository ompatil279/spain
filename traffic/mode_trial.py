"""Evaluate checked planning scenarios using the Step 16 paired SUMO protocol."""
from argparse import ArgumentParser
from dataclasses import asdict
import json
from pathlib import Path
from statistics import mean
import subprocess

from geospatial.integrity import digest
from traffic.experiment import SEEDS, run
from traffic.planning import Scenario, Edit, inspect, allocate, EFFECTS


def compare(folder, out, scenarios):
    base = Scenario(digest(folder/"eix.net.xml"))
    jobs = []
    for scenario in [base, *scenarios]:
        shapes, gaps = inspect(folder, scenario)
        version = scenario
        while version.edits:
            version = version.undo()
        if version.key() != base.key():
            raise ValueError("undo failed")
        if any(EFFECTS[e.kind][1] == "visual only" for e in scenario.edits):
            raise ValueError("preview only")
        parameters = {e.kind: e.value for e in scenario.edits}
        jobs.append((scenario, allocate(parameters.get("shift", 0)), "close_lane" in parameters))
    if len({s.key() for s, _, _ in jobs}) != len(jobs):
        raise ValueError("duplicate scenario")
    out.mkdir(exist_ok=False)
    results = []
    for index, (scenario, selections, closed) in enumerate(jobs):
        arms = []
        for seed in SEEDS:
            ids = selections[seed]["selected"]
            row = run(folder, out, seed, closed, f"arm{index}-{seed}", shifted=ids)
            if index == 0 and seed == SEEDS[0]:
                if run(folder, out, seed, False, "control", shifted=[]) != row:
                    raise ValueError("control drift")
            if row["teleported"] or row["missing_ids"] or row["reroutes"]:
                raise ValueError("incomplete or rerouted trip")
            if index:
                original = results[0]["arms"][len(arms)]
                expected = dict(original["modes"])
                expected.update(dict.fromkeys(ids, "bike"))
                if row["modes"] != expected or row["seed"] != original["seed"]:
                    raise ValueError("unpaired manifest")
            row["bike_trips"] = list(row["modes"].values()).count("bike")
            arms.append(row)
        keys = ("median_time_s", "mean_wait_s", "queue_p95_m", "bike_trips", "bike_km", "car_co2_g")
        averages = {k: round(mean(r[k] for r in arms), 4) for k in keys}
        results.append(dict(key=scenario.key(), undo=version.key(), edits=asdict(scenario)["edits"],
                            assignments=selections, arms=arms, averages=averages))
    ranking = sorted(range(len(results)), key=lambda i: (
        results[i]["averages"]["mean_wait_s"], results[i]["averages"]["queue_p95_m"], i))
    if digest(folder/"eix.net.xml") != base.key():
        raise ValueError("network mutation")
    report = dict(synthetic=True, version=subprocess.check_output(["sumo", "--version"],
                  text=True).splitlines()[0], endpoint_gaps_m=gaps, shapes=shapes,
                  scenarios=results, ranking=ranking, walking_delay=None, transit_demand=None)
    (out/"planning.json").write_text(json.dumps(report, allow_nan=False)+"\n")
    return report


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("network", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--patch", type=Path)
    args = cli.parse_args()
    base = Scenario(digest(args.network/"eix.net.xml"))
    scenarios = [base.apply(Edit("shift", "arago", n)) for n in (30, 60)]
    if args.patch:
        patch = json.loads(args.patch.read_bytes())
        scenarios = [Scenario(patch["network"], [Edit(**e) for e in patch["edits"]])]
    compare(args.network, args.output, scenarios)

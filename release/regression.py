"""Compare regenerated offline evidence to the recorded pilot. Never ignore score changes."""
import json
from pathlib import Path
from argparse import ArgumentParser
from assistant.export import revision
from release.audit import checksum

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/"docs/evidence"


def load(path):
    return json.loads(path.read_bytes())


def same(a, b, name):
    if a != b:
        raise ValueError("regression in "+name)


def tree(folder):
    return {p.name: checksum(p) for p in folder.iterdir() if p.is_file()}


def compare(work):
    first = load(work/"gis29a/manifest.json")
    second = load(work/"gis29b/manifest.json")
    same(first["feature_sha256"], second["feature_sha256"], "GIS repeatability")
    same(first["feature_sha256"], "421702fe7cc77389682cdf53c9f1e0d1769343cd44e006b510ea1785d67bc93c",
         "GIS reference")
    same(tree(work/"protected29"), tree(ROOT/"simulation/UrbanX/Content/UrbanXData/Protected"),
         "protected replay")
    net = revision(work/"net29/eix.net.xml", load(EVIDENCE/"26-planning.json")["scenarios"][0]["key"])
    paired = load(work/"pair29/pairs.json")
    same(paired["network"], net, "paired network")
    previous = load(EVIDENCE/"16-pairs.json")
    previous["network"] = net
    same(paired, previous, "five paired seeds")
    forecast = load(work/"ml29/summary.json")
    card = load(EVIDENCE/"24-summary.json")
    for record in [forecast, card]:
        for row in record["results"]:
            row.pop("latency_ms_p50_p95")
    same(forecast, card, "forecast and anomalies")
    signals = load(work/"signal29/results.json")
    expected = load(EVIDENCE/"25-results.json")
    expected["site"]["network"] = net
    same(signals, expected, "signal policies")
    alternatives = load(work/"mode29/planning.json")
    reference = load(EVIDENCE/"26-planning.json")
    from traffic.planning import Scenario, Edit
    for arm in reference["scenarios"]:
        arm["key"] = Scenario(net, [Edit(**e) for e in arm["edits"]]).key()
        arm["undo"] = net
    same(alternatives, reference, "scenario results")
    residuals = load(work/"gis29a/residuals.json")
    return dict(features=first["feature_sha256"], counts=first["counts"],
                image_median_m=residuals["median_m"], survey=residuals["survey_gate"],
                network=net, protected_chunks=len(tree(work/"protected29")),
                pairs=len(paired["pairs"]), spread=paired["spread"], signals=signals["verdict"],
                signal_runs=len(signals["rows"]), forecast_windows=len(forecast["results"]),
                scenario_rank=alternatives["ranking"])


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("work", type=Path)
    print(json.dumps(compare(parser.parse_args().work), indent=2, allow_nan=False))

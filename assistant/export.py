"""Materialize only confirmed synthetic changes. Never launch a job implicitly."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from geospatial.integrity import digest
import json
import xml.etree.ElementTree as ET

from assistant.session import Session
from assistant import evidence as refs
from traffic.experiment import LANE
from traffic.planning import Scenario, Edit, inspect
from traffic.run import ledger, routes


# SUMO embeds generation time and absolute paths in the XML header comment.
CANONICAL = "bd0d2453781c4d321ff8276a5816502125023078f42f2946ea24b808fb3aa880"


def revision(path, reference):
    key = digest(path)
    if key != reference:
        xml = ET.canonicalize(from_file=path, strip_text=True)
        if sha256(xml.encode()).hexdigest() != CANONICAL:
            raise ValueError("network differs from the reviewed SUMO build")
    return key


def export(state, network, out):
    reference = refs.read(refs.PLAN)["scenarios"][0]["key"]
    if any(item.get("network", reference) != reference for item in state.values()):
        raise ValueError("scenario based on stale evidence")
    key = revision(network/"eix.net.xml", reference)
    scenario = Scenario(key)
    if "close" in state:
        scenario = scenario.apply(Edit("close_lane", LANE, 1))
    inspect(network, scenario)
    plan = ledger(19, 279)
    original = plan["trips"][:]
    extra = state.get("demand", {}).get("added", 0)
    for i in range(extra):
        source = original[i*len(original)//extra]
        plan["trips"].append(dict(source, id=f"extra_{i}", depart_tick=(2*i+1)*600//extra))
    plan["trips"].sort(key=lambda t: t["depart_tick"])
    additions = ET.Element("additional")
    if "close" in state:
        rule = ET.SubElement(additions, "rerouter", id="pilot", edges=LANE.rsplit("_", 1)[0])
        period = ET.SubElement(rule, "interval", begin="0", end="7200")
        ET.SubElement(period, "closingLaneReroute", id=LANE, allow="authority")
    out.mkdir(exist_ok=False)
    routes(plan, out/"scenario.rou.xml")
    ET.ElementTree(additions).write(out/"scenario.add.xml", encoding="utf8")
    (out/"scenario.json").write_text(json.dumps(dict(network=key, reference=reference, state=state, plan=plan), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser()
    for name in ("journal", "network", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not args.journal.is_file():
        cli.error("journal does not exist")
    stack, _ = Session(args.journal).current()
    export(stack[-1] if stack else {}, args.network, args.output)

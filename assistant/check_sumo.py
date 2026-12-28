"""Opt-in end-to-end test against a matching offline pilot build."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import traci

from assistant.export import export
from assistant.session import Session, LANE


def check(network):
    with TemporaryDirectory() as temp:
        journal = Session(":memory:")
        for index, command in enumerate(("Increase demand by 40%", "Close this lane for two hours")):
            pending = journal.request(f"ask{index}", command, lane=LANE)
            result = journal.request(f"apply{index}", action="apply", token=pending["token"])
            assert result["status"] == "applied"
        out = Path(temp)/"export"
        export(result["state"], network, out)
        journal.db.close()
        traci.start(["sumo", "-n", str(network/"eix.net.xml"), "-r", str(out/"scenario.rou.xml"),
                     "-a", str(out/"scenario.add.xml"), "--step-length", "0.05", "--seed", "279",
                     "--lanechange.duration", "3", "--time-to-teleport", "-1", "--no-step-log"])
        try:
            finished = set()
            while traci.simulation.getTime() < 240 and traci.simulation.getMinExpectedNumber():
                traci.simulationStep()
                assert not traci.simulation.getStartingTeleportIDList()
                assert not traci.simulation.getCollidingVehiclesIDList()
                assert not traci.lane.getLastStepVehicleIDs(LANE)
                finished.update(traci.simulation.getArrivedIDList())
            assert len(finished) == 34
            traci.simulationStep(7199)
            assert "passenger" not in traci.lane.getAllowed(LANE)
            traci.simulationStep(7201)
            assert "passenger" in traci.lane.getAllowed(LANE)
            print("34 arrivals with lane restriction, reopened after two hours")
        finally:
            traci.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]))

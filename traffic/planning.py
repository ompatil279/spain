"""Immutable scenario stacks over a pinned SUMO network. Coordinates are SUMO metres."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math

from geospatial.integrity import digest, ROOT
from traffic.experiment import LANE, SEEDS
from traffic.network import CLASSES, ROUTES, allowed
from traffic.run import ledger

# Each entry specifies geometry, behaviour, metric and parameter units.
EFFECTS = {
    "pedestrianize": ("street overlay", "visual only", "none", "width_m"),
    "close_lane": ("lane exclusion", "deny non-authority traffic", "queue and travel time", "enabled"),
    "cycle_lane": ("cycle stripe", "visual only", "none", "width_m"),
    "signal": ("signal marker", "visual only", "none", "cycle_s"),
    "bus": ("service marker", "visual only", "none", "buses_per_hour"),
    "parking": ("curb marker", "visual only", "none", "spaces"),
    "road": ("proposed centreline", "visual only", "none", "lanes"),
    "housing": ("building marker", "visual only", "none", "homes"),
    "planting": ("tree marker", "visual only", "none", "trees"),
    "ev": ("charger marker", "visual only", "none", "ports"),
    "shift": ("parallel corridor", "reassign eligible trips", "mode use and travel time", "percent"),
}


@dataclass(frozen=True)
class Edit:
    kind: str
    target: str
    value: int
    points: tuple = ()

    def __post_init__(self):
        if self.kind not in EFFECTS or type(self.value) is not int or not 1 <= self.value <= 10000:
            raise ValueError("unknown edit or invalid quantity")
        if not isinstance(self.target, str) or not self.target.strip():
            raise ValueError("missing target")
        if self.kind in ("shift", "close_lane"):
            if self.points or self.target != (LANE if self.kind == "close_lane" else "arago"):
                raise ValueError("unreviewed target")
            if self.value > (1 if self.kind == "close_lane" else 100):
                raise ValueError("invalid model parameter")
        else:
            line = self.kind in ("road", "cycle_lane", "pedestrianize")
            if (len(self.points) != (2 if line else 1) or
                    any(len(p) != 2 or any(type(x) not in (int, float) or not math.isfinite(x)
                                          for x in p) for p in self.points)
                    or (line and self.points[0] == self.points[1])):
                raise ValueError("expected a point or nonzero segment")
        object.__setattr__(self, "points", tuple(tuple(p) for p in self.points))


@dataclass(frozen=True)
class Scenario:
    network: str
    edits: tuple = ()

    def __post_init__(self):
        object.__setattr__(self, "edits", tuple(self.edits))
        if len({(e.kind, e.target) for e in self.edits}) != len(self.edits):
            raise ValueError("conflicting edits")

    def apply(self, edit):
        return Scenario(self.network, self.edits + (edit,))

    def undo(self):
        if not self.edits:
            raise ValueError("at baseline")
        return Scenario(self.network, self.edits[:-1])

    def key(self):
        if not self.edits:
            return self.network
        return sha256(json.dumps(asdict(self), sort_keys=True, allow_nan=False).encode()).hexdigest()


def inspect(folder, scenario):
    """Preflight every reviewed route and class before starting any experiment."""
    import sumolib
    data = json.loads((folder/"network.json").read_bytes())
    path = folder/"eix.net.xml"
    if (digest(path) != scenario.network or data["network"] != scenario.network
            or data["source"] != json.loads((ROOT/"inputs/sources.json").read_bytes())[4]["checksum"]
            or data["routes"] != ROUTES):
        raise ValueError("network revision mismatch")
    net = sumolib.net.readNet(str(path))
    blocked = {e.target for e in scenario.edits if e.kind == "close_lane"}
    for kind, cls in CLASSES.items():
        for route in allowed(kind):
            edges = [net.getEdge(k) for k in ROUTES[route]]
            def usable(lane):
                return lane.getID() not in blocked and lane.allows(cls)
            reachable = {lane for lane in edges[0].getLanes() if usable(lane)}
            for a, b in zip(edges, edges[1:]):
                reachable = {c.getToLane() for c in a.getOutgoing().get(b, [])
                             if c.getFromLane() in reachable and usable(c.getToLane())}
                if not reachable:
                    raise ValueError(f"disconnected {route} for {kind}")
    shapes = {name: [p for key in ids for p in net.getEdge(key).getShape()]
              for name, ids in ROUTES.items()}
    gaps = [math.dist(shapes["arago"][i], shapes["cycle"][i]) for i in (0, -1)]
    if max(gaps) > 20:
        raise ValueError("cycling endpoint outside catchment")
    return shapes, gaps


def allocate(percent):
    """Pool five ledgers, round half up once and apportion by largest remainder."""
    if type(percent) is not int or not 0 <= percent <= 100:
        raise ValueError("percentage")
    pool, unmatched = {}, {}
    for seed in SEEDS:
        cars = [t for t in ledger(19, seed)["trips"] if t["kind"] == "car"]
        pool[seed] = [t["id"] for t in cars if t["route"] == "arago"]
        unmatched[seed] = [t["id"] for t in cars if t["route"] != "arago"]
    quotas = {s: len(ids)*percent for s, ids in pool.items()}
    count = {s: n//100 for s, n in quotas.items()}
    extra = (sum(quotas.values())+50)//100 - sum(count.values())
    for s in sorted(SEEDS, key=lambda s: (-(quotas[s] % 100), s))[:extra]:
        count[s] += 1
    return {s: dict(eligible=ids, unmatched=unmatched[s],
                    selected=sorted(ids, key=lambda k: sha256(f"{s}/{k}".encode()).digest())[:count[s]])
            for s, ids in pool.items()}

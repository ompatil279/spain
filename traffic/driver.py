"""Single-writer, fixed-step occupancy for an isolated interactive TraCI connection.

The caller owns the simulation clock for the entire lease. A fault requires
discarding that session, never silently resuming an unverified vehicle.
"""
import math
from threading import Lock
from weakref import WeakKeyDictionary
from simulation.frame import from_ue, sumo_xy, turn


_sessions = WeakKeyDictionary()
_guard = Lock()


class Driver:
    def __init__(self, connection, offset, *, interactive=False):
        self.api = connection
        self.offset = tuple(offset)
        self.interactive = interactive
        self.owner = None
        self.failed = False

    def acquire(self, vehicle, door_distance_m):
        if self.interactive is not True or self.owner is not None or self.failed:
            raise ValueError("No available interactive session")
        with _guard:
            if self.api in _sessions:
                raise ValueError("Connection already has a driver")
            tick = self._acquire(vehicle, door_distance_m)
            return tick

    def _acquire(self, vehicle, door_distance_m):
        api, sim = self.api.vehicle, self.api.simulation
        if not 0 <= door_distance_m <= 2 or vehicle not in api.getIDList():
            raise ValueError("Missing or distant vehicle")
        if abs(api.getSpeed(vehicle)) > .05 or api.getVehicleClass(vehicle) != 'passenger':
            raise ValueError("Requires a stationary passenger car")
        if not math.isclose(sim.getDeltaT(), .05):
            raise ValueError("20 Hz connection required")
        self.length = api.getLength(vehicle)
        self.tick = round(sim.getTime() * 20)
        self.position = api.getPosition(vehicle)
        self.yaw = api.getAngle(vehicle)
        self.speed = 0.
        _sessions[self.api] = vehicle
        self.owner = vehicle
        self.failed = True
        api.setSpeed(vehicle, 0.)
        self.failed = False
        return self.tick

    def _verify(self):
        if self.owner is None or self.failed:
            raise ValueError("No healthy driver lease")
        self.failed = True
        if (self.owner not in self.api.vehicle.getIDList() or
                abs(self.api.simulation.getTime()*20 - self.tick) > 1e-5):
            raise RuntimeError("Lost vehicle or concurrent simulation advance")
        self.failed = False

    def advance(self, tick, north_cm, east_cm, yaw, speed_mps):
        """Accept the Chaos chassis centre and clockwise yaw at the next 50 ms boundary."""
        self._verify()
        if type(tick) is not int or tick != self.tick + 1:
            raise ValueError("Out-of-order motion")
        if not 0 <= speed_mps <= 20 or not math.isfinite(yaw) or abs(turn(self.yaw, yaw)) > 10:
            raise ValueError("Outside pilot speed or steering envelope")
        east, north, _ = from_ue(north_cm, east_cm, 0)
        x, y = sumo_xy(east, north, self.offset, "EPSG:25831")
        angle = math.radians(yaw)
        front = x + .5*self.length*math.sin(angle), y + .5*self.length*math.cos(angle)
        step = .025*(self.speed+speed_mps)
        mid = math.radians(self.yaw + turn(self.yaw, yaw)/2)
        previous = math.radians(self.yaw)
        centre = (self.position[0] - .5*self.length*math.sin(previous),
                  self.position[1] - .5*self.length*math.cos(previous))
        expected = centre[0]+step*math.sin(mid), centre[1]+step*math.cos(mid)
        if abs(speed_mps-self.speed) > .6 or math.dist((x, y), expected) > .002 + step*.15:
            raise ValueError("Discontinuous chassis motion")
        api, sim, key = self.api.vehicle, self.api.simulation, self.owner
        self.failed = True
        api.setSpeed(key, speed_mps)
        api.moveToXY(key, api.getRoadID(key), api.getLaneIndex(key), *front,
                     angle=yaw % 360, keepRoute=1, matchThreshold=1.)
        self.api.simulationStep()
        if (key not in api.getIDList() or sim.getCollidingVehiclesNumber() or
                sim.getStartingTeleportNumber() or abs(sim.getTime()*20-tick) > 1e-5):
            raise RuntimeError("Vehicle lost, collision, teleport or clock drift")
        position = api.getPosition(key)
        if math.dist(position, front) > .25:
            raise RuntimeError("SUMO placement diverged")
        self.position, self.speed, self.yaw, self.tick = position, speed_mps, yaw, tick
        self.failed = False
        return position

    def release(self, clear_exit):
        self._verify()
        if clear_exit is not True or self.speed > .05 or abs(self.api.vehicle.getSpeed(self.owner)) > .05:
            raise ValueError("Stop and verify a clear walking capsule before release")
        self.failed = True
        with _guard:
            self.api.vehicle.setSpeed(self.owner, -1)
            del _sessions[self.api]
            self.owner = None
        self.failed = False

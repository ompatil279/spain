"""Offline one-second queue experiment. No controller or network I/O."""
from collections import deque
from dataclasses import dataclass
from hashlib import sha256
import json
from random import Random

GROUPS = ("motor", "cycle", "walk")
PHASES = ("motor", "amber_m", "red_m", "cycle", "amber_c", "red_c", "walk", "clear")
DURATION = (20, 3, 2, 20, 3, 2, 7, 25)
MINIMUM = 8
MAX_RED = 75
MAX_WAIT = 100
SERVICE = {0: 0, 3: 1, 6: 2}
FIXED = (16, 10)
HOLD, ADVANCE = 0, 1


@dataclass
class Guard:
    phase: int = 0
    age: int = 0

    def tick(self, request, priority, lost):
        """One second of service then at most one forward transition."""
        p = self.phase
        self.age += 1
        reason = None
        change = self.age == DURATION[p]
        if p in (0, 3):
            fallback = lost or type(request) is not int or request not in (HOLD, ADVANCE)
            if fallback:
                reason = "sensor_loss" if lost else "invalid"
                request = int(self.age >= FIXED[SERVICE[p]])
            if self.age < MINIMUM:
                if request == ADVANCE:
                    reason = reason or "minimum"
            elif change:
                if request == HOLD:
                    reason = reason or "red_bound"
            elif priority:
                change = p == 3
                if change != request:
                    reason = reason or "emergency"
            else:
                change = request == ADVANCE
        elif request != HOLD:
            reason = "protected_interval"
        if change:
            self.phase = (p + 1) % len(PHASES)
            self.age = 0
        return reason


def demand(seed, rates, seconds):
    rng = Random(seed)
    return [tuple(int(rng.random() < r) for r in rates) for _ in range(seconds)]


def baseline(name, obs):
    if name not in ("fixed", "responsive"):
        raise ValueError("unknown controller")
    p, age, *sizes = obs
    if p not in (0, 3):
        return HOLD
    k = SERVICE[p]
    if name == "fixed":
        return int(age + 1 >= FIXED[k])
    return int(age + 1 >= MINIMUM and
               (sizes[k] == 0 or max(sizes[1-k], sizes[2]) > sizes[k] + 3))


class Trial:
    def __init__(self, arrivals, outage=False):
        self.arrivals = arrivals
        self.outage = outage
        self.guard = Guard()
        self.queues = [deque() for _ in GROUPS]
        self.trace = []
        self.log = []
        self.waits = [[] for _ in GROUPS]
        self.sizes = []
        self.t = 0
        self.urgent = False
        self.priority_delays = []
        self.pending = []

    def observe(self):
        return (self.guard.phase, self.guard.age, *map(len, self.queues))

    def lost(self):
        return self.outage and 100 <= self.t < 200

    def step(self, action):
        t, p = self.t, self.guard.phase
        self.trace.append(p)
        for q, n in zip(self.queues, self.arrivals[t], strict=True):
            q.extend([t]*n)
        if t % 300 == 119:
            self.pending.append(t)
        self.urgent = bool(self.pending)
        if p == 0 and self.pending:
            self.priority_delays.append(t-self.pending.pop(0))
        elif p in SERVICE:
            k = SERVICE[p]
            q = self.queues[k]
            # Conservative aggregate discharge, with parallel pedestrian starts.
            for _ in range(min(len(q), (2, 1, 5)[k])):
                self.waits[k].append(t-q.popleft())
        reason = self.guard.tick(action, self.urgent, self.lost())
        if reason:
            self.log.append((t, PHASES[p], action, reason))
        sizes = list(map(len, self.queues))
        self.sizes.append(sizes)
        self.t += 1
        return -sum(sizes) / 30

    def result(self):
        violations = audit(self.trace)
        waits = [done + [self.t-t for t in q] for done, q in zip(self.waits, self.queues)]
        means = [sum(w)/max(1, len(w)) for w in waits]
        maxima = [max(w, default=0) for w in waits]
        for name, maximum in zip(GROUPS, maxima):
            if maximum > MAX_WAIT:
                violations.append(name+"_wait")
        if self.pending or max(self.priority_delays, default=0) > MAX_RED:
            violations.append("priority")
        worst = max(range(3), key=means.__getitem__)
        queues = sorted(map(sum, self.sizes))
        return dict(completed=list(map(len, self.waits)), unfinished=list(map(len, self.queues)),
                    mean_wait=means, max_wait=maxima, worst=GROUPS[worst],
                    disparity_s=max(means)-min(means), priority_s=self.priority_delays,
                    queue_p95=queues[(95*len(queues)-1)//100], violations=violations,
                    rejected=len(self.log), fallback=sum(1 for *_, r in self.log if r == "sensor_loss"),
                    phase_sha=sha256(bytes(self.trace)).hexdigest(),
                    demand_sha=sha256(json.dumps(self.arrivals).encode()).hexdigest())


def audit(trace):
    """Independent check, including the partial final interval."""
    p, age, red = 0, 0, [0]*3
    for t, current in enumerate(trace):
        if current != p:
            minimum = MINIMUM if p in (0, 3) else DURATION[p]
            if current != (p+1) % 8 or age < minimum:
                return [f"transition@{t}"]
            p, age = current, 0
        age += 1
        if age > DURATION[p]:
            return [f"duration@{t}"]
        red = [0 if SERVICE.get(p) == k else r+1 for k, r in enumerate(red)]
        if max(red) > MAX_RED:
            return [f"red@{t}"]
    return []


def run(arrivals, policy, outage=False):
    trial = Trial(arrivals, outage)
    for _ in arrivals:
        action = HOLD if trial.lost() else policy(trial.observe())
        trial.step(action)
    return trial

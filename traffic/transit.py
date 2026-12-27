"""Replay explicit passenger itineraries against fixed bus calls in service seconds."""
from collections import defaultdict
from dataclasses import dataclass
import heapq

from traffic.timetable import Call, Service, seconds


@dataclass(frozen=True)
class Leg:
    trip: str
    board: int
    exit: int
    walk_s: int = 0


@dataclass(frozen=True)
class Journey:
    ready: int
    legs: tuple[Leg, ...]


def replay(services, capacity, journeys, entrance_links=None):
    """Use exact trip and call indices. Failed riders terminate for later replanning."""
    entrance_links = entrance_links or {}
    waiting = defaultdict(list)
    for person, journey in journeys.items():
        if journey.ready < 0 or not journey.legs:
            raise ValueError("Invalid origin")
        previous = None
        for i, leg in enumerate(journey.legs):
            calls = services[leg.trip].calls
            if not 0 <= leg.board < leg.exit < len(calls) or leg.walk_s < 0:
                raise ValueError("Invalid leg")
            start, end = calls[leg.board], calls[leg.exit]
            if not start.pickup or not end.dropoff:
                raise ValueError("Restricted stop")
            if i and leg.walk_s < 1:
                raise ValueError("A transfer requires time to change vehicles")
            if previous is not None and previous != start.stop:
                required = entrance_links.get((previous, start.stop))
                if required is None or required <= 0 or leg.walk_s < required:
                    raise ValueError("Missing walking connection")
            previous = end.stop
            waiting[leg.trip, leg.board].append((person, i))

    queue, onboard, log = [], {k: {} for k in services}, []
    ready = {(p, 0): j.ready + j.legs[0].walk_s for p, j in journeys.items()}
    outcome = {}
    for trip, service in services.items():
        if type(capacity[trip]) is not int or capacity[trip] < 1:
            raise ValueError("Invalid capacity")
        heapq.heappush(queue, (service.calls[0].arrival, 0, trip, 0, None))

    while queue:
        now, phase, trip, idx, details = heapq.heappop(queue)
        calls = services[trip].calls
        call, riders = calls[idx], onboard[trip]
        if phase == 0:
            arrival = now
            leaving = sorted(p for p, (_, dest) in riders.items() if dest == idx)
            for person in leaving:
                i, _ = riders.pop(person)
                if i+1 == len(journeys[person].legs):
                    outcome[person] = 'arrived'
                else:
                    ready[person, i+1] = arrival + journeys[person].legs[i+1].walk_s
            cutoff = max(call.departure, arrival)
            heapq.heappush(queue, (cutoff, 1, trip, idx, (arrival, leaving)))
            continue

        arrival, leaving = details
        # Last boarding at the later of planned departure and actual arrival.
        entering, denied = [], []
        for person, i in sorted(waiting[trip, idx], key=lambda x: (ready.get(x, float('inf')), x)):
            if (person, i) not in ready or ready[person, i] > now:
                continue
            if len(riders) >= capacity[trip]:
                outcome[person] = 'full'
                denied.append(person)
                continue
            riders[person] = (i, journeys[person].legs[i].exit)
            entering.append(person)
        dwell = 3 + len(leaving) + 2*len(entering)
        departure = max(call.departure, arrival + dwell)
        for remaining, person in enumerate(reversed(entering), 1):
            departure = max(departure, ready[person, riders[person][0]] + 2*remaining)
        log.append(dict(trip=trip, stop=call.stop, planned=call.arrival, observed=None,
                        simulated=arrival, departure=departure, board=entering, exit=leaving,
                        denied=denied, load=len(riders)))
        if idx+1 < len(calls):
            travel = calls[idx+1].arrival - call.departure
            if travel < 0:
                raise ValueError("Negative travel time")
            heapq.heappush(queue, (departure + travel, 0, trip, idx+1, None))
    for person in journeys:
        outcome.setdefault(person, 'missed')
    if any(onboard.values()) or sum(len(e['board']) - len(e['exit']) for e in log):
        raise RuntimeError("Unreconciled riders")
    return dict(events=sorted(log, key=lambda e: (e["simulated"], e["trip"])), passengers=outcome)


def example():
    def line(a, b, start, finish):
        return Service("TEST", tuple(Call(stop, seconds(t), seconds(t), True, True)
                                     for stop, t in [(a, start), (b, finish)]), ())
    lines = {'a': line('A', 'B', '25:00:00', '25:10:00'),
             'b': line('Entrance', 'C', '25:11:00', '25:15:00')}
    first = Leg('a', 0, 1)
    people = {'early': Journey(89990, (first, Leg('b', 0, 1, 45))),
              'slow': Journey(89995, (first, Leg('b', 0, 1, 60))),
              'late': Journey(90001, (first,)), 'overflow': Journey(90000, (first,))}
    return {'source': 'Synthetic entrance transfer. No real route or observation.',
            **replay(lines, {'a': 2, 'b': 1}, people, {('B', 'Entrance'): 35})}


if __name__ == '__main__':
    import json
    print(json.dumps(example(), indent=2, sort_keys=True))

"""Deterministic driver handoff on a synthetic road. No Barcelona observation."""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from simulation.frame import ORIGIN
from traffic.driver import Driver


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Invalid transfer accepted")


def trial():
    import traci
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path/'n.xml').write_text('<nodes><node id="a" x="0" y="0"/><node id="b" x="300" y="0"/></nodes>')
        (path/'e.xml').write_text('<edges><edge id="road" from="a" to="b" numLanes="1" speed="12"/></edges>')
        run(['netconvert', '-n', 'n.xml', '-e', 'e.xml', '-o', 'net.xml'], cwd=tmp,
            check=True, capture_output=True)
        (path/'r.xml').write_text('<routes><vehicle id="ego" depart="0" departPos="20" departSpeed="0">'
                                  '<route edges="road"/></vehicle></routes>')
        traci.start(['sumo', '-n', str(path/'net.xml'), '-r', str(path/'r.xml'),
                     '--step-length', '0.05', '--no-step-log', '--seed', '279'])
        try:
            traci.simulationStep()
            offset = tuple(-v for v in ORIGIN)
            reject(Driver(traci, offset).acquire, 'ego', 1)
            driver = Driver(traci, offset, interactive=True)
            reject(driver.acquire, 'missing', 1)
            reject(driver.acquire, 'ego', 3)
            start = driver.acquire('ego', 1)
            reject(Driver(traci, offset, interactive=True).acquire, 'ego', 1)
            reject(driver.acquire, 'ego', 1)
            x, y = driver.position
            reject(driver.advance, start+2, 0, 0, 90, 0)
            reject(driver.advance, start+1, 0, 0, 90, 0)
            peak = 0.
            for i in range(1, 81):
                speed = min(i, 80-i, 20)*.1
                x += .025*(driver.speed+speed)
                actual = driver.advance(start+i, y*100, (x-driver.length/2)*100, 90, speed)
                peak = max(peak, abs(actual[0]-x))
                if i == 25:
                    reject(driver.release, True)
            reject(driver.release, False)
            driver.release(True)
            for _ in range(20):
                traci.simulationStep()
            resumed = traci.vehicle.getSpeed('ego')
            if resumed <= 0 or driver.owner is not None:
                raise AssertionError("AI failed to resume")
            reject(driver.acquire, 'ego', 1)
            return dict(source='synthetic single-lane SUMO trial', steps=80,
                        peak_longitudinal_error_m=round(peak, 6), resumed_speed_mps=round(resumed, 6))
        finally:
            traci.close()


if __name__ == '__main__':
    first = trial()
    if first != trial():
        raise RuntimeError("Non-repeatable driver trial")
    print(json.dumps(first, indent=2))

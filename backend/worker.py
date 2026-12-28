"""One SUMO process per worker. Only database-approved jobs can select an arm."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from backend.store import claim, connect, finish, LostLease, publish
from geospatial.integrity import digest, ROOT
from simulation.frame import from_sumo
from traffic.experiment import run


def work(folder):
    job = claim()
    if not job:
        return False
    try:
        settings = job['body']['settings']
        info = json.loads((folder/'network.json').read_bytes())
        if (info['network']!=job['body']['network'] or digest(folder/'eix.net.xml')!=info['network']
                or info['source']!=json.loads((ROOT/'inputs/sources.json').read_bytes())[4]['checksum']):
            raise ValueError('dataset mismatch')
        with TemporaryDirectory() as temp, connect() as db:
            def observe(tick, api, data, completed, queue):
                actors = {}
                for key in api.vehicle.getIDList():
                    e, n = from_sumo(*api.vehicle.getPosition(key), data['offset'], 'EPSG:25831')
                    actors[key] = dict(east_m=round(e, 3), north_m=round(n, 3),
                                       speed_mps=round(api.vehicle.getSpeed(key), 3),
                                       yaw=round(api.vehicle.getAngle(key), 2))
                signals = {k:api.trafficlight.getRedYellowGreenState(v['id'])
                           for k,v in data['signals'].items()}
                publish(db, job, dict(tick=tick, step_us=50000, actors=actors, signals=signals,
                                      weather=dict(preset=settings['weather'], source='authored'),
                                      metrics=dict(completed=completed, queue_m=queue)))
            result = run(folder, Path(temp), settings['seed'], settings['closed'], 'arm', observe)
        finish(job, result)
    except LostLease:
        pass
    except Exception:
        try:
            finish(job)
        except LostLease:
            pass
        print('Run failed', job['id'], flush=True)
    return True


if __name__ == '__main__':
    network = Path(os.getenv('NETWORK_DIR','/network'))
    while True:
        Path('/tmp/worker-heartbeat').touch()
        if not work(network):
            time.sleep(.5)

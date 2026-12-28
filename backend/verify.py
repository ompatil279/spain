"""Run the published pairs via HTTP contracts and a dedicated empty test database."""
import json
import os
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from backend.api import app
from backend.worker import work


def verify(folder):
    client = TestClient(app, headers={'Authorization':'Bearer '+os.environ['OPERATOR_TOKEN']})

    def create(kind, body):
        response = client.post('/v1/'+kind, json=body, headers={'Idempotency-Key':str(uuid4())})
        response.raise_for_status()
        return response.json()['id']

    source = json.loads(Path('docs/evidence/16-pairs.json').read_bytes())
    network = json.loads((folder/'network.json').read_bytes())['network']
    dataset = create('datasets', dict(name='eixample-16', network=network))
    pairs = []
    for pair in source['pairs']:
        ids = []
        for arm in ('baseline','closure'):
            expected = pair[arm]
            scenario = create('scenarios', dict(dataset=dataset, seed=expected['seed'], closed=expected['closed']))
            job = create('runs', dict(scenario=scenario))
            ids.append(job)
            if not work(folder):
                raise RuntimeError('empty queue')
            actual = client.get('/v1/runs/'+job).json()['body']['result']
            if actual != expected:
                raise RuntimeError((arm, actual, expected))
        result = client.get('/v1/comparisons/'+'/'.join(ids)).json()
        if result != pair['delta']:
            raise RuntimeError(result)
        pairs.append(ids)
        print(expected['seed'], result, flush=True)
    return pairs


if __name__=='__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1]))))

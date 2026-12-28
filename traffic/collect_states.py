"""Capture one official BCN snapshot without storing it in the source tree."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from geospatial.integrity import digest
from traffic.calibration import observations

URL = 'https://www.bcn.cat/transit/dades/dadestrams.dat'


def capture(folder, raw):
    if not raw or len(raw)>2_000_000:
        raise ValueError('invalid snapshot size')
    folder.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp)/'pending'
        path.write_bytes(raw)
        rows = observations([path])
        if not rows:
            raise ValueError('no valid states')
        stamp = max(t for t,_ in rows).strftime('%Y%m%dT%H%MZ')
        output = folder/f'{stamp}-{digest(path)}.dat'
        if not output.exists():
            path.replace(output)
        return output


if __name__=='__main__':
    import sys
    with urlopen(URL,timeout=15) as response:
        path = capture(Path(sys.argv[1]),response.read(2_000_001))
        print(datetime.now(timezone.utc).isoformat(), URL, path)

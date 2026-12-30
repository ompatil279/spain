"""Compare the C++ ownership log with the GIS trace and exercise disk eviction."""
import argparse
import hashlib
import json
from pathlib import Path

from districts.package import Package


def verify(folder, visits):
    meta = json.loads((folder/"review.json").read_bytes())
    city = Package.read(Path(__file__).with_name("gracia.json"))
    outward = [tuple(c) for c in meta["cells"]]
    if not outward or visits != outward + outward[-2::-1] or outward[-1] != city.target:
        raise ValueError("world ownership diverged")
    active, fingerprints = {}, {}
    peak = loads = 0
    for index, owner in enumerate(visits):
        if index and owner not in active:
            raise ValueError("cold handoff")
        window = {c for c in outward if max(abs(a-b) for a,b in zip(owner,c)) <= city.radius}
        for cell in sorted(window-active.keys()):
            raw = (folder/"{}_{}.json".format(*cell)).read_bytes()
            digest = hashlib.sha256(raw).digest()
            if digest != fingerprints.setdefault(cell,digest):
                raise ValueError("tile changed on return")
            tile = json.loads(raw)
            if set(tile) != set(city.layers) or not tile["links"]:
                raise ValueError("incomplete tile")
            active[cell] = tile
            loads += 1
        peak = max(peak,len(active))
        active = {c:active[c] for c in window}
    return dict(transitions=len(visits)-1, unique=len(fingerprints), loads=loads,
                reloads=loads-len(fingerprints), peak_tiles=peak)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("log",type=Path)
    args = parser.parse_args()
    cells = [tuple(map(int,line.split())) for line in args.log.read_text().splitlines()]
    print(verify(args.folder,cells))

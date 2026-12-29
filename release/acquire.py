"""Stage an authorized offline evidence cache. Never silently update survey inputs."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ("https://geoserveis.icgc.cat/servei/catalunya/orto-local/wms?SERVICE=WMS&VERSION=1.3.0"
         "&REQUEST=GetMap&CRS=EPSG:25831&BBOX=430274,4582619,430914,4583259&WIDTH=2560&HEIGHT=2560"
         "&LAYERS=ortofoto_color_2024&STYLES=&FORMAT=image/jpeg")
LIDAR = ("https://datacloud.icgc.cat/datacloud/lidar-territorial/laz_unzip/full10km4358/"
         "lidar-territorial-v3r1-full1km{}-2021-2023.laz")


def stage(cache, destination, download=False):
    pins = json.loads((ROOT/"release/inputs.json").read_bytes())
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        data = Path(tmp)/"inputs"
        for name, expected in pins.items():
            source = cache/name
            target = data/name
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_file() and not source.is_symlink():
                shutil.copyfile(source, target)
            elif download and name != "core.osm":
                url = LOCAL if name == "local2024.jpg" else (
                    json.loads((ROOT/"geospatial/inputs/orthophoto.json").read_bytes())["image_url"]
                    if name == "pilot.jpg" else LIDAR.format(target.stem))
                with urlopen(url, timeout=90) as stream, target.open("xb") as out:
                    shutil.copyfileobj(stream, out)
            else:
                raise FileNotFoundError(f"Original snapshot required for {name}")
            with target.open("rb") as f:
                if file_digest(f, "sha256").hexdigest() != expected:
                    raise ValueError("Unreviewed revision of "+name)
        data.rename(destination)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("cache", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--download-icgc", action="store_true")
    args = cli.parse_args()
    stage(args.cache, args.destination, args.download_icgc)

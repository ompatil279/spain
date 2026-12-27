"""Authored calibration geometry in UE centimetres. No inferred street elevations."""
from typing import NamedTuple

MAP = "/Game/UrbanX/Maps/Pilot"
LAYERS = ("Terrain", "Roads", "Buildings", "Debug")
CELL = 6400


class Item(NamedTuple):
    name: str
    kind: str
    layer: str
    xyz: tuple
    scale: tuple = (1, 1, 1)
    yaw: float = 0
    spatial: bool = False


def layout():
    yield Item("Explore", "PlayerStart", "", (-350, -250, 105), yaw=35)
    yield Item("Sun", "DirectionalLight", "", (0, 0, 800), yaw=40)
    yield Item("Sky", "SkyAtmosphere", "", (0, 0, 0))
    yield Item("Fill", "SkyLight", "", (0, 0, 500))
    for e in range(-3, 3):
        for n in range(-3, 3):
            xy = ((n + .5) * CELL, (e + .5) * CELL)
            tag = f"_E{e}_N{n}"
            # Keep all four origin tiles resident during initial streaming.
            near = e in (-1, 0) and n in (-1, 0)
            yield Item("Floor" + tag, "Cube", "Terrain", (*xy, -10),
                       (64, 64, .2), spatial=not near)
            for layer in ("Roads", "Buildings"):
                yield Item(layer + tag, "UrbanCell", layer, (*xy, 0), spatial=True)
    for sign in (-1, 1):
        edge = sign * (3 * CELL + 10)
        yield Item(f"EdgeX{sign}", "Cube", "Terrain", (edge, 0, 60), (.2, 384, 1.2))
        yield Item(f"EdgeY{sign}", "Cube", "Terrain", (0, edge, 60), (384, .2, 1.2))
    yield Item("Scale_1m", "Cube", "Debug", (0, 175, 50))
    yield Item("OSM_11142084213", "Cube", "Debug", (0, 0, 2), (.38, .38, .04))
    yield Item("North", "Cube", "Debug", (150, 0, 4), (2.5, .1, .04))
    for sign in (-1, 1):
        yield Item(f"Arrow{sign}", "Cube", "Debug", (245, sign*20, 4),
                   (.72, .1, .04), -sign*33.69)


def grey_layout():
    yield Item("Traffic", "UrbanTraffic", "", (0, 0, 0))
    yield Item("Daylight", "UrbanSky", "", (0, 0, 0))
    for item in layout():
        if item.kind == 'UrbanCell' or item.name.startswith('Floor'):
            x, y, _ = item.xyz
            near = abs(x) == 3200 and abs(y) == 3200
            yield Item(item.name, 'UrbanGreyTile', item.layer, (x, y, 0), spatial=not near)
        elif item.name.startswith('Edge'):
            yield item._replace(scale=(*item.scale[:2], 24))
        else:
            yield item

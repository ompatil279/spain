"""Barcelona v1. Grid north, horizontal CRS only. No invented elevation."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from pyproj import Transformer

FRAME = json.loads(Path(__file__).with_name("frame.json").read_text())
ORIGIN = FRAME["origin_en_m"]
MADRID = ZoneInfo("Europe/Madrid")
PROJECT = Transformer.from_crs(4326, FRAME["crs"], always_xy=True)
INVERSE = Transformer.from_crs(FRAME["crs"], 4326, always_xy=True)


def finite(*values):
    if any(isinstance(x, bool) or not math.isfinite(x) for x in values):
        raise ValueError("expected finite coordinates")


def local(lon, lat, up_m):
    finite(lon, lat, up_m)
    x, y = PROJECT.transform(lon, lat, errcheck=True)
    return x-ORIGIN[0], y-ORIGIN[1], up_m


def geographic(e, n, up):
    finite(e, n, up)
    return (*INVERSE.transform(e+ORIGIN[0], n+ORIGIN[1], errcheck=True), up)


def ue(e, n, up):
    finite(e, n, up)
    return n*100, e*100, up*100


def from_ue(x, y, z):
    finite(x, y, z)
    return y/100, x/100, z/100


def sumo_xy(e, n, offset, crs):
    finite(e, n, *offset)
    if len(offset) != 2 or crs != FRAME["crs"]:
        raise ValueError("require projected network in the pilot CRS and explicit netOffset")
    return e+ORIGIN[0]+offset[0], n+ORIGIN[1]+offset[1]


def from_sumo(x, y, offset, crs):
    finite(x, y)
    a, b = sumo_xy(0, 0, offset, crs)
    return x-a, y-b


def heading(de, dn):
    finite(de, dn)
    if de == dn == 0:
        raise ValueError("stationary direction undefined")
    return math.degrees(math.atan2(de, dn)) % 360


def turn(start, end):
    finite(start, end)
    return (end-start+180) % 360-180


def madrid_utc(wall, fold=None):
    if wall.tzinfo is not None or fold not in (None, 0, 1):
        raise ValueError("expected local wall time and optional fold")
    possibilities = {}
    for i in (0, 1):
        utc = wall.replace(tzinfo=MADRID, fold=i).astimezone(timezone.utc)
        back = utc.astimezone(MADRID)
        if back.replace(tzinfo=None) == wall and back.fold == i:
            possibilities[i] = utc
    if not possibilities:
        raise ValueError("nonexistent local time")
    if fold is None and len(possibilities) > 1:
        raise ValueError("ambiguous local time")
    if (fold or 0) not in possibilities:
        raise ValueError("invalid fold")
    return possibilities[fold or 0]


def instant(start_utc, tick, step_us):
    if type(tick) is not int or type(step_us) is not int or tick < 0 or step_us < 1:
        raise ValueError("invalid clock")
    if not start_utc.endswith("Z"):
        raise ValueError("expected UTC Z")
    return datetime.fromisoformat(start_utc) + timedelta(microseconds=tick*step_us)

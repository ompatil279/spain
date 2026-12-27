"""OSM 0.6 pilot import. Keep ordered source topology separate from clipped shapes."""
import xml.etree.ElementTree as ET

from shapely import get_parts, line_merge, union_all
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.validation import explain_validity

from simulation.frame import PROJECT


def rings(parts):
    if not parts:
        return []
    merged = list(get_parts(line_merge(MultiLineString(parts))))
    if not all(p.is_ring for p in merged):
        raise ValueError("unclosed or intersecting multipolygon chain")
    return [Polygon(p) for p in merged]


def assemble(outer, inner):
    shells, holes = rings(outer), rings(inner)
    if not shells or any(not x.is_valid for x in shells+holes):
        raise ValueError("missing or invalid outer")
    targets = [[] for _ in shells]
    for hole in holes:
        candidates = [i for i,s in enumerate(shells) if s.contains(hole)]
        if not candidates:
            raise ValueError("orphan courtyard")
        targets[min(candidates,key=lambda i:shells[i].area)].append(hole.exterior.coords)
    from shapely.geometry import MultiPolygon
    return MultiPolygon([Polygon(s.exterior, targets[i]) for i,s in enumerate(shells)])


def clip(geom, bounds):
    if not geom.is_valid:
        raise ValueError(explain_validity(geom))
    result = geom.intersection(bounds)
    dim = geom.geom_type.replace("Multi","")
    pieces = [x for x in get_parts(result) if x.geom_type == dim and not x.is_empty]
    if not pieces:
        return None
    return pieces[0] if len(pieces)==1 else union_all(pieces)


def read(path, bounds):
    root = ET.parse(path).getroot()
    if root.tag != "osm" or root.get("version") != "0.6":
        raise ValueError("OSM XML 0.6 required")
    raw, features, quarantine = {}, {}, []
    for kind in ("node","way","relation"):
        for obj in root.findall(kind):
            key = "osm:"+kind+":"+obj.attrib["id"]
            if key in raw:
                raise ValueError("duplicate "+key)
            tags = {t.attrib["k"]:t.attrib["v"] for t in obj.findall("tag")}
            row = raw[key] = {"tags":tags, "edited":obj.get("timestamp")}
            if kind == "node":
                try:
                    lon,lat = float(obj.attrib["lon"]),float(obj.attrib["lat"])
                    if not (-180<=lon<=180 and -90<=lat<=90):
                        raise ValueError("invalid coordinate")
                    row["en"] = PROJECT.transform(lon,lat,errcheck=True)
                except (KeyError,ValueError) as err:
                    quarantine.append({"id":key,"reason":str(err)})
            elif kind == "way":
                row["refs"] = ["osm:node:"+n.attrib["ref"] for n in obj.findall("nd")]
            else:
                row["members"] = [(f"osm:{m.attrib['type']}:{m.attrib['ref']}",m.get("role",""))
                                  for m in obj.findall("member")]
    if not raw:
        raise ValueError("empty extract")
    def coords(key):
        refs = raw[key]["refs"]
        if len(refs)<2:
            raise ValueError("insufficient vertices")
        return [raw[n]["en"] for n in refs]

    def emit(key, layer, geom):
        clipped = clip(geom,bounds)
        if clipped is not None:
            tags = raw[key]["tags"]
            features[key] = {"layer":layer, "tags":tags, "geometry":clipped,
                             "clipped":not bounds.covers(geom)}
            if layer == "links":
                features[key]["lane_count"] = tags.get("lanes")
                features[key]["routing_approved"] = False

    for key,row in raw.items():
        tags = row["tags"]
        building = "building" in tags or "building:part" in tags
        try:
            if "members" in row:
                missing = [ref for ref,_ in row["members"] if ref not in raw]
                if missing:
                    raise ValueError(f"incomplete relation: {len(missing)} missing, first {missing[0]}")
                if tags.get("type") == "multipolygon" and building:
                    outer,inner = [],[]
                    for ref,role in row["members"]:
                        if role not in ("outer","","inner") or "refs" not in raw[ref]:
                            raise ValueError("unsupported multipolygon member")
                        (inner if role=="inner" else outer).append(coords(ref))
                    emit(key,"buildings",assemble(outer,inner))
                elif tags.get("type") == "restriction":
                    roles = {role for _,role in row["members"]}
                    if not {"via","from","to"} <= roles:
                        raise ValueError("incomplete turn roles")
            elif "refs" in row:
                if building:
                    path_coords = coords(key)
                    if path_coords[0] != path_coords[-1] or len(path_coords)<4:
                        raise ValueError("unclosed building")
                    emit(key,"buildings",Polygon(path_coords))
                elif "highway" in tags:
                    emit(key,"links",LineString(coords(key)))
            elif "en" in row:
                if tags.get("natural")=="tree":
                    emit(key,"trees",Point(row["en"]))
                elif "highway" in tags or "barrier" in tags:
                    emit(key,"controls",Point(row["en"]))
        except (KeyError,ValueError) as exc:
            quarantine.append(dict(id=key,reason=str(exc)))
    return raw,features,quarantine

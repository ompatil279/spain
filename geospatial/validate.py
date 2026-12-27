"""Independent GDAL and pyproj audit. Run with a GIS Python installation."""
import json
from osgeo import ogr
from pyproj import Geod, Transformer
from geospatial.integrity import ROOT, verify


def check():
    verify()
    items = json.loads((ROOT / "pilot.geojson").read_text(encoding="utf8"))["features"]
    shapes = {f["id"]: ogr.CreateGeometryFromJson(json.dumps(f["geometry"])) for f in items}
    if not all(s.IsValid() for s in shapes.values()):
        raise ValueError("Invalid geometry")
    if not all(shapes["routing"].Contains(s) for k,s in shapes.items() if k != "routing"):
        raise ValueError("Outside routing envelope")
    cells = [shapes[f"B{i}"] for i in range(1,10)]
    for i, cell in enumerate(cells):
        for other in cells[:i]:
            if cell.Intersects(other) and not cell.Touches(other):
                raise ValueError("Overlapping blocks")
    project = Transformer.from_crs(4326, 25831, always_xy=True)
    for cell in cells:
        for x,y in cell.GetGeometryRef(0).GetPoints():
            e,n = project.transform(x,y)
            if not (430274 <= e <= 430914 and 4582619 <= n <= 4583259):
                raise ValueError("Block outside image")
    distance = Geod(ellps="WGS84").line_length(*zip(*shapes["walk"].GetPoints()))
    if abs(distance-300) > .05:
        raise ValueError(distance)
    print(f"{len(items)} valid geometries, 9 disjoint interiors within image, route {distance:.3f} m")


if __name__ == "__main__":
    check()

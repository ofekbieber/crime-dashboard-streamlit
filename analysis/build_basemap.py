"""
build_basemap.py — writes data/reference/basemap_israel.geojson, the background of the map in question 2.

Source: Natural Earth, 1:10m (public domain, https://www.naturalearthdata.com): Admin 0 – Countries
(ne_10m_admin_0_countries.geojson) and Lakes (ne_10m_lakes.geojson, for the Sea of Galilee and the Dead Sea), from
github.com/nvkelso/natural-earth-vector. Natural Earth draws the de facto
boundaries; the map uses them only as a geographic background.

The countries of the region are clipped to a box around Israel, their outlines thinned (a point is dropped when it is
closer than about 300 m to the previous one) and rounded to 4 decimals, so the file stays small and the app needs no
map service on the internet.

    python analysis/build_basemap.py path/to/ne_10m_admin_0_countries.geojson path/to/ne_10m_lakes.geojson
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "reference", "basemap_israel.geojson")
BOX = (29.5, 26.5, 40.5, 36.0)          # lon min, lat min, lon max, lat max: wider than any view of the map
FOCUS = {"ISR", "PSX"}                 # drawn as the land of the map (Israel, West Bank and Gaza)
NEIGHBOURS = {"EGY", "JOR", "LBN", "SYR", "SAU", "IRQ", "CYP", "CYN", "TUR"}
STEP = 0.003                           # degrees: thinning distance
LAKES = {"Sea of Galilee", "Dead Sea"}


def clip(ring, box):
    """Sutherland–Hodgman clip of a closed ring to an axis-aligned box."""
    x0, y0, x1, y1 = box
    edges = [(lambda p: p[0] >= x0, lambda a, b: _ix(a, b, x0)), (lambda p: p[0] <= x1, lambda a, b: _ix(a, b, x1)),
             (lambda p: p[1] >= y0, lambda a, b: _iy(a, b, y0)), (lambda p: p[1] <= y1, lambda a, b: _iy(a, b, y1))]
    pts = ring[:-1] if ring and ring[0] == ring[-1] else ring
    for inside, cut in edges:
        if not pts:
            break
        out = []
        for i, cur in enumerate(pts):
            prev = pts[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(cut(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cut(prev, cur))
        pts = out
    return pts + pts[:1] if len(pts) >= 3 else []


def _ix(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return [x, a[1] + t * (b[1] - a[1])]


def _iy(a, b, y):
    t = (y - a[1]) / (b[1] - a[1])
    return [a[0] + t * (b[0] - a[0]), y]


def thin(ring):
    out = [ring[0]]
    for p in ring[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= STEP:
            out.append(p)
    out.append(ring[-1])
    return [[round(x, 4), round(y, 4)] for x, y in out] if len(out) >= 4 else []


def main(src, lakes_src):
    with open(src, encoding="utf-8") as f:
        world = json.load(f)
    with open(lakes_src, encoding="utf-8") as f:
        lakes = json.load(f)
    feats = []
    for ft in world["features"]:
        code = ft["properties"].get("ADM0_A3")
        if code not in FOCUS | NEIGHBOURS:
            continue
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        kept = []
        for poly in polys:
            rings = [thin(r) for r in (clip(r, BOX) for r in poly) if r]
            rings = [r for r in rings if r]
            if rings:
                kept.append(rings)
        if kept:
            feats.append({"type": "Feature", "properties": {"code": code, "focus": code in FOCUS},
                          "geometry": {"type": "MultiPolygon", "coordinates": kept}})
    for ft in lakes["features"]:
        name = ft["properties"].get("name")
        if name not in LAKES:
            continue
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        kept = [[r for r in (thin(r) for r in poly) if r] for poly in polys]
        feats.append({"type": "Feature", "properties": {"code": "LAKE", "name": name, "lake": True},
                      "geometry": {"type": "MultiPolygon", "coordinates": [p for p in kept if p]}})
    out = {"type": "FeatureCollection", "box": BOX,
           "source": "Natural Earth 1:10m, Admin 0 - Countries and Lakes (public domain), clipped and thinned by analysis/build_basemap.py",
           "features": feats}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"{OUT}: {len(feats)} shapes (countries and lakes), {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

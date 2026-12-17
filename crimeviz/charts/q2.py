"""Figures for research question 2, as Plotly figure dictionaries. The map draws a background stored in the
project (Natural Earth, public domain) under OpenStreetMap's street map; the points never depend on either."""
from __future__ import annotations

import os

import numpy as np

from .. import theme as T

MAP_STYLE = "white-bg"   # a style with no tiles and no fonts to load
# A street map with the localities and their names (in Hebrew in Israel) on top of the drawn background, a little
# transparent so the coloured points stay in front: OpenStreetMap's standard tiles, loaded by the viewer's browser.
# Where they do not load (no internet, a blocked server), the drawn background below shows instead.
# CRIMEVIZ_MAP_TILES: another tile URL template, or "off" for the drawn background alone.
MAP_TILES = os.environ.get("CRIMEVIZ_MAP_TILES", "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
MAP_TILES_ATTRIBUTION = "© OpenStreetMap contributors"
QUARTILE_NAMES = ["רביעון 1 (הנמוך)", "רביעון 2", "רביעון 3", "רביעון 4 (הגבוה)"]   # legend and tooltip


def map_layers(basemap):
    """Background layers from the basemap file: sea, neighbouring countries, Israel with the West Bank and Gaza, the
    Sea of Galilee and the Dead Sea, borders."""
    if not basemap:
        return []
    x0, y0, x1, y1 = basemap["box"]
    sea = {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}}
    fc = lambda feats: {"type": "FeatureCollection", "features": feats}
    lakes = [f for f in basemap["features"] if f["properties"].get("lake")]
    land = [f for f in basemap["features"] if not f["properties"].get("lake")]
    focus = [f for f in land if f["properties"].get("focus")]
    others = [f for f in land if not f["properties"].get("focus")]
    return [{"sourcetype": "geojson", "source": fc([sea]), "type": "fill", "color": T.MAP_SEA, "below": "traces"},
            {"sourcetype": "geojson", "source": fc(others), "type": "fill", "color": T.MAP_NEIGHBOUR, "below": "traces"},
            {"sourcetype": "geojson", "source": fc(focus), "type": "fill", "color": T.MAP_LAND, "below": "traces"},
            {"sourcetype": "geojson", "source": fc(lakes), "type": "fill", "color": T.MAP_SEA, "below": "traces"},
            {"sourcetype": "geojson", "source": fc(land), "type": "line", "color": T.MAP_BORDER,
             "line": {"width": 0.8}, "below": "traces"}] + tile_layers()


def tile_layers():
    if not MAP_TILES or MAP_TILES.lower() == "off":
        return []
    return [{"sourcetype": "raster", "source": [MAP_TILES], "below": "traces", "opacity": 0.8, "sourceattribution": MAP_TILES_ATTRIBUTION}]

def map_figure(df, color_by, highlight=(), labels=None, basemap=None):
    """Authorities on the map, coloured by quartile (column q, 0-3) or cluster (column cluster); size grows with the
    square root of the population. highlight: names found by the search, drawn with a dark halo."""
    traces = []
    size = lambda pop: (6 + 26 * np.sqrt(np.sqrt(pop) / np.sqrt(df["population"].max()))).round(1).tolist()

    def hover(g):
        group = (lambda r: (labels or {}).get(int(r["cluster"]), f"אשכול {int(r['cluster'])}") if r.get("cluster") == r.get("cluster") else "") \
            if color_by == "cluster" else (lambda r: QUARTILE_NAMES[int(r["q"])])
        density = lambda r: "צפיפות: אין נתון" if r["density"] != r["density"] else f"{r['density']:,.0f} תושבים לקמ״ר"
        return ([[r["name"], group(r), r["rate"], f"{int(r['population']):,}", density(r)] for _, r in g.iterrows()],
                "<b>%{customdata[0]}</b> · %{customdata[1]}<br>שיעור: %{customdata[2]:.1f} רשומות לכל 1,000 תושבים בשנה"
                "<br>%{customdata[3]} תושבים · %{customdata[4]}<extra></extra>")
    # halo under the authorities found by the search (scattermap has no marker outline)
    hl = df[df["name"].isin(highlight)]
    if len(hl):
        traces.append({"type": "scattermap", "lat": hl["lat"].tolist(), "lon": hl["lon"].tolist(), "mode": "markers", "name": "תוצאות החיפוש",
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": "#1d3557", "opacity": 0.9}, "hoverinfo": "skip", "showlegend": True})
    if color_by == "quartile":
        for q in range(4):
            g = df[df["q"] == q]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers", "name": QUARTILE_NAMES[q],
                           "marker": {"size": size(g["population"]), "color": T.QUARTILE[q], "opacity": 0.88}, "customdata": cd, "hovertemplate": ht})
    else:
        for c in sorted(df["cluster"].dropna().unique()):
            g = df[df["cluster"] == c]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers",
                           "name": (labels or {}).get(int(c), f"אשכול {int(c)}"),
                           "marker": {"size": size(g["population"]), "color": T.cluster_color(c), "opacity": 0.88}, "customdata": cd, "hovertemplate": ht})
    lay = T.base_layout(640, margin={"l": 0, "r": 0, "t": 8, "b": 0},
                        map={"style": MAP_STYLE, "layers": map_layers(basemap), "center": {"lat": 31.45, "lon": 35.0}, "zoom": 6.3},
                        legend={"orientation": "v", "yanchor": "top", "y": 0.98, "xanchor": "right", "x": 0.99, "bgcolor": "rgba(255,255,255,0.85)",
                                "bordercolor": T.LINE, "borderwidth": 1, "font": {"size": 12}})
    lay.pop("xaxis"), lay.pop("yaxis")
    return {"data": traces, "layout": lay}

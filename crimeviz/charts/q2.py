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

SEARCH_HALO = "#1d3557"   # the authorities found by the search, the same on the map and on both cluster charts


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
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": SEARCH_HALO, "opacity": 0.9}, "hoverinfo": "skip", "showlegend": True})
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


def pca_scatter(points, labels_by_key, names, var, axis_words, cluster_names, outliers=(), color=T.cluster_color, highlight=()):
    """The clusters in two dimensions (PCA): one point per authority, coloured by its cluster (color: cluster ->
    colour); a ring marks the authorities flagged as outliers. points: key -> [pc1, pc2]; cluster_names: cluster -> legend name.
    highlight: names found by the search, drawn with the same dark halo as on the map (linked views)."""
    traces = []
    keys = [k for k in points if k in labels_by_key]
    found = [k for k in keys if names.get(k, k) in set(highlight)]
    if found:   # first, so the halo lies under the point
        traces.append({"type": "scatter", "mode": "markers+text", "x": [points[k][0] for k in found], "y": [points[k][1] for k in found],
                       "name": "תוצאות החיפוש", "text": [f"<b>{names.get(k, k)}</b>" for k in found], "textposition": "bottom center",
                       "textfont": {"size": 12, "color": SEARCH_HALO}, "marker": {"size": 18, "color": SEARCH_HALO, "opacity": 0.9}, "hoverinfo": "skip"})
    for c in sorted({labels_by_key[k] for k in keys}):
        ks = [k for k in keys if labels_by_key[k] == c]
        traces.append({"type": "scatter", "mode": "markers", "x": [points[k][0] for k in ks], "y": [points[k][1] for k in ks],
                       "name": cluster_names[c], "text": [names.get(k, k) for k in ks],
                       "marker": {"size": 8, "color": color(c), "opacity": 0.85, "line": {"color": T.SURFACE, "width": 1}},
                       "hovertemplate": "<b>%{text}</b><br>" + cluster_names[c] + "<br>רכיב 1: %{x:.2f} · רכיב 2: %{y:.2f}<extra></extra>"})
    out = [k for k in keys if k in outliers]
    if out:
        traces.append({"type": "scatter", "mode": "markers+text", "x": [points[k][0] for k in out], "y": [points[k][1] for k in out],
                       "name": "רשות חריגה", "text": [names.get(k, k) for k in out], "textposition": "top center", "textfont": {"size": 11, "color": T.INK},
                       "marker": {"size": 16, "color": "rgba(0,0,0,0)", "line": {"color": T.INK, "width": 2}}, "hoverinfo": "skip"})
    # two-line axis titles, so they fit a phone screen
    lay = T.base_layout(440, xaxis=T.axis(f"רכיב 1 ({var[0] * 100:.0f}% מהשונות)<br>{axis_words[0]}", zeroline=True, zerolinecolor=T.AXIS),
                        yaxis=T.axis(f"רכיב 2 ({var[1] * 100:.0f}% מהשונות)<br>{axis_words[1]}", zeroline=True, zerolinecolor=T.AXIS))
    lay["margin"] = dict(lay["margin"], l=max(lay["margin"].get("l", 0), 72), b=max(lay["margin"].get("b", 0), 72))
    return {"data": traces, "layout": lay}

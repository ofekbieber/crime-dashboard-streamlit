"""
charts/q2.py — the figures of research question 2, as Plotly figure dictionaries.
The map uses Plotly's MapLibre map (trace type "scattermap"). Background, bottom to top: a drawing from data inside
the project (sea; Israel, the West Bank and Gaza; the neighbouring countries; the Sea of Galilee and the Dead Sea;
borders — Natural Earth, public domain, data/reference/basemap_israel.geojson, built by analysis/build_basemap.py),
then OpenStreetMap's street map with the localities, slightly transparent. If the street map cannot load, the drawing
still shows, and the points never depend on either.
"""
from __future__ import annotations

import math
import os

import numpy as np

from .. import theme as T
from ..metrics import poisson_ci
from .q1 import rgba

MAP_STYLE = "white-bg"   # a style with no tiles and no fonts to load
# A street map with the localities and their names (in Hebrew in Israel) on top of the drawn background, a little
# transparent so the coloured points stay in front: OpenStreetMap's standard tiles, loaded by the viewer's browser.
# Where they do not load (no internet, a blocked server), the drawn background below shows instead.
# CRIMEVIZ_MAP_TILES: another tile URL template, or "off" for the drawn background alone.
MAP_TILES = os.environ.get("CRIMEVIZ_MAP_TILES", "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
MAP_TILES_ATTRIBUTION = "© OpenStreetMap contributors"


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

GROUP_COLORS = {"low": "#0068c9", "mid": "#83c9ff", "high": "#ff2b2b"}   # part 2's colours for the density groups


def map_figure(df, color_by, k=None, highlight=(), hidden_groups=(), labels=None, basemap=None):
    """Authorities on the map. color_by 'quartile' (column q, 0-3) or 'cluster' (column cluster). Size grows with
    the square root of the population. highlight: names found by the search. Flagged (unusual) authorities are drawn
    like every other member of their cluster (8.12, at the user's request: the ring drew too much attention); the page
    explains them in words, and the search, the hover text and the table still find them."""
    traces = []
    size = lambda pop: (6 + 26 * np.sqrt(np.sqrt(pop) / np.sqrt(df["population"].max()))).round(1).tolist()

    def hover(g):
        ci = [poisson_ci(int(n)) for n in g["total"]]
        kk = 1000 / (g["population"] * 3)
        # title, main value, details (9.12): name and type of authority, CBS district, the rate with its interval,
        # records and population, density, and the cluster or quarter the colour shows
        qnames = ["רביעון השיעור הנמוך", "רביעון שיעור 2", "רביעון שיעור 3", "רביעון השיעור הגבוה"]
        group = (lambda r: (labels or {}).get(int(r["cluster"]), f"אשכול {int(r['cluster'])}") if r.get("cluster") == r.get("cluster") else "") \
            if color_by == "cluster" else (lambda r: qnames[int(r["q"])])
        return ([[r["name"], r["status"], f"{int(r['population']):,}", r["rate"], f"{int(r['total']):,}", lo * k_, hi * k_,
                  "אין נתון" if r["density"] != r["density"] else f"{r['density']:,.0f} תושבים לקמ״ר",
                  r["district"] if isinstance(r.get("district"), str) else "—", group(r)]
                 for (_, r), (lo, hi), k_ in zip(g.iterrows(), ci, kk)],
                "<b>%{customdata[0]}</b> · %{customdata[1]}<br>מחוז %{customdata[8]} · %{customdata[9]}"
                "<br>שיעור: %{customdata[3]:.1f} רשומות לכל 1,000 תושבים בשנה"
                "<br>טווח 95%: %{customdata[5]:.1f}–%{customdata[6]:.1f}"
                "<br>%{customdata[4]} רשומות ב-2022–2024 · %{customdata[2]} תושבים<br>צפיפות: %{customdata[7]}<extra></extra>")
    # halo under the authorities found by the search (scattermap has no marker outline)
    hl = df[df["name"].isin(highlight)]
    if len(hl):
        traces.append({"type": "scattermap", "lat": hl["lat"].tolist(), "lon": hl["lon"].tolist(), "mode": "markers", "name": "תוצאות החיפוש",
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": "#1d3557", "opacity": 0.9}, "hoverinfo": "skip", "showlegend": True})
    if color_by == "quartile":
        names = ["רביעון 1 (הנמוך)", "רביעון 2", "רביעון 3", "רביעון 4 (הגבוה)"]
        for q in range(4):
            g = df[df["q"] == q]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers", "name": names[q],
                           "marker": {"size": size(g["population"]), "color": T.QUARTILE[q], "opacity": 0.88}, "customdata": cd, "hovertemplate": ht,
                           "visible": "legendonly" if f"q{q}" in hidden_groups else True})
    else:
        for c in sorted(df["cluster"].dropna().unique()):
            g = df[df["cluster"] == c]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers",
                           "name": (labels or {}).get(int(c), f"אשכול {int(c)}"),
                           "marker": {"size": size(g["population"]), "color": T.cluster_color(c), "opacity": 0.88}, "customdata": cd, "hovertemplate": ht,
                           "visible": "legendonly" if f"c{int(c)}" in hidden_groups else True})
    lay = T.base_layout(640, margin={"l": 0, "r": 0, "t": 8, "b": 0},
                        map={"style": MAP_STYLE, "layers": map_layers(basemap), "center": {"lat": 31.45, "lon": 35.0}, "zoom": 6.3},
                        legend={"orientation": "v", "yanchor": "top", "y": 0.98, "xanchor": "right", "x": 0.99, "bgcolor": "rgba(255,255,255,0.85)",
                                "bordercolor": T.LINE, "borderwidth": 1, "font": {"size": 12}})
    lay.pop("xaxis"), lay.pop("yaxis")
    return {"data": traces, "layout": lay}


def pca_scatter(points, labels_by_key, names, var, axis_words, color_title, outliers=(), cluster_names=None):
    """Two-dimensional PCA view of the clusters. points: key -> [pc1, pc2]."""
    traces = []
    keys = list(points)
    for c in sorted({labels_by_key[k] for k in keys if k in labels_by_key}):
        ks = [k for k in keys if labels_by_key.get(k) == c]
        traces.append({"type": "scatter", "mode": "markers", "x": [points[k][0] for k in ks], "y": [points[k][1] for k in ks],
                       "name": (cluster_names or {}).get(c, f"{color_title} {c}"), "text": [names.get(k, k) for k in ks],
                       "marker": {"size": 8, "color": T.cluster_color(c), "opacity": 0.85, "line": {"color": T.SURFACE, "width": 1}},
                       "hovertemplate": "<b>%{text}</b><br>" + (cluster_names or {}).get(c, f"{color_title} {c}") + "<br>רכיב 1: %{x:.2f} · רכיב 2: %{y:.2f}<extra></extra>"})
    out = [k for k in keys if k in outliers]
    if out:
        traces.append({"type": "scatter", "mode": "markers+text", "x": [points[k][0] for k in out], "y": [points[k][1] for k in out],
                       "name": "רשות חריגה", "text": [names.get(k, k) for k in out], "textposition": "top center", "textfont": {"size": 11, "color": T.INK},
                       "marker": {"size": 16, "color": "rgba(0,0,0,0)", "line": {"color": T.OUTLIER, "width": 2}}, "hoverinfo": "skip"})
    lay = T.base_layout(420, xaxis=T.axis(f"רכיב 1 ({var[0] * 100:.0f}% מהשונות): {axis_words[0]}", zeroline=True, zerolinecolor=T.AXIS),
                        yaxis=T.axis(f"רכיב 2 ({var[1] * 100:.0f}% מהשונות): {axis_words[1]}", zeroline=True, zerolinecolor=T.AXIS))
    return {"data": traces, "layout": lay}


def crosstab_heatmap(ct):
    """Crime cluster (rows) x socio-economic cluster (columns): colour = % of the row, text = % and count."""
    counts, pct = ct["counts"], ct["row_pct"]
    rows = [f"אשכול פשיעה {r} (n={int(counts.loc[r].sum())})" for r in counts.index]
    cols = [f"אשכול חב״כ {c} (n={int(counts[c].sum())})" for c in counts.columns]
    text = [[f"{pct.iloc[i, j]:.0f}%<br>({int(counts.iloc[i, j])})" for j in range(counts.shape[1])] for i in range(counts.shape[0])]
    trace = {"type": "heatmap", "z": pct.values.round(1).tolist(), "x": cols, "y": rows, "zmin": 0, "zmax": 100,
             "colorscale": T.seq_scale(T.HEAT), "text": text, "texttemplate": "%{text}", "textfont": {"size": 13},
             "xgap": 3, "ygap": 3, "colorbar": {"title": {"text": "% מהשורה"}, "thickness": 12, "ticksuffix": "%"},
             "customdata": [[[r, c, int(counts.iloc[i, j])] for j, c in enumerate(counts.columns)] for i, r in enumerate(counts.index)],
             "hovertemplate": "<b>אשכול פשיעה %{customdata[0]} · אשכול חברתי־כלכלי %{customdata[1]}</b>"
                              "<br>%{z:.1f}% מהרשויות באשכול הפשיעה<br>%{customdata[2]} רשויות<extra></extra>"}
    lay = T.base_layout(80 + 70 * len(rows), xaxis=T.axis("אשכול חברתי־כלכלי (הלמ״ס 2023)", side="bottom", gridcolor="rgba(0,0,0,0)"),
                        yaxis=T.axis("אשכול הרכב פשיעה", autorange="reversed", gridcolor="rgba(0,0,0,0)"))
    return {"data": [trace], "layout": lay}

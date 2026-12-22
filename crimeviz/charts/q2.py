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
MAP_HEIGHT = 720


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
    square root of the population. highlight: names selected (search, or clicked), drawn with a dark halo;
    while any of them is on the map, all the other authorities fade."""
    traces = []
    size = lambda pop: (6 + 26 * np.sqrt(np.sqrt(pop) / np.sqrt(df["population"].max()))).round(1).tolist()

    def hover(g):
        group = (lambda r: (labels or {}).get(int(r["cluster"]), f"אשכול פשיעה {int(r['cluster'])}") if r.get("cluster") == r.get("cluster") else "") \
            if color_by == "cluster" else (lambda r: QUARTILE_NAMES[int(r["q"])])
        return ([[r["name"], group(r), r["rate"], f"{int(r['population']):,}"] for _, r in g.iterrows()],
                "<b>%{customdata[0]}</b> · %{customdata[1]}<br>שיעור: %{customdata[2]:.1f} רשומות לכל 1,000 תושבים בשנה"
                "<br>%{customdata[3]} תושבים<extra></extra>")
    # halo under the authorities found by the search (scattermap has no marker outline)
    hl = df[df["name"].isin(highlight)]
    if len(hl):
        traces.append({"type": "scattermap", "lat": hl["lat"].tolist(), "lon": hl["lon"].tolist(), "mode": "markers", "name": "רשויות שנבחרו",
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": "#1d3557", "opacity": 0.9},
                       "customdata": [[n] for n in hl["name"]], "hoverinfo": "skip", "showlegend": True})
    opacity = lambda g: 0.88 if not len(hl) else [1 if n in set(hl["name"]) else 0.2 for n in g["name"]]
    if color_by == "quartile":
        for q in range(4):
            g = df[df["q"] == q]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers", "name": QUARTILE_NAMES[q],
                           "marker": {"size": size(g["population"]), "color": T.QUARTILE[q], "opacity": opacity(g)}, "customdata": cd, "hovertemplate": ht})
    else:
        for c in sorted(df["cluster"].dropna().unique()):
            g = df[df["cluster"] == c]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers",
                           "name": (labels or {}).get(int(c), f"אשכול פשיעה {int(c)}"),
                           "marker": {"size": size(g["population"]), "color": T.cluster_color(c), "opacity": opacity(g)}, "customdata": cd, "hovertemplate": ht})
    # framed on Israel, from Metula to Eilat, tall and narrow (two maps side by side); the legend over the sea
    lay = T.base_layout(MAP_HEIGHT, margin={"l": 0, "r": 0, "t": 8, "b": 0},
                        map={"style": MAP_STYLE, "layers": map_layers(basemap), "center": {"lat": 31.42, "lon": 34.95}, "zoom": 6.7},
                        legend={"orientation": "v", "yanchor": "top", "y": 0.99, "xanchor": "left", "x": 0.01, "bgcolor": "rgba(255,255,255,0.85)",
                                "bordercolor": T.LINE, "borderwidth": 1, "font": {"size": 12}})
    lay.pop("xaxis"), lay.pop("yaxis")
    lay["clickmode"] = "event"          # the page marks the clicked authority (ui.name_clicks), not Plotly
    return {"data": traces, "layout": lay}


def pca_scatter(points, labels_by_key, names, var, axis_words, cluster_names, outliers=(), color=T.cluster_color, highlight=()):
    """The clusters in two dimensions (PCA): one point per authority, coloured by its cluster (color: cluster ->
    colour); a ring marks the authorities flagged as outliers. points: key -> [pc1, pc2]; cluster_names: cluster -> legend name.
    highlight: keys selected in a linked chart; the others fade and the selected get a dark ring."""
    traces = []
    keys = [k for k in points if k in labels_by_key]
    hl = set(highlight)
    for c in sorted({labels_by_key[k] for k in keys}):
        ks = [k for k in keys if labels_by_key[k] == c]
        op = [0.85 if not hl or k in hl else 0.18 for k in ks]
        traces.append({"type": "scatter", "mode": "markers", "x": [points[k][0] for k in ks], "y": [points[k][1] for k in ks],
                       "name": cluster_names[c], "text": [names.get(k, k) for k in ks], "customdata": [[names.get(k, k)] for k in ks],
                       "marker": {"size": 8, "color": color(c), "opacity": op, "line": {"color": T.SURFACE, "width": 1}},
                       "hovertemplate": "<b>%{text}</b><br>" + cluster_names[c] + "<br>רכיב 1: %{x:.2f} · רכיב 2: %{y:.2f}<extra></extra>"})
    sel = [k for k in keys if k in hl]
    if sel:
        traces.append({"type": "scatter", "mode": "markers+text" if len(sel) <= 12 else "markers", "x": [points[k][0] for k in sel],
                       "y": [points[k][1] for k in sel], "name": "רשויות שנבחרו", "text": [f"<b>{names.get(k, k)}</b>" for k in sel],
                       "customdata": [[names.get(k, k)] for k in sel], "textposition": "bottom center", "textfont": {"size": 15, "color": T.INK},
                       "marker": {"size": 15, "symbol": "diamond-open", "color": "#1d3557", "line": {"width": 2.5}}, "hoverinfo": "skip"})
    out = [k for k in keys if k in outliers]
    if out:
        traces.append({"type": "scatter", "mode": "markers+text", "x": [points[k][0] for k in out], "y": [points[k][1] for k in out],
                       "name": "רשות חריגה", "text": [f"<b>{names.get(k, k)}</b>" for k in out], "textposition": "top center", "textfont": {"size": 15, "color": T.INK},
                       "marker": {"size": 16, "color": "rgba(0,0,0,0)", "line": {"color": T.INK, "width": 2}}, "hoverinfo": "skip"})
    # two-line axis titles, so they fit a phone screen
    # with more than three clusters the legend takes more lines: the chart grows, so the points keep their room
    lay = T.base_layout(440 + 24 * max(0, len({labels_by_key[k] for k in keys}) - 3), xaxis=T.axis(f"רכיב 1 ({var[0] * 100:.0f}% מהשונות)<br>{axis_words[0]}", zeroline=True, zerolinecolor=T.AXIS),
                        yaxis=T.axis(f"רכיב 2 ({var[1] * 100:.0f}% מהשונות)<br>{axis_words[1]}", zeroline=True, zerolinecolor=T.AXIS))
    lay["margin"] = dict(lay["margin"], l=max(lay["margin"].get("l", 0), 72), b=max(lay["margin"].get("b", 0), 72))
    for a in ("xaxis", "yaxis"):
        lay[a]["title"]["font"], lay[a]["tickfont"] = {"size": 14.5, "color": T.INK}, {"size": 13, "color": T.INK2}
    lay["legend"] = dict(lay["legend"], font={"size": 14.5, "color": T.INK})
    lay["dragmode"] = "select"          # dragging a rectangle selects authorities (linked to the map and the other chart)
    return {"data": traces, "layout": lay}


def crosstab_heatmap(ct, group_name):
    """Crime cluster (rows) x socio-economic group (columns): colour = % of the row, text = % and count.
    group_name: socio-economic group number -> its letter (א, ב, ג...), as in the cluster chart above it."""
    counts, pct = ct["counts"], ct["row_pct"]
    rows = [f"אשכול פשיעה {r} (n={int(counts.loc[r].sum())})" for r in counts.index]
    cols = [f"קבוצה {group_name(c)} (n={int(counts[c].sum())})" for c in counts.columns]
    text = [[f"<b>{pct.iloc[i, j]:.0f}%</b><br>({int(counts.iloc[i, j])})" for j in range(counts.shape[1])] for i in range(counts.shape[0])]
    trace = {"type": "heatmap", "z": pct.values.round(1).tolist(), "x": cols, "y": rows, "zmin": 0, "zmax": 100,
             "colorscale": T.seq_scale(T.HEAT), "text": text, "texttemplate": "%{text}", "textfont": {"size": 18},
             "xgap": 3, "ygap": 3, "colorbar": {"title": {"text": "% מהשורה"}, "thickness": 12, "ticksuffix": "%"},
             "customdata": [[[r, group_name(c), int(counts.iloc[i, j])] for j, c in enumerate(counts.columns)] for i, r in enumerate(counts.index)],
             "hovertemplate": "<b>אשכול פשיעה %{customdata[0]} · קבוצה חברתית־כלכלית %{customdata[1]}</b>"
                              "<br>%{z:.1f}% מהרשויות באשכול<br>%{customdata[2]} רשויות<extra></extra>"}
    lay = T.base_layout(90 + 80 * len(rows), xaxis=T.axis("קבוצה חברתית־כלכלית (הלמ״ס 2023)", side="bottom", gridcolor="rgba(0,0,0,0)"),
                        yaxis=T.axis("אשכול הרכב העבירות", autorange="reversed", gridcolor="rgba(0,0,0,0)"))
    for a in ("xaxis", "yaxis"):
        lay[a]["title"]["font"], lay[a]["tickfont"] = {"size": 15, "color": T.INK}, {"size": 15, "color": T.INK}
    return {"data": [trace], "layout": lay}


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
    square root of the population. highlight: names selected (search, or chosen in any linked chart), drawn with a dark halo."""
    traces = []
    size = lambda pop: (6 + 26 * np.sqrt(np.sqrt(pop) / np.sqrt(df["population"].max()))).round(1).tolist()

    def hover(g):
        group = (lambda r: (labels or {}).get(int(r["cluster"]), f"אשכול פשיעה {int(r['cluster'])}") if r.get("cluster") == r.get("cluster") else "") \
            if color_by == "cluster" else (lambda r: QUARTILE_NAMES[int(r["q"])])
        density = lambda r: "צפיפות: אין נתון" if r["density"] != r["density"] else f"{r['density']:,.0f} תושבים לקמ״ר"
        return ([[r["name"], group(r), r["rate"], f"{int(r['population']):,}", density(r)] for _, r in g.iterrows()],
                "<b>%{customdata[0]}</b> · %{customdata[1]}<br>שיעור: %{customdata[2]:.1f} רשומות לכל 1,000 תושבים בשנה"
                "<br>%{customdata[3]} תושבים · %{customdata[4]}<extra></extra>")
    # halo under the authorities found by the search (scattermap has no marker outline)
    hl = df[df["name"].isin(highlight)]
    if len(hl):
        traces.append({"type": "scattermap", "lat": hl["lat"].tolist(), "lon": hl["lon"].tolist(), "mode": "markers", "name": "רשויות שנבחרו",
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": "#1d3557", "opacity": 0.9},
                       "customdata": [[n] for n in hl["name"]], "hoverinfo": "skip", "showlegend": True})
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
                           "name": (labels or {}).get(int(c), f"אשכול פשיעה {int(c)}"),
                           "marker": {"size": size(g["population"]), "color": T.cluster_color(c), "opacity": 0.88}, "customdata": cd, "hovertemplate": ht})
    # framed on Israel, from Metula to Eilat, in a tall chart beside the density chart; the legend over the sea
    lay = T.base_layout(MAP_HEIGHT, margin={"l": 0, "r": 0, "t": 8, "b": 0},
                        map={"style": MAP_STYLE, "layers": map_layers(basemap), "center": {"lat": 31.42, "lon": 34.95}, "zoom": 6.7},
                        legend={"orientation": "v", "yanchor": "top", "y": 0.99, "xanchor": "left", "x": 0.01, "bgcolor": "rgba(255,255,255,0.85)",
                                "bordercolor": T.LINE, "borderwidth": 1, "font": {"size": 12}})
    lay.pop("xaxis"), lay.pop("yaxis")
    lay["clickmode"] = "event+select"   # clicking an authority selects it (linked to the cluster charts)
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
                       "y": [points[k][1] for k in sel], "name": "רשויות שנבחרו", "text": [names.get(k, k) for k in sel],
                       "customdata": [[names.get(k, k)] for k in sel], "textposition": "bottom center", "textfont": {"size": 11, "color": T.INK},
                       "marker": {"size": 15, "symbol": "diamond-open", "color": "#1d3557", "line": {"width": 2.5}}, "hoverinfo": "skip"})
    out = [k for k in keys if k in outliers]
    if out:
        traces.append({"type": "scatter", "mode": "markers+text", "x": [points[k][0] for k in out], "y": [points[k][1] for k in out],
                       "name": "רשות חריגה", "text": [names.get(k, k) for k in out], "textposition": "top center", "textfont": {"size": 11, "color": T.INK},
                       "marker": {"size": 16, "color": "rgba(0,0,0,0)", "line": {"color": T.INK, "width": 2}}, "hoverinfo": "skip"})
    # two-line axis titles, so they fit a phone screen
    lay = T.base_layout(440, xaxis=T.axis(f"רכיב 1 ({var[0] * 100:.0f}% מהשונות)<br>{axis_words[0]}", zeroline=True, zerolinecolor=T.AXIS),
                        yaxis=T.axis(f"רכיב 2 ({var[1] * 100:.0f}% מהשונות)<br>{axis_words[1]}", zeroline=True, zerolinecolor=T.AXIS))
    lay["margin"] = dict(lay["margin"], l=max(lay["margin"].get("l", 0), 72), b=max(lay["margin"].get("b", 0), 72))
    lay["dragmode"] = "select"          # dragging a rectangle selects authorities (linked to the map and the other chart)
    return {"data": traces, "layout": lay}


def crosstab_heatmap(ct, group_name):
    """Crime cluster (rows) x socio-economic group (columns): colour = % of the row, text = % and count.
    group_name: socio-economic group number -> its letter (א, ב, ג...), as in the cluster chart above it."""
    counts, pct = ct["counts"], ct["row_pct"]
    rows = [f"אשכול פשיעה {r} (n={int(counts.loc[r].sum())})" for r in counts.index]
    cols = [f"קבוצה {group_name(c)} (n={int(counts[c].sum())})" for c in counts.columns]
    text = [[f"{pct.iloc[i, j]:.0f}%<br>({int(counts.iloc[i, j])})" for j in range(counts.shape[1])] for i in range(counts.shape[0])]
    trace = {"type": "heatmap", "z": pct.values.round(1).tolist(), "x": cols, "y": rows, "zmin": 0, "zmax": 100,
             "colorscale": T.seq_scale(T.HEAT), "text": text, "texttemplate": "%{text}", "textfont": {"size": 13},
             "xgap": 3, "ygap": 3, "colorbar": {"title": {"text": "% מהשורה"}, "thickness": 12, "ticksuffix": "%"},
             "customdata": [[[r, group_name(c), int(counts.iloc[i, j])] for j, c in enumerate(counts.columns)] for i, r in enumerate(counts.index)],
             "hovertemplate": "<b>אשכול פשיעה %{customdata[0]} · קבוצה חברתית־כלכלית %{customdata[1]}</b>"
                              "<br>%{z:.1f}% מהרשויות באשכול<br>%{customdata[2]} רשויות<extra></extra>"}
    lay = T.base_layout(80 + 70 * len(rows), xaxis=T.axis("קבוצה חברתית־כלכלית (הלמ״ס 2023)", side="bottom", gridcolor="rgba(0,0,0,0)"),
                        yaxis=T.axis("אשכול הרכב העבירות", autorange="reversed", gridcolor="rgba(0,0,0,0)"))
    return {"data": [trace], "layout": lay}


def density_scatter(df, medians, highlight=(), n_labels=3):
    """Population density (x, log scale: from a few residents per km² to tens of thousands) against the crime rate
    (y), one point per authority that has a density; a line through the median rate of each tenth of the density
    (metrics.binned_medians). The authorities with the highest rates are named. highlight: names selected (map,
    this chart or the search): they get a dark ring and the others fade."""
    hl = set(highlight)
    d = df.dropna(subset=["density"])
    cd = [[r["name"], f"{r['density']:,.0f}", f"{int(r['population']):,}"] for _, r in d.iterrows()]
    traces = [{"type": "scatter", "mode": "markers", "x": d["density"].tolist(), "y": d["rate"].tolist(), "name": "רשות",
               "customdata": cd, "showlegend": False,
               "marker": {"size": 8, "color": T.SINGLE, "opacity": [0.75 if not hl or n in hl else 0.15 for n in d["name"]],
                          "line": {"color": T.SURFACE, "width": 1}},
               "hovertemplate": "<b>%{customdata[0]}</b><br>שיעור: %{y:.1f} רשומות לכל 1,000 תושבים בשנה"
                                "<br>%{customdata[1]} תושבים לקמ״ר · %{customdata[2]} תושבים<extra></extra>"},
              {"type": "scatter", "mode": "lines", "x": [m[0] for m in medians], "y": [m[1] for m in medians],   # lines only: not selectable
               "name": "חציון השיעור בכל עשירון צפיפות", "line": {"color": T.INK, "width": 2},
               "customdata": [[f"{m[0]:,.0f}", m[2]] for m in medians],
               "hovertemplate": "<b>עשירון צפיפות סביב %{customdata[0]} תושבים לקמ״ר</b><br>חציון השיעור: %{y:.1f}"
                                "<br>%{customdata[1]} רשויות<extra></extra>"}]
    top = d.nlargest(n_labels, "rate")
    top = top[~top["name"].isin(hl)]
    if len(top):
        # under the point: these are the highest rates, so there is room below; centred, because a Hebrew name set
        # beside a point grows away from it in the wrong direction near the axis
        traces.append({"type": "scatter", "mode": "text", "x": top["density"].tolist(), "y": top["rate"].tolist(), "text": top["name"].tolist(),
                       "textposition": "bottom center", "textfont": {"size": 11, "color": T.INK2}, "hoverinfo": "skip", "showlegend": False})
    sel = d[d["name"].isin(hl)]
    if len(sel):
        traces.append({"type": "scatter", "mode": "markers+text" if len(sel) <= 12 else "markers", "x": sel["density"].tolist(),
                       "y": sel["rate"].tolist(), "name": "רשויות שנבחרו", "text": sel["name"].tolist(),
                       "customdata": [[n] for n in sel["name"]], "textposition": "top center", "textfont": {"size": 11, "color": T.INK},
                       "marker": {"size": 15, "symbol": "diamond-open", "color": "#1d3557", "line": {"width": 2.5}}, "hoverinfo": "skip"})
    # both axes logarithmic: density spans four orders of magnitude, and a few rates (tourism) are several times the rest
    xt = [v for v in (1, 10, 100, 1000, 10000, 100000) if v <= d["density"].max() * 3]
    yt = [v for v in (2, 5, 10, 20, 50, 100, 200, 500) if d["rate"].min() / 2 <= v <= d["rate"].max() * 2]
    lay = T.base_layout(MAP_HEIGHT - 120, xaxis=T.axis("צפיפות: תושבים לקמ״ר (סולם לוגריתמי)", type="log", tickvals=xt, ticktext=[f"{v:,}" for v in xt]),
                        yaxis=T.axis("רשומות עבירה לכל 1,000 תושבים בשנה (סולם לוגריתמי)", type="log", tickvals=yt, ticktext=[str(v) for v in yt]),
                        legend={"orientation": "h", "yanchor": "bottom", "y": 1.01, "xanchor": "right", "x": 1, "font": {"size": 12}})
    lay["dragmode"] = "select"          # dragging a rectangle selects authorities (linked to the map)
    return {"data": traces, "layout": lay}

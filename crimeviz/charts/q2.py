"""
charts/q2.py — the figures of research question 2, as Plotly figure dictionaries.
The map uses Plotly's MapLibre map (trace type "scattermap") on free CARTO/OpenStreetMap tiles: no token, no paid
service. The tiles are a layer under a built-in blank style (MAP_STYLE, MAP_LAYERS), so when the viewer's network cannot
reach the tile server the background stays white but the points, colours, legend and hover still work. (With CARTO's
own style, "carto-positron", a blocked style file left the whole map empty: found in the browser check, 8.12.)
"""
from __future__ import annotations

import math
import os

import numpy as np

from .. import theme as T
from ..metrics import DENSITY_GROUPS, poisson_ci
from .q1 import rgba

# Background map: a blank style that needs no network, and CARTO's light raster tiles as a layer below the points,
# loaded by the viewer's browser. CRIMEVIZ_MAP_TILES=off leaves the tiles out (points on white).
MAP_STYLE = "white-bg"
MAP_TILES = "https://basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png"
MAP_LAYERS = [] if os.environ.get("CRIMEVIZ_MAP_TILES", "on").lower() == "off" else [
    {"sourcetype": "raster", "source": [MAP_TILES], "below": "traces",
     "sourceattribution": "© OpenStreetMap contributors © CARTO"}]

GROUP_COLORS = {"low": "#0068c9", "mid": "#83c9ff", "high": "#ff2b2b"}   # part 2's colours for the density groups


def violins(rows, cat_label, limit=None):
    """Rate distribution per density group: violin, box and every authority as a point (zeros included).
    rows: DataFrame with name, density_group, density, rate, count, population."""
    traces = []
    for gid, gname, grange in DENSITY_GROUPS:
        g = rows[rows["density_group"] == gid]
        if limit is not None:
            g = g[g["rate"] <= limit]
        ci = [poisson_ci(int(n)) for n in g["count"]]
        k = 1000 / (g["population"] * 3)
        traces.append({
            "type": "violin", "name": f"{gname}<br>({grange})", "x": [f"{gname}<br>({grange})"] * len(g), "y": g["rate"].tolist(),
            "box": {"visible": True, "width": 0.18, "fillcolor": "rgba(255,255,255,0.85)", "line": {"color": T.INK, "width": 1}},
            "meanline": {"visible": False}, "points": "all", "pointpos": -1.25, "jitter": 0.35, "spanmode": "hard",
            "line": {"color": GROUP_COLORS[gid], "width": 1.4}, "fillcolor": rgba(GROUP_COLORS[gid], 0.35),
            "marker": {"size": 5, "color": GROUP_COLORS[gid], "opacity": 0.75, "line": {"color": T.SURFACE, "width": 0.5}},
            "text": g["name"].tolist(),
            "customdata": [[int(n), f"{int(p):,}", f"{d:,.0f}", lo * kk, hi * kk] for n, p, d, (lo, hi), kk in zip(g["count"], g["population"], g["density"], ci, k)],
            "hovertemplate": "<b>%{text}</b><br>" + cat_label + ": %{y:.2f} לכל 1,000 בשנה<br>טווח 95%: %{customdata[3]:.2f}–%{customdata[4]:.2f}"
                             "<br>%{customdata[0]:,} רשומות · %{customdata[1]} תושבים · %{customdata[2]} לקמ\"ר<extra></extra>",
            "hoveron": "points",
        })
    lay = T.base_layout(460, showlegend=False, violinmode="group",
                        xaxis=T.axis("קבוצת צפיפות (אוכלוסייה ÷ שטח שיפוט, 2023)"),
                        yaxis=T.axis(f"{cat_label}: רשומות לכל 1,000 תושבים בשנה", rangemode="tozero"))
    return {"data": traces, "layout": lay}


def map_figure(df, color_by, k=None, highlight=(), outliers=(), hidden_groups=(), labels=None):
    """Authorities on the map. color_by 'quartile' (column q, 0-3) or 'cluster' (column cluster). Size grows with
    the square root of the population. highlight: names found by the search; outliers: keys flagged as unusual."""
    traces = []
    size = lambda pop: (6 + 26 * np.sqrt(np.sqrt(pop) / np.sqrt(df["population"].max()))).round(1).tolist()

    def hover(g):
        ci = [poisson_ci(int(n)) for n in g["total"]]
        kk = 1000 / (g["population"] * 3)
        return ([[r["name"], r["status"], f"{int(r['population']):,}", r["rate"], int(r["total"]), lo * k_, hi * k_,
                  "—" if r["density"] != r["density"] else f"{r['density']:,.0f}", r.get("cluster_label", "")]
                 for (_, r), (lo, hi), k_ in zip(g.iterrows(), ci, kk)],
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>שיעור כולל: %{customdata[3]:.1f} לכל 1,000 בשנה (טווח 95%: %{customdata[5]:.1f}–%{customdata[6]:.1f})"
                "<br>%{customdata[4]:,} רשומות 2022–2024 · %{customdata[2]} תושבים<br>צפיפות: %{customdata[7]}%{customdata[8]}<extra></extra>")
    # halo under highlighted / unusual authorities (scattermap has no marker outline)
    hl = df[df["name"].isin(highlight)]
    if len(hl):
        traces.append({"type": "scattermap", "lat": hl["lat"].tolist(), "lon": hl["lon"].tolist(), "mode": "markers", "name": "תוצאות החיפוש",
                       "marker": {"size": [s + 10 for s in size(hl["population"])], "color": "#1d3557", "opacity": 0.9}, "hoverinfo": "skip", "showlegend": True})
    if color_by == "quartile":
        names = ["רבעון 1 (הנמוך)", "רבעון 2", "רבעון 3", "רבעון 4 (הגבוה)"]
        for q in range(4):
            g = df[df["q"] == q]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers", "name": names[q],
                           "marker": {"size": size(g["population"]), "color": T.QUARTILE[q], "opacity": 0.88}, "customdata": cd, "hovertemplate": ht,
                           "visible": "legendonly" if f"q{q}" in hidden_groups else True})
    else:
        out = df[df["key"].isin(outliers)]
        if len(out):
            traces.append({"type": "scattermap", "lat": out["lat"].tolist(), "lon": out["lon"].tolist(), "mode": "markers", "name": "רשות חריגה (טבעת)",
                           "marker": {"size": [s + 8 for s in size(out["population"])], "color": T.OUTLIER, "opacity": 0.85}, "hoverinfo": "skip"})
        for c in sorted(df["cluster"].dropna().unique()):
            g = df[df["cluster"] == c]
            cd, ht = hover(g)
            traces.append({"type": "scattermap", "lat": g["lat"].tolist(), "lon": g["lon"].tolist(), "mode": "markers",
                           "name": (labels or {}).get(int(c), f"אשכול {int(c)}"),
                           "marker": {"size": size(g["population"]), "color": T.cluster_color(c), "opacity": 0.88}, "customdata": cd, "hovertemplate": ht,
                           "visible": "legendonly" if f"c{int(c)}" in hidden_groups else True})
    lay = T.base_layout(640, margin={"l": 0, "r": 0, "t": 8, "b": 0},
                        map={"style": MAP_STYLE, "layers": MAP_LAYERS, "center": {"lat": 31.55, "lon": 34.95}, "zoom": 6.4},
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
                       "hovertemplate": "<b>%{text}</b><br>" + color_title + f" {c}<br>רכיב 1: %{{x:.2f}} · רכיב 2: %{{y:.2f}}<extra></extra>"})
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
    cols = [f"אשכול חב\"כ {c} (n={int(counts[c].sum())})" for c in counts.columns]
    text = [[f"{pct.iloc[i, j]:.0f}%<br>({int(counts.iloc[i, j])})" for j in range(counts.shape[1])] for i in range(counts.shape[0])]
    trace = {"type": "heatmap", "z": pct.values.round(1).tolist(), "x": cols, "y": rows, "zmin": 0, "zmax": 100,
             "colorscale": T.seq_scale(), "text": text, "texttemplate": "%{text}", "textfont": {"size": 13},
             "xgap": 3, "ygap": 3, "colorbar": {"title": {"text": "% מהשורה"}, "thickness": 12, "ticksuffix": "%"},
             "hovertemplate": "%{y}<br>%{x}<br>%{z:.1f}% מהרשויות בשורה<extra></extra>"}
    lay = T.base_layout(80 + 70 * len(rows), xaxis=T.axis("אשכול חברתי־כלכלי (למ\"ס 2023)", side="bottom", gridcolor="rgba(0,0,0,0)"),
                        yaxis=T.axis("אשכול הרכב פשיעה", autorange="reversed", gridcolor="rgba(0,0,0,0)"))
    return {"data": [trace], "layout": lay}

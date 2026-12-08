"""
charts/q1.py — the figures of research question 1, as Plotly figure dictionaries (plain data, so they are tested
without a browser). The page passes them to st.plotly_chart.
"""
from __future__ import annotations

from .. import theme as T
from ..metrics import LEVELS, ols, poisson_ci


def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def fmt(v, d=1):
    return "—" if v is None or v != v else f"{v:,.{d}f}"


def levels_bars(levels, cats, labels, var_label):
    """Weighted rate per 1,000 of every character, side by side for the three survey levels."""
    traces = []
    for lv in levels:
        traces.append({
            "type": "bar", "name": f"{var_label}: {lv['label']}", "x": [labels[c] for c in cats], "y": [lv["rate_" + c] for c in cats],
            "marker": {"color": T.LEVEL[lv["level"]], "line": {"color": T.SURFACE, "width": 1}},
            "customdata": [[lv["label"], lv["n"], f"{lv['population']:,}", ", ".join(lv["cities"])]] * len(cats),
            "hovertemplate": "<b>%{x}</b><br>רמה %{customdata[0]}: %{y:.2f} לכל 1,000 תושבים<br>%{customdata[1]} ערים, %{customdata[2]} תושבים<extra></extra>",
        })
    lay = T.base_layout(400, barmode="group", bargap=0.25, bargroupgap=0.05,
                        xaxis=T.axis(None, categoryorder="array", categoryarray=[labels[c] for c in cats]),
                        yaxis=T.axis("רשומות עבירה לכל 1,000 תושבים (שיעור משוקלל)", rangemode="tozero"))
    return {"data": traces, "layout": lay}


def sankey(levels, links, cats, labels, var_label):
    """Survey level -> its own offence-character nodes (metrics.sankey_flows). Widths = weighted rates per 1,000
    residents of that level's cities; one common scale for all nodes, so equal colours compare across levels."""
    n = len(cats)
    node_labels = [f"{var_label}: {lv['label']} · {lv['rate_classified']:.1f}" for lv in levels]
    node_colors = list(T.LEVEL[:3])
    tips = [f"<b>{var_label}: {lv['label']}</b><br>שבע הקטגוריות: {lv['rate_classified']:.1f} רשומות לכל 1,000 תושבים"
            f"<br>(כולל שאר עבירות: {lv['rate_total']:.1f})<br>{lv['n']} ערים, {lv['population']:,} תושבים: {', '.join(lv['cities'])}"
            f"<br>מחוזות: {', '.join(lv['districts'])}" for lv in levels]
    for lv in levels:
        for c in cats:
            v = lv["rate_" + c]
            node_labels.append(f"{labels[c]} {v:.1f}" if v >= 0.04 * lv["rate_classified"] else "")
            node_colors.append(T.CATEGORY[c])
            tips.append(f"<b>{labels[c]}</b>, רמה {lv['label']}<br>{v:.2f} רשומות לכל 1,000 תושבים בערים של הרמה"
                        f"<br>{v / lv['rate_classified'] * 100:.1f}% מהרשומות המסווגות ברמה")
    trace = {
        "type": "sankey", "arrangement": "snap", "valueformat": ".2f", "valuesuffix": " לכל 1,000",
        "node": {"label": node_labels, "color": node_colors, "pad": 6, "thickness": 16, "line": {"color": T.SURFACE, "width": 1},
                 "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
        "link": {"source": [l["source"] for l in links], "target": [l["target"] for l in links], "value": [l["value"] for l in links],
                 "color": [rgba(T.CATEGORY[l["cat"]], 0.42) for l in links],
                 "customdata": [[levels[l["level"]]["label"], labels[l["cat"]]] for l in links],
                 "hovertemplate": "רמה %{customdata[0]} → %{customdata[1]}<br>%{value:.2f} רשומות לכל 1,000 תושבים בערים של הרמה<extra></extra>"},
    }
    return {"data": [trace], "layout": T.base_layout(560, margin={"l": 16, "r": 16, "t": 16, "b": 16})}


def scatter(df, x, x_label, y_get, y_label, count_get, x_fmt=",.0f"):
    """One point per authority, coloured by socio-economic cluster, with the least-squares line and its R²."""
    yv = y_get(df)
    fit = ols(df[x], yv)
    cnt = count_get(df)
    ci = [poisson_ci(int(n)) for n in cnt]
    k = 1000 / df["population"]
    custom = [[r["name"], r["district"], int(r["ses"]), f"{int(r['population']):,}", int(n), lo * kk, hi * kk]
              for (_, r), n, (lo, hi), kk in zip(df.iterrows(), cnt, ci, k)]
    pts = {"type": "scatter", "mode": "markers", "x": df[x].tolist(), "y": yv.tolist(), "name": "רשויות",
           "marker": {"size": 9, "color": df["ses"].tolist(), "colorscale": T.seq_scale(), "cmin": 1, "cmax": 10,
                      "line": {"color": T.SURFACE, "width": 1}, "opacity": 0.9,
                      "colorbar": {"title": {"text": "אשכול<br>חברתי־כלכלי"}, "thickness": 12, "len": 0.8, "tickvals": [1, 4, 7, 10]}},
           "customdata": custom,
           "hovertemplate": "<b>%{customdata[0]}</b> (%{customdata[1]})<br>" + x_label + ": %{x:" + x_fmt + "}<br>" + y_label +
                            ": %{y:.2f}<br>טווח 95% (רעש ספירה): %{customdata[5]:.2f}–%{customdata[6]:.2f}<br>%{customdata[4]:,} רשומות · %{customdata[3]} תושבים · אשכול %{customdata[2]}<extra></extra>"}
    data = [pts]
    lay = T.base_layout(440, showlegend=False, xaxis=T.axis(x_label), yaxis=T.axis(y_label, rangemode="tozero"))
    if fit:
        xs = [float(df[x].min()), float(df[x].max())]
        data.append({"type": "scatter", "mode": "lines", "x": xs, "y": [fit["a"] + fit["b"] * v for v in xs], "name": "קו מגמה",
                     "line": {"color": T.EVENT, "width": 2, "dash": "dash"}, "hoverinfo": "skip"})
        lay["annotations"] = [{"xref": "paper", "yref": "paper", "x": 1, "y": 1.04, "xanchor": "right", "showarrow": False,
                               "text": f"קו ריבועים פחותים: R² = {fit['r2']:.2f}, מתאם {fit['r']:+.2f}, {fit['n']} רשויות",
                               "font": {"size": 12, "color": T.INK2}}]
    return {"data": data, "layout": lay}, fit


def ses_composition(comp, cats, labels):
    """Two coordinated panels on one x axis (team decision 2): above, the weighted total rate of each socio-economic
    cluster with its count interval and the number of authorities; below, the composition in % (adds up to 100)."""
    x = [str(s) for s in comp["ses"]]
    ci_lo = [r - lo for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    ci_hi = [hi - r for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    top = {"type": "scatter", "mode": "markers+text", "x": x, "y": comp["rate"].tolist(), "xaxis": "x", "yaxis": "y", "name": "שיעור כולל משוקלל",
           "marker": {"size": 11, "color": T.INK}, "text": [f"{n} רשויות" for n in comp["n"]], "textposition": "top center",
           "textfont": {"size": 11, "color": T.INK3},
           "error_y": {"type": "data", "symmetric": False, "array": ci_hi, "arrayminus": ci_lo, "color": T.INK3, "thickness": 1.2, "width": 4},
           "customdata": list(zip(comp["n"], [f"{p:,}" for p in comp["population"]], [f"{r:,}" for r in comp["records"]], comp["mean_rate"])),
           "hovertemplate": "<b>אשכול %{x}</b><br>שיעור משוקלל: %{y:.1f} לכל 1,000<br>%{customdata[0]} רשויות, %{customdata[1]} תושבים, %{customdata[2]} רשומות"
                            "<br>(ממוצע לא משוקלל של הרשויות: %{customdata[3]:.1f})<extra></extra>"}
    bars = []
    for c in cats:
        bars.append({"type": "bar", "x": x, "y": comp["share_" + c].tolist(), "xaxis": "x", "yaxis": "y2", "name": labels[c],
                     "marker": {"color": T.CATEGORY[c], "line": {"color": T.SURFACE, "width": 1}},
                     "hovertemplate": "<b>אשכול %{x}</b><br>" + labels[c] + ": %{y:.1f}% מהרשומות המסווגות<extra></extra>"})
    lay = T.base_layout(560, barmode="stack", bargap=0.18,
                        xaxis=T.axis("אשכול חברתי־כלכלי (1 = הנמוך ביותר), מדד 2021", anchor="y2", type="category"),
                        yaxis=T.axis("שיעור לכל 1,000", domain=[0.66, 1.0], rangemode="tozero"),
                        yaxis2=T.axis("הרכב (% מהרשומות המסווגות)", domain=[0.0, 0.56], range=[0, 100], ticksuffix="%"),
                        legend={"orientation": "h", "yanchor": "top", "y": -0.16, "xanchor": "right", "x": 1, "font": {"size": 12}, "traceorder": "normal"})
    lay["margin"] = {"l": 64, "r": 24, "t": 36, "b": 110}
    lay["annotations"] = [
        {"xref": "paper", "yref": "paper", "x": 1, "y": 1.06, "xanchor": "right", "showarrow": False, "text": "<b>כמה:</b> שיעור כולל משוקלל (נקודה) וטווח 95%", "font": {"size": 12, "color": T.INK2}},
        {"xref": "paper", "yref": "paper", "x": 1, "y": 0.6, "xanchor": "right", "showarrow": False, "text": "<b>איזה:</b> הרכב שבע הקטגוריות, באחוזים", "font": {"size": 12, "color": T.INK2}},
    ]
    return {"data": [top] + bars, "layout": lay}


def box_by_district(df, y_label="רשומות עבירה לכל 1,000 תושבים"):
    """Distribution of the rate in each CBS district (one box per district, every authority as a point)."""
    order = df.groupby("district")["rate"].median().sort_values(ascending=False).index.tolist()
    traces = []
    for dname in order:
        g = df[df["district"] == dname]
        traces.append({"type": "box", "name": dname, "y": g["rate"].tolist(), "boxpoints": "all", "jitter": 0.45, "pointpos": 0,
                       "marker": {"size": 5, "color": T.INK2, "opacity": 0.55}, "line": {"color": T.INK, "width": 1.4},
                       "fillcolor": rgba(T.SEQ[2], 0.35), "quartilemethod": "linear",
                       "text": g["name"].tolist(), "customdata": list(zip([f"{p:,}" for p in g["population"]], g["offences"])),
                       "hovertemplate": "<b>%{text}</b><br>%{y:.1f} לכל 1,000 · %{customdata[1]:,} רשומות · %{customdata[0]} תושבים<extra>" + dname + "</extra>"})
    lay = T.base_layout(440, showlegend=False, xaxis=T.axis("מחוז (חלוקת הלמ\"ס)"), yaxis=T.axis(y_label, rangemode="tozero"))
    return {"data": traces, "layout": lay}

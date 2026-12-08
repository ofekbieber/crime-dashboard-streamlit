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
    residents of that level's cities; one common scale for all nodes, so equal colours compare across levels.
    Each level's bar is drawn as one piece per flow (see sankey_flows), with its label as an annotation at the middle
    of the bar; node positions are fixed (sankey_positions), so the order is the same in every browser."""
    K = len(links)
    lv_tips = [f"<b>{var_label}: {lv['label']}</b><br>שבע הקטגוריות: {lv['rate_classified']:.1f} רשומות לכל 1,000 תושבים"
               f"<br>(כולל שאר עבירות: {lv['rate_total']:.1f})<br>{lv['n']} ערים, {lv['population']:,} תושבים: {', '.join(lv['cities'])}"
               f"<br>מחוזות: {', '.join(lv['districts'])}" for lv in levels]
    node_labels, node_colors, tips = [], [], []
    for l in links:                                    # left: the pieces of the level bars
        node_labels.append("")
        node_colors.append(T.LEVEL[l["level"]])
        tips.append(lv_tips[l["level"]])
    for l in links:                                    # right: the category nodes of each level
        lv, c, v = levels[l["level"]], l["cat"], l["value"]
        node_labels.append(f"{labels[c]} {v:.1f}" if v >= 0.04 * lv["rate_classified"] else "")
        node_colors.append(T.CATEGORY[c])
        tips.append(f"<b>{labels[c]}</b>, רמה {lv['label']}<br>{v:.2f} רשומות לכל 1,000 תושבים בערים של הרמה"
                    f"<br>{v / lv['rate_classified'] * 100:.1f}% מהרשומות המסווגות ברמה")
    xs, ys, centres = sankey_positions(levels, links, SANKEY_HEIGHT - 32, SANKEY_PAD)
    trace = {
        "type": "sankey", "arrangement": "fixed", "valueformat": ".2f", "valuesuffix": " לכל 1,000",
        "node": {"label": node_labels, "color": node_colors, "pad": SANKEY_PAD, "thickness": 16, "line": {"width": 0},   # no outline: a width per node shifts plotly's labels, and Streamlit's plotly.js ignores a colour per node
                 "x": xs, "y": ys, "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
        "link": {"source": [l["source"] for l in links], "target": [l["target"] for l in links], "value": [l["value"] for l in links],
                 "color": [rgba(T.CATEGORY[l["cat"]], 0.42) for l in links],
                 "customdata": [[levels[l["level"]]["label"], labels[l["cat"]]] for l in links],
                 "hovertemplate": "רמה %{customdata[0]} → %{customdata[1]}<br>%{value:.2f} רשומות לכל 1,000 תושבים בערים של הרמה<extra></extra>"},
    }
    notes = [{"xref": "paper", "yref": "paper", "x": 0, "xshift": 22, "xanchor": "left", "y": 1 - centres[lv["level"]], "yanchor": "middle",
              "text": f"<b>{var_label}: {lv['label']}</b> · {lv['rate_classified']:.1f}", "showarrow": False,
              "font": {"size": 12, "color": T.INK}, "bgcolor": "rgba(255,255,255,0.75)", "borderpad": 2}
             for lv in levels if lv["level"] in centres]
    layout = T.base_layout(SANKEY_HEIGHT, margin={"l": 16, "r": 16, "t": 16, "b": 16})
    layout["annotations"] = notes
    return {"data": [trace], "layout": layout}


SANKEY_HEIGHT, SANKEY_PAD = 560, 6


def sankey_positions(levels, links, height, pad):
    """Fixed node positions (centres, as fractions of the plot height) for sankey(). plotly.js sizes the nodes
    itself, by d3-sankey's rule: ky = (height - (n - 1) x pad) / total, n = nodes in the longest column, total = the
    column's value; both columns here have K nodes and the same total. The positions only place those heights:
    right, each level's category nodes with half a pad between them and the spare room as two wide gaps between the
    levels; left, the pieces of each level's bar stacked with no gap, centred on the level's band. Returns xs, ys and
    the centre of each level's band (for its label)."""
    K = len(links)
    total = sum(l["value"] for l in links) or 1.0
    py = min(pad, height / max(K - 1, 1))
    ky = (height - (K - 1) * py) / total
    bands = [[l for l in links if l["level"] == lv["level"]] for lv in levels]
    bands = [b for b in bands if b]
    inner = py / 2
    spare = height - total * ky - sum((len(b) - 1) * inner for b in bands)
    gap = spare / (len(bands) - 1) if len(bands) > 1 else 0.0
    left, right, centres, y = {}, {}, {}, 0.0
    for b in bands:
        start = y
        for l in b:
            h = l["value"] * ky
            right[l["source"]] = y + h / 2
            y += h + inner
        y -= inner
        mid = (start + y) / 2
        centres[b[0]["level"]] = mid / height
        z = mid - sum(l["value"] for l in b) * ky / 2     # the bar: same heights, no gaps, centred on the band
        for l in b:
            h = l["value"] * ky
            left[l["source"]] = z + h / 2
            z += h
        y += gap
    clamp = lambda v: min(max(v / height, 0.001), 0.999)
    ys = [clamp(left[l["source"]]) for l in links] + [clamp(right[l["source"]]) for l in links]
    return [0.001] * K + [0.999] * K, ys, centres


def scatter(df, x, x_label, y_get, y_label, count_get, x_fmt=",.0f"):
    """One point per authority, coloured by socio-economic cluster (red = low, amber, teal = high), with the
    least-squares line and its R²."""
    yv = y_get(df)
    fit = ols(df[x], yv)
    cnt = count_get(df)
    ci = [poisson_ci(int(n)) for n in cnt]
    k = 1000 / df["population"]
    custom = [[r["name"], r["district"], int(r["ses"]), f"{int(r['population']):,}", int(n), lo * kk, hi * kk]
              for (_, r), n, (lo, hi), kk in zip(df.iterrows(), cnt, ci, k)]
    pts = {"type": "scatter", "mode": "markers", "x": df[x].tolist(), "y": yv.tolist(), "name": "רשויות",
           "marker": {"size": 9, "color": df["ses"].tolist(), "colorscale": T.SES, "cmin": 1, "cmax": 10,
                      "line": {"color": "rgba(16,26,38,0.35)", "width": 0.8}, "opacity": 0.92,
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
                               "text": T.rtl("קו ריבועים פחותים: " + T.ltr("R² = %.2f" % fit["r2"]) + ", מתאם " + T.ltr("%+.2f" % fit["r"]) + ", %d רשויות" % fit["n"]),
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
                        # room above the highest interval for the "n authorities" labels (they were cut off, 8.12)
                        yaxis=T.axis("שיעור לכל 1,000", domain=[0.66, 1.0],
                                     range=[0, max([h + r for h, r in zip(ci_hi, comp["rate"])] or [1]) * 1.3]),
                        yaxis2=T.axis("הרכב (% מהרשומות המסווגות)", domain=[0.0, 0.56], range=[0, 100], ticksuffix="%"),
                        legend={"orientation": "h", "yanchor": "top", "y": -0.16, "xanchor": "right", "x": 1, "font": {"size": 12}, "traceorder": "normal"})
    lay["margin"] = {"l": 64, "r": 24, "t": 36, "b": 110}
    lay["annotations"] = [
        {"xref": "paper", "yref": "paper", "x": 1, "y": 1.06, "xanchor": "right", "showarrow": False, "text": "<b>כמה:</b> שיעור כולל משוקלל (נקודה) וטווח 95%", "font": {"size": 12, "color": T.INK2}},
        {"xref": "paper", "yref": "paper", "x": 1, "y": 0.6, "xanchor": "right", "showarrow": False, "text": "<b>איזה:</b> הרכב שבע הקטגוריות, באחוזים", "font": {"size": 12, "color": T.INK2}},
    ]
    return {"data": [top] + bars, "layout": lay}


def box_by_district(df, y_label="רשומות עבירה לכל 1,000 תושבים"):
    """Distribution of the rate in each CBS district (one box per district, every authority as a point). Each district
    has its own colour (theme.DISTRICT, fixed per district); the boxes are ordered by median."""
    order = df.groupby("district")["rate"].median().sort_values(ascending=False).index.tolist()
    traces = []
    for dname in order:
        g = df[df["district"] == dname]
        col = T.district_color(dname)
        traces.append({"type": "box", "name": dname, "y": g["rate"].tolist(), "boxpoints": "all", "jitter": 0.45, "pointpos": 0,
                       "marker": {"size": 5, "color": col, "opacity": 0.7}, "line": {"color": col, "width": 1.6},
                       "fillcolor": rgba(col, 0.22), "quartilemethod": "linear",
                       "text": g["name"].tolist(), "customdata": list(zip([f"{p:,}" for p in g["population"]], g["offences"])),
                       "hovertemplate": "<b>%{text}</b><br>%{y:.1f} לכל 1,000 · %{customdata[1]:,} רשומות · %{customdata[0]} תושבים<extra>" + dname + "</extra>"})
    lay = T.base_layout(440, showlegend=False, xaxis=T.axis("מחוז (חלוקת הלמ\"ס)"), yaxis=T.axis(y_label, rangemode="tozero"))
    return {"data": traces, "layout": lay}

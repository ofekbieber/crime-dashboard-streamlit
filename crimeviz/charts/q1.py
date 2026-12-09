"""
charts/q1.py — the figures of research question 1, as Plotly figure dictionaries (plain data, so they are tested
without a browser). The page passes them to st.plotly_chart.
"""
from __future__ import annotations

from .. import theme as T



def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def fmt(v, d=1):
    return "—" if v is None or v != v else f"{v:,.{d}f}"


def sankey(levels, flows, cats, labels, var_label):
    """Survey level -> CBS district -> offence character, as in the original part 1 (metrics.sankey_flows has the
    formulas). Level flows in the level's colour, character flows in the character's colour; district nodes in a
    neutral grey, because every vivid hue already stands for a level or a character in this chart."""
    nodes, links = flows["nodes"], flows["links"]
    by_level = {lv["level"]: lv for lv in levels}
    inflow = [0.0] * len(nodes)
    outflow = [0.0] * len(nodes)
    for l in links:
        outflow[l["source"]] += l["value"]
        inflow[l["target"]] += l["value"]
    node_labels, node_colors, tips = [], [], []
    for i, n in enumerate(nodes):
        if n["kind"] == "level":
            lv = by_level[n["id"]]
            node_labels.append(f"{var_label}: {lv['label']}")
            node_colors.append(T.LEVEL[n["id"]])
            tips.append(f"<b>{var_label}: {lv['label']}</b>"
                        f"<br>שיעור הרמה: {lv['rate_total']:.1f} רשומות לכל 1,000 תושבים"
                        f"<br>רוחב בתרשים: {outflow[i]:.1f} (לכל 1,000 תושבי {flows['n_cities']} הערים)"
                        f"<br>{lv['n']} ערים: {', '.join(lv['cities'])}")
        elif n["kind"] == "district":
            cities = sorted({c for l in links if l.get("district") == n["id"] and "cities" in l for c in l["cities"]})
            node_labels.append(f"מחוז {n['id']}")
            node_colors.append(T.MAP_BORDER)   # neutral: in this chart the hues already mean levels and characters
            tips.append(f"<b>מחוז {n['id']}</b><br>רוחב בתרשים: {inflow[i]:.1f}<br>{len(cities)} ערים: {', '.join(cities)}")
        else:
            node_labels.append(labels[n["id"]])
            node_colors.append(T.CATEGORY[n["id"]])
            tips.append(f"<b>{labels[n['id']]}</b><br>רוחב בתרשים: {inflow[i]:.1f}")
    link_colors, link_tips = [], []
    for l in links:
        if "level" in l:
            link_colors.append(rgba(T.LEVEL[l["level"]], 0.45))
            link_tips.append(f"<b>{by_level[l['level']]['label']} ← מחוז {l['district']}</b><br>{l['records']:,} רשומות · רוחב בתרשים: {l['value']:.2f}<br>ערים: {', '.join(l['cities'])}")
        else:
            link_colors.append(rgba(T.CATEGORY[l["cat"]], 0.38))
            link_tips.append(f"<b>מחוז {l['district']} ← {labels[l['cat']]}</b><br>{l['records']:,} רשומות · רוחב בתרשים: {l['value']:.2f}")
    trace = {
        "type": "sankey", "arrangement": "snap", "valueformat": ".2f",
        "node": {"label": node_labels, "color": node_colors, "pad": 18, "thickness": 18, "line": {"width": 0},
                 "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
        "link": {"source": [l["source"] for l in links], "target": [l["target"] for l in links], "value": [l["value"] for l in links],
                 "color": link_colors, "customdata": link_tips, "hovertemplate": "%{customdata}<extra></extra>"},
    }
    return {"data": [trace], "layout": T.base_layout(600, margin={"l": 16, "r": 16, "t": 16, "b": 16})}


def ses_composition(comp, cats, labels):
    """Two coordinated panels on one x axis (team decision 2): above, the weighted total rate of each socio-economic
    cluster with its count interval and the number of authorities; below, the composition in % (adds up to 100)."""
    x = [str(s) for s in comp["ses"]]
    ci_lo = [r - lo for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    ci_hi = [hi - r for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    top = {"type": "scatter", "mode": "markers+text", "x": x, "y": comp["rate"].tolist(), "xaxis": "x", "yaxis": "y", "name": "שיעור כולל משוקלל",
           "marker": {"size": 11, "color": T.INK}, "text": [T.rtl(f"{n} רשויות") for n in comp["n"]], "textposition": "top center",
           "textfont": {"size": 11, "color": T.INK3},
           "error_y": {"type": "data", "symmetric": False, "array": ci_hi, "arrayminus": ci_lo, "color": T.INK3, "thickness": 1.2, "width": 4},
           "customdata": list(zip(comp["n"], [f"{p:,}" for p in comp["population"]], [f"{r:,}" for r in comp["records"]], comp["mean_rate"])),
           # each line isolated right to left (theme.rtl): Plotly writes left to right, so "31 רשויות" came out "רשויות 31"
           "hovertemplate": "<br>".join(T.rtl(t) for t in ["<b>אשכול %{x}</b>", "שיעור משוקלל: %{y:.1f} לכל 1,000",
                                                            "%{customdata[0]} רשויות, %{customdata[1]} תושבים, %{customdata[2]} רשומות",
                                                            "(ממוצע לא משוקלל של הרשויות: %{customdata[3]:.1f})"]) + "<extra></extra>"}
    bars = []
    for c in cats:
        bars.append({"type": "bar", "x": x, "y": comp["share_" + c].tolist(), "xaxis": "x", "yaxis": "y2", "name": labels[c],
                     "marker": {"color": T.CATEGORY[c], "line": {"color": T.SURFACE, "width": 1}},
                     "hovertemplate": T.rtl("<b>אשכול %{x}</b>") + "<br>" + T.rtl(labels[c] + ": %{y:.1f}% מהרשומות המסווגות") + "<extra></extra>"})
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
                       "text": g["name"].tolist(), "customdata": list(zip([f"{p:,}" for p in g["population"]], [f"{int(n):,}" for n in g["offences"]])),
                       # title, main value, details (9.12); points only: the box's own tooltip has fixed English labels
                       "hoveron": "points",
                       "hovertemplate": "<b>%{text}</b> · " + dname + "<br>%{y:.1f} רשומות עבירה לכל 1,000 תושבים"
                                        "<br>%{customdata[1]} רשומות · %{customdata[0]} תושבים<extra></extra>"})
    lay = T.base_layout(440, showlegend=False, xaxis=T.axis("מחוז (חלוקת הלמ״ס)"), yaxis=T.axis(y_label, rangemode="tozero"))
    return {"data": traces, "layout": lay}

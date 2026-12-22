"""Figures for research question 1, as Plotly figure dictionaries."""
from __future__ import annotations

from .. import theme as T



def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


SIDE_NODE = "#6f7a88"   # levels and characters: neutral, because in the Sankey the hue means the district


def sankey(levels, flows, labels, lit=None, shares=None, height=656):
    """Survey level -> CBS district -> offence character (metrics.sankey_flows has the formulas). One colour per
    district, on both sides of it (theme.district_color); levels and characters are neutral. The names are
    outside the bands: levels on the left (with their rate, which is also their height), characters on the right, and
    each district in a box on its own node. lit: for each link, whether it is on the path of the clicked band (metrics.band_path); the others fade.
    shares: after a click, each character's % of all the records of the band's district (metrics.district_shares),
    written under its name."""
    nodes, links = flows["nodes"], flows["links"]
    by_level = {lv["level"]: lv for lv in levels}
    n_cities = lambda cs: f"{'עיר אחת' if len(cs) == 1 else f'{len(cs)} ערים'}: {', '.join(cs)}"
    node_labels, node_colors, tips = [], [], []
    for n in nodes:
        if n["kind"] == "level":
            lv = by_level[n["id"]]
            node_labels.append(f"<b>{lv['label']}</b><br>{lv['rate_total']:.1f}")
            node_colors.append(SIDE_NODE)
            tips.append(f"<b>תחושת ביטחון: {lv['label']}</b><br>שיעור הרמה: {lv['rate_total']:.1f} רשומות לכל 1,000 תושבים<br>{n_cities(lv['cities'])}")
        elif n["kind"] == "district":
            node_labels.append(f"<b>{n['id']}</b>")
            node_colors.append(T.district_color(n["id"]))
            tips.append(f"<b>מחוז {n['id']}</b><br>שיעור הערים שלו בסקר: {n['rate']:.1f} רשומות לכל 1,000 תושבים<br>{n_cities(n['cities'])}")
        else:
            pct = "" if shares is None else f"<br>{shares.get(n['id'], 0):.1f}%"
            node_labels.append(f"<b>{labels[n['id']]}</b>{pct}")
            node_colors.append(SIDE_NODE)
            tips.append(f"<b>{labels[n['id']]}</b><br>בכל הערים יחד: {n['rate']:.1f} רשומות לכל 1,000 תושבים")
    colors, link_tips = [], []
    for i, l in enumerate(links):
        alpha = (0.5 if l["cat"] is None else 0.42) if lit is None else (0.88 if lit[i] else 0.08)
        colors.append(rgba(T.district_color(l["district"]), alpha))
        name = by_level[l["level"]]["label"]
        head = f"רמה {name} ← מחוז {l['district']}" if l["cat"] is None else f"מחוז {l['district']} ← {labels[l['cat']]} (רמה {name})"
        link_tips.append(f"<b>{head}</b><br>{l['records']:,} רשומות, {l['value']:.1f} לכל 1,000 תושבי הרמה<br>ערים: {', '.join(l['cities'])}")
    # fixed places, so levels stay in order (low, middle, high) and characters in the project's order: in each column
    # the nodes fill the height and the gaps between them are equal (at least PAD pixels in the fullest column)
    PAD, top, bottom = 16, 98, 22      # the headings sit under the chart's toolbar
    h = height - top - bottom
    size = [max(sum(l["value"] for l in links if l["source"] == i), sum(l["value"] for l in links if l["target"] == i)) for i in range(len(nodes))]
    cols = [[i for i, n in enumerate(nodes) if n["kind"] == kind] for kind in ("level", "district", "cat")]
    share = 1 - PAD * (max(map(len, cols)) - 1) / h
    x, y = [0.0] * len(nodes), [0.0] * len(nodes)
    for col, cx in zip(cols, (0.001, 0.5, 0.999)):
        total = sum(size[i] for i in col)
        gap, at = (1 - share) / max(1, len(col) - 1), 0.0
        for i in col:
            tall = size[i] / total * share
            x[i], y[i] = cx, min(max(at + tall / 2, 0.001), 0.999)
            at += tall + gap
    px = h * share / sum(size[i] for i in cols[0])
    trace = {
        "type": "sankey", "arrangement": "fixed", "valueformat": ".2f",
        "node": {"label": [""] * len(nodes), "color": node_colors, "pad": PAD, "thickness": 22, "line": {"width": 0}, "x": x, "y": y,
                 "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
        # an invisible edge makes a hair-thin band (security, life) wide enough to click
        "link": {"source": [l["source"] for l in links], "target": [l["target"] for l in links], "value": [l["value"] for l in links],
                 "color": colors, "line": {"color": "rgba(0,0,0,0)", "width": [8 if l["value"] * px < 6 else 0 for l in links]},
                 "customdata": link_tips, "hovertemplate": "%{customdata}<extra></extra>"},
    }
    LEFT, RIGHT = 92, 140             # room for the names beside the chart (two short lines each, so a phone has room too)
    side = {"level": {"x": 0, "xanchor": "right", "xshift": -16, "align": "right"}, "cat": {"x": 1, "xanchor": "left", "xshift": 16, "align": "left"},
            "district": {"x": 0.5, "xanchor": "center"}}
    names = []
    for i, n in enumerate(nodes):
        a = {"xref": "paper", "yref": "paper", "y": 1 - y[i], "yanchor": "middle", "showarrow": False, "text": node_labels[i],
             "font": {"size": 17, "color": T.INK}, **side[n["kind"]]}
        if n["kind"] == "district":
            a.update(bgcolor="#ffffff", bordercolor=node_colors[i], borderwidth=2, borderpad=3, font={"size": 15, "color": T.INK})
        names.append(a)
    head = lambda text, cx, anchor: {"xref": "paper", "yref": "paper", "x": cx, "y": 1, "yshift": 28, "yanchor": "bottom", "xanchor": anchor, "xshift": {"left": -LEFT + 4, "right": RIGHT - 4}.get(anchor, 0),
                                     "showarrow": False, "align": {"left": "left", "right": "right"}.get(anchor, "center"), "text": f"<b>{text}</b>", "font": {"size": 15, "color": T.INK2}}
    return {"data": [trace], "layout": T.base_layout(height, margin={"l": LEFT, "r": RIGHT, "t": top, "b": bottom}, annotations=names + [
        head("תחושת ביטחון</b><br><b>ושיעור פשיעה", 0, "left"), head("מחוז", 0.5, "center"), head("קטגוריית העבירה" + ("" if shares is None else "</b><br><b>% מעבירות המחוז"), 1, "right")])}


def city_bars(df, rate_col, chosen, color, average):
    """Under the Sankey after a click: the rate of every survey city, from the lowest to the highest; the cities of the
    clicked band in their district's colour, the others grey; a dashed line at the weighted average of all the cities."""
    s = df.sort_values(rate_col)
    top = float(s[rate_col].max()) * 1.18
    digits = 0 if top >= 20 else (1 if top >= 5 else 2)
    fmt = lambda v: f"{v:.{digits}f}"
    on = s["name"].isin(chosen)
    trace = {"type": "bar", "x": s["name"].tolist(), "y": s[rate_col].tolist(), "text": [f"<b>{fmt(v)}</b>" if o else fmt(v) for v, o in zip(s[rate_col], on)],
             "textposition": "outside", "cliponaxis": False, "textfont": {"size": 13, "color": T.INK},
             "marker": {"color": [color if o else "#cdd3db" for o in on]},
             "hovertemplate": "<b>%{x}</b><br>%{y:.2f} רשומות לכל 1,000 תושבים<extra></extra>"}
    lay = T.base_layout(320, bargap=0.22, showlegend=False, xaxis=T.axis(None, tickangle=-35, type="category", showgrid=False),
                        yaxis=T.axis("שיעור פשיעה (לכל 1,000 תושבים)", range=[0, top]),
                        shapes=[{"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": average, "y1": average,
                                 "line": {"color": T.INK2, "width": 1.5, "dash": "dash"}}],
                        annotations=[{"xref": "paper", "x": 0.005, "y": average, "yanchor": "bottom", "xanchor": "left", "showarrow": False,
                                      "text": f"ממוצע הערים: {average:.{max(1, digits)}f}", "font": {"size": 13, "color": T.INK}}])
    lay["xaxis"]["tickfont"] = {"size": 13, "color": T.INK}
    lay["margin"] = {"l": 64, "r": 16, "t": 16, "b": 80}
    return {"data": [trace], "layout": lay}


def ses_composition(comp, cats, labels, x_title="אשכול חברתי־כלכלי (1 = הנמוך ביותר), מדד 2021", ticks=None, heads=None, picked=None):
    """Two panels on one x axis: above, the weighted total rate of each group (a socio-economic cluster, or an equal
    group of a variable) with its 95% interval and the number of authorities; below, the composition in % (adds up
    to 100). ticks: the x label of each group (default: the cluster number); heads: the first tooltip line of each.
    picked: the place of a clicked group, which keeps its full colour in both panels while the others fade."""
    key = "ses" if "ses" in comp else "group"
    x = ticks or [str(s) for s in comp[key]]
    heads = heads or [f"אשכול {t}" for t in x]
    n_texts = ["רשות אחת" if n == 1 else f"{n} רשויות" for n in comp["n"]]
    ci_lo = [r - lo for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    ci_hi = [hi - r for r, (lo, hi) in zip(comp["rate"], comp["rate_ci"])]
    top = {"type": "scatter", "mode": "markers+text", "x": x, "y": comp["rate"].tolist(), "xaxis": "x", "yaxis": "y", "name": "שיעור כולל משוקלל",
           "marker": {"size": [16 if i == picked else 11 for i in range(len(x))],
                      "color": [T.INK if picked in (None, i) else T.MUTED for i in range(len(x))]}, "text": [str(n) for n in comp["n"]], "textposition": "top center",
           "textfont": {"size": 11, "color": T.INK3},
           "error_y": {"type": "data", "symmetric": False, "array": ci_hi, "arrayminus": ci_lo, "color": T.INK3, "thickness": 1.2, "width": 4},
           "customdata": [[h, n, f"{p:,}"] for h, n, p in zip(heads, n_texts, comp["population"])],
           "hovertemplate": "<br>".join(T.rtl(t) for t in ["<b>%{customdata[0]}</b>", "שיעור משוקלל: %{y:.1f} לכל 1,000",
                                                            "%{customdata[1]} · %{customdata[2]} תושבים"]) + "<extra></extra>"}
    fade = 1 if picked is None else [1 if i == picked else 0.25 for i in range(len(x))]
    bars = []
    for c in cats:
        bars.append({"type": "bar", "x": x, "y": comp["share_" + c].tolist(), "xaxis": "x", "yaxis": "y2", "name": labels[c],
                     "marker": {"color": T.CATEGORY[c], "line": {"color": T.SURFACE, "width": 1}, "opacity": fade}, "customdata": [[h] for h in heads],
                     "hovertemplate": T.rtl("<b>%{customdata[0]}</b>") + "<br>" + T.rtl(labels[c] + ": %{y:.1f}% מהרשומות המסווגות") + "<extra></extra>"})
    lay = T.base_layout(560, barmode="stack", bargap=0.18,
                        xaxis=T.axis(x_title, anchor="y2", type="category"),
                        # room above the highest interval for the number of authorities
                        yaxis=T.axis("<b>שיעור פשיעה</b><br>(לכל 1,000 תושבים)", domain=[0.66, 1.0],
                                     range=[0, max([h + r for h, r in zip(ci_hi, comp["rate"])] or [1]) * 1.3]),
                        yaxis2=T.axis("הרכב (% מהרשומות המסווגות)", domain=[0.0, 0.56], range=[0, 100], ticksuffix="%"),
                        legend={"orientation": "h", "yanchor": "top", "y": -0.16, "xanchor": "right", "x": 1, "font": {"size": 12}, "traceorder": "normal"})
    lay["margin"] = {"l": 64, "r": 24, "t": 36, "b": 110}
    lay["annotations"] = [
        {"xref": "paper", "yref": "paper", "x": 1, "y": 1.06, "xanchor": "right", "showarrow": False, "text": "<b>כמה:</b> שיעור כולל משוקלל (נקודה), טווח 95% ומספר הרשויות", "font": {"size": 12, "color": T.INK2}},
        {"xref": "paper", "yref": "paper", "x": 1, "y": 0.6, "xanchor": "right", "showarrow": False, "text": "<b>איזה:</b> הרכב שבע הקטגוריות, באחוזים", "font": {"size": 12, "color": T.INK2}},
    ]
    return {"data": [top] + bars, "layout": lay}


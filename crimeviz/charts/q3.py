"""
charts/q3.py — the figures of research question 3 (crime over time), as Plotly figure dictionaries. The views and
their meaning follow the original sub-question 3 page; only the drawing library changed.
"""
from __future__ import annotations

import math

from .. import theme as T
from ..q3_metrics import QUARTERS
from .q1 import rgba

RATIO_TICKS = [0.5, 2 / 3, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 2, 3]
RATIO_TEXT = ["−50%", "−33%", "−20%", "−10%", "0", "+10%", "+25%", "+50%", "×2", "×3"]


def change_text(r):
    if r is None:
        return "—"
    if r >= 1.995:
        return f"פי {r:.1f}"
    return T.ltr(f"{(r - 1) * 100:+.0f}%")


def _ratio_axis(title, lo, hi, **extra):
    ticks = [(v, t) for v, t in zip(RATIO_TICKS, RATIO_TEXT) if lo * 0.98 <= v <= hi * 1.02]
    return T.axis(title, type="log", range=[math.log10(lo), math.log10(hi)], tickvals=[v for v, _ in ticks], ticktext=[t for _, t in ticks], **extra)


def block_matrix(pp, A, r, b, hot=None):
    """One quarter's small matrix: direction agreement between that quarter in every two years. 50% = what chance
    gives (neutral colour), green = similar, orange = different; r = the quarter's permutation result.
    One figure per quarter (8.12), drawn in four Streamlit columns: side by side on a wide screen, one under the
    other on a phone (as one four-panel figure the panels were unreadable at phone width). The colour key is
    shared and drawn once by the page (ui.color_key)."""
    LEVEL = {"yes": "חוזר", "partial": "חוזר חלקית", "no": "לא חוזר"}
    qq = QUARTERS[b]
    ks = [k for k, p in enumerate(pp) if p["q"] == qq["q"]]
    labs = [f"'{str(pp[k]['year'])[2:]}" for k in ks]
    z = [[A[a][c] * 100 for c in ks] for a in ks]
    text = [[("" if a == c else f"{A[a][c] * 100:.0f}") for c in ks] for a in ks]
    # type category: Plotly reads labels such as '21 as the number 21, and the highlight squares (at positions 0..4)
    # then stretched the axis and squeezed the matrix into a corner (browser check, 8.12)
    lay = T.base_layout(300, margin={"l": 36, "r": 8, "t": 58, "b": 30},
                        xaxis=T.axis(None, showgrid=False, tickfont={"size": 11, "color": T.INK2}, side="bottom", type="category"),
                        yaxis=T.axis(None, showgrid=False, autorange="reversed", tickfont={"size": 11, "color": T.INK2}, type="category"))
    trace = {"type": "heatmap", "z": z, "x": labs, "y": labs, "zmin": 0, "zmax": 100, "colorscale": T.diverging_scale(), "showscale": False,
             "xgap": 2, "ygap": 2, "text": text, "texttemplate": "%{text}", "textfont": {"size": 11},
             "hovertemplate": qq["label"] + " %{y} מול %{x}: %{z:.0f}% מהעבירות זזו לאותו כיוון<extra></extra>"}
    lay["annotations"] = [{"xref": "paper", "yref": "paper", "x": 0.5, "y": 1.04, "yanchor": "bottom", "showarrow": False, "xanchor": "center",
                           "text": f"<b>{qq['label']}</b> · {qq['months']}<br>{LEVEL[r['level']]} · ממוצע {r['obs'] * 100:.0f}%",
                           "font": {"size": 12, "color": T.INK if r["level"] != "no" else T.INK3}}]
    shapes = []
    for i, a in enumerate(ks):
        for j, c in enumerate(ks):
            if hot and {pp[a]["i"], pp[c]["i"]} == set(hot):
                shapes.append({"type": "rect", "xref": "x", "yref": "y", "x0": j - 0.5, "x1": j + 0.5, "y0": i - 0.5, "y1": i + 0.5,
                               "line": {"color": T.INK, "width": 2}})
    lay["shapes"] = shapes
    return {"data": [trace], "layout": lay}


def full_matrix(pp, A):
    """Every pair of quarters (ordered by quarter, then year); same-year pairs are tied by the yearly normalisation."""
    order = sorted(range(len(pp)), key=lambda k: (pp[k]["q"], pp[k]["year"]))
    labs = [f"Q{pp[k]['q']} {pp[k]['year']}" for k in order]
    z = [[A[a][c] * 100 for c in order] for a in order]
    trace = {"type": "heatmap", "z": z, "x": labs, "y": labs, "zmin": 0, "zmax": 100, "colorscale": T.diverging_scale(), "xgap": 1, "ygap": 1,
             "colorbar": {"title": {"text": "התאמת כיוון"}, "ticksuffix": "%", "thickness": 10},
             "hovertemplate": "%{y} מול %{x}: %{z:.0f}%<extra></extra>"}
    lay = T.base_layout(620, xaxis=T.axis(None, showgrid=False, tickangle=-45, tickfont={"size": 10}),
                        yaxis=T.axis(None, showgrid=False, autorange="reversed", tickfont={"size": 10}))
    return {"data": [trace], "layout": lay}


def quarter_range(prof):
    """One x range for the four quarter panels, so that they compare: 90th percentile of the ratios, 1.15 to 2."""
    from ..q3_metrics import signature
    allr = [abs(math.log(v["ratio"])) for q in (1, 2, 3, 4) for r in signature(prof, q) for v in r["vals"]]
    lim = max(1.15, min(2.0, math.exp(sorted(allr)[int(0.9 * (len(allr) - 1))]) * 1.1)) if allr else 1.25
    return 1 / lim, lim


def quarter_panel(F, prof, years, b, lo, hi, highlight="flags", provisional=()):
    """One quarter: per offence character, one dot per year = its share of the quarter's records relative to its usual
    share that year; the bar = the median over the years (dark when every year is on the same side). One figure per
    quarter, in four Streamlit columns (see block_matrix); the legend is drawn once by the page."""
    from ..q3_metrics import signature
    qq = QUARTERS[b]
    cats = [e.label for e in prof["ents"]]
    data = []
    lay = T.base_layout(470, margin={"l": 8, "r": 8, "t": 34, "b": 40}, showlegend=False,
                        xaxis=_ratio_axis(None, lo, hi, tickfont={"size": 10, "color": T.INK2}),
                        yaxis=T.axis(None, autorange="reversed", showgrid=True, gridcolor=T.WASH, categoryorder="array", categoryarray=cats,
                                     side="right", tickfont={"size": 11, "color": T.INK}))
    lay["annotations"] = [{"xref": "paper", "yref": "paper", "x": 0.5, "y": 1.02, "yanchor": "bottom", "showarrow": False,
                           "text": f"<b>{qq['label']}</b> · {qq['months']}", "font": {"size": 12, "color": T.INK}}]
    rows = signature(prof, qq["q"])
    med_x, med_y, med_c = [], [], []
    for r in rows:
        fr = F["rows"][(qq["q"], r["e"].id)]
        med_x.append(min(max(fr["med"], lo), hi)); med_y.append(r["e"].label); med_c.append(T.INK if fr["consistent"] else T.MUTED)
    data.append({"type": "scatter", "mode": "markers", "x": med_x, "y": med_y, "name": "חציון השנים (כהה: דפוס קבוע)",
                 "marker": {"symbol": "line-ns-open", "size": 18, "color": med_c, "line": {"width": 3, "color": med_c}},
                 "hovertemplate": "%{y}: חציון %{x:.2f}<extra></extra>"})
    for y in years:
        xs, ys, txt, sym, col, size, tips = [], [], [], [], [], [], []
        for r in rows:
            fr = F["rows"][(qq["q"], r["e"].id)]
            v = next((v for v in r["vals"] if v["year"] == y), None)
            if v is None:
                continue
            fy = fr["years"][y]
            flag = "חריג" if fy["unusual"] else ("שבירה" if fy["brk"] else "")
            show = bool(flag) if highlight == "flags" else (y == highlight)
            xs.append(min(max(v["ratio"], lo), hi)); ys.append(r["e"].label)
            txt.append(f"'{str(y)[2:]}" if show else "")
            prov = v["i"] in provisional
            sym.append(("diamond" if fy["unusual"] else "square" if fy["brk"] else "circle") + ("-open" if prov else ""))
            col.append(T.year_color(y, years) if show else T.MUTED)
            size.append(11 if show else 7)
            tips.append(f"{r['e'].label}, {qq['label']} {y}: {change_text(v['ratio'])} מהרגיל של השנה" + (f" · {flag}" if flag else "") + (" · ארעי" if prov else ""))
        if xs:
            data.append({"type": "scatter", "mode": "markers+text", "x": xs, "y": ys, "text": txt,
                         "textposition": "top center", "textfont": {"size": 10, "color": T.INK2}, "name": str(y),
                         "marker": {"symbol": sym, "size": size, "color": col, "line": {"color": col, "width": 1.5}},
                         "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"})
    lay["shapes"] = [{"type": "line", "xref": "x", "yref": "paper", "x0": 1, "x1": 1, "y0": 0, "y1": 1, "line": {"color": T.AXIS, "width": 1}}]
    return {"data": data, "layout": lay}


def bubbles(items, frame, quad_labels, x_title, y_title, cat_labels, max_size, n_labels=9):
    """Change in the event quarter (x) against the mean change in the quarters after (y), both relative to the
    expected level; size = cases in the quarter before; pale = inside the normal range; hollow = few cases.
    One trace per offence character, so the legend shows and hides characters; the axes cover every bubble."""
    xs = [f[0] for f in frame] or [1]
    ys = [f[1] for f in frame] or [1]
    lo_x, hi_x = min(min(xs), 0.9) / 1.08, max(max(xs), 1.1) * 1.08
    lo_y, hi_y = min(min(ys), 0.9) / 1.08, max(max(ys), 1.1) * 1.08
    sizeref = 2.0 * max_size / (46 ** 2)
    data = []
    ranked = sorted(items, key=lambda d: (not d.get("sel"), -(abs(math.log(d["x"])) + abs(math.log(d["y"]))) * (0 if d["faint"] else 1)))
    wanted = [d for d in ranked[:n_labels]] + [d for d in ranked[n_labels:] if d.get("sel")]
    radius = {d["id"]: max(math.sqrt(2 * max(d["size"], 1) / sizeref), 4) / 2 for d in items}
    place = place_labels([(d["id"], d["x"], d["y"], d["label"], radius[d["id"]], bool(d.get("sel"))) for d in wanted], lo_x, hi_x, lo_y, hi_y)
    for cat in dict.fromkeys(d["cat"] for d in items):
        g = [d for d in items if d["cat"] == cat]
        color = T.CATEGORY.get(cat, T.CATEGORY["other"])
        data.append({
            "type": "scatter", "mode": "markers+text", "name": cat_labels.get(cat, cat_labels.get("other", "לא מסווג")), "x": [d["x"] for d in g], "y": [d["y"] for d in g],
            "text": [d["label"] if d["id"] in place else "" for d in g], "textposition": [place.get(d["id"], "top center") for d in g],
            "textfont": {"size": 11, "color": T.INK},
            "marker": {"size": [max(d["size"], 1) for d in g], "sizemode": "area", "sizeref": sizeref, "sizemin": 4,
                       "color": [("rgba(0,0,0,0)" if d["hollow"] else rgba(color, 0.28 if d["faint"] else 0.78)) for d in g],
                       "line": {"color": [rgba(color, 0.55 if d["faint"] else 1) for d in g], "width": [2 if d.get("sel") else 1 for d in g]}},
            "customdata": [d["tip"] for d in g], "hovertemplate": "%{customdata}<extra></extra>",
        })
    shapes = [
        {"type": "line", "x0": 1, "x1": 1, "y0": lo_y, "y1": hi_y, "line": {"color": T.AXIS, "width": 1}},
        {"type": "line", "x0": lo_x, "x1": hi_x, "y0": 1, "y1": 1, "line": {"color": T.AXIS, "width": 1}},
    ]
    ann = [{"x": math.log10(hi_x), "y": math.log10(hi_y), "xref": "x", "yref": "y", "text": quad_labels[0], "showarrow": False, "xanchor": "right", "yanchor": "top", "font": {"size": 11, "color": T.INK3}},
           {"x": math.log10(hi_x), "y": math.log10(lo_y), "xref": "x", "yref": "y", "text": quad_labels[1], "showarrow": False, "xanchor": "right", "yanchor": "bottom", "font": {"size": 11, "color": T.INK3}},
           {"x": math.log10(lo_x), "y": math.log10(lo_y), "xref": "x", "yref": "y", "text": quad_labels[2], "showarrow": False, "xanchor": "left", "yanchor": "bottom", "font": {"size": 11, "color": T.INK3}},
           {"x": math.log10(lo_x), "y": math.log10(hi_y), "xref": "x", "yref": "y", "text": quad_labels[3], "showarrow": False, "xanchor": "left", "yanchor": "top", "font": {"size": 11, "color": T.INK3}}]
    lay = T.base_layout(560, xaxis=_ratio_axis(x_title, lo_x, hi_x), yaxis=_ratio_axis(y_title, lo_y, hi_y), shapes=shapes, annotations=ann)
    return {"data": data, "layout": lay}


def place_labels(points, lo_x, hi_x, lo_y, hi_y, width=950, height=470, char_px=6.3, line_px=15):
    """Label positions for the bubbles (log axes), so that no two labels overlap (browser check, 8.12: with every label
    above its bubble, two close bubbles printed their labels over each other). points: (id, x, y, label, radius in px,
    must_show) in priority order. Tries above, below, right, left of the bubble; a label that fits nowhere is left out
    (the bubble keeps its hover text), unless it must show, then it takes the place with the least overlap.
    Sizes are estimates for the desktop width; returns {id: Plotly textposition}."""
    lx, ly = math.log10(lo_x), math.log10(lo_y)
    sx, sy = width / (math.log10(hi_x) - lx), height / (math.log10(hi_y) - ly)
    placed, out = [], {}

    def boxes(px, py, r, w):
        return {"top center": (px - w / 2, py + r, px + w / 2, py + r + line_px),
                "bottom center": (px - w / 2, py - r - line_px, px + w / 2, py - r),
                "middle right": (px + r + 2, py - line_px / 2, px + r + 2 + w, py + line_px / 2),
                "middle left": (px - r - 2 - w, py - line_px / 2, px - r - 2, py + line_px / 2)}

    def overlap(a, b):
        return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))

    for pid, x, y, label, r, must in points:
        px, py = (math.log10(x) - lx) * sx, (math.log10(y) - ly) * sy
        w = len(label) * char_px
        best, best_cost = None, None
        for pos, b in boxes(px, py, r, w).items():
            outside = (max(0, -b[0]) + max(0, b[2] - width) + max(0, -b[1]) + max(0, b[3] - height)) * line_px
            cost = sum(overlap(b, q) for q in placed) + outside
            if best_cost is None or cost < best_cost:
                best, best_cost = (pos, b), cost
            if cost == 0:
                break
        if best_cost == 0 or must:
            out[pid] = best[0]
            placed.append(best[1])
    return out


def trend_panel(label, periods, index_values, fit_index, banned, counts, fit_counts, color=None):
    """One offence type over the quarters: cases as an index (100 = its average) and the dashed trend line.
    Hollow points: quarters left out of the trend (events, provisional). The line takes the colour of the type's
    offence character (theme.CATEGORY), as in the rest of the dashboard."""
    color = color or T.INK
    x = [p["label"] for p in periods]
    sym = ["circle-open" if p["i"] in banned else "circle" for p in periods]
    tips = [f"{label}, {p['label']}: {counts[p['i']]:,} תיקים · קו המגמה {fit_counts[p['i']]:,.0f}" + (" · לא נכלל בחישוב המגמה" if p["i"] in banned else "") for p in periods]
    data = [
        {"type": "scatter", "mode": "lines", "x": x, "y": fit_index, "name": "קו מגמה", "line": {"color": T.INK2, "width": 1.5, "dash": "dash"}, "hoverinfo": "skip"},
        {"type": "scatter", "mode": "lines+markers", "x": x, "y": index_values, "name": label, "line": {"color": color, "width": 2.2},
         "marker": {"symbol": sym, "size": 6, "color": color}, "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
    ]
    lay = T.base_layout(170, showlegend=False, margin={"l": 36, "r": 8, "t": 8, "b": 28},
                        xaxis=T.axis(None, showgrid=False, tickvals=[p["label"] for p in periods if p["q"] == 1], ticktext=[str(p["year"]) for p in periods if p["q"] == 1],
                                     tickfont={"size": 10, "color": T.INK3}),
                        yaxis=T.axis(None, rangemode="tozero", tickfont={"size": 10, "color": T.INK3}),
                        shapes=[{"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": 100, "y1": 100, "line": {"color": T.AXIS, "width": 1, "dash": "dot"}}])
    return {"data": data, "layout": lay}

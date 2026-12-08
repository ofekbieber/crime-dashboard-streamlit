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
    return f"{(r - 1) * 100:+.0f}%"


def _ratio_axis(title, lo, hi, **extra):
    ticks = [(v, t) for v, t in zip(RATIO_TICKS, RATIO_TEXT) if lo * 0.98 <= v <= hi * 1.02]
    return T.axis(title, type="log", range=[math.log10(lo), math.log10(hi)], tickvals=[v for v, _ in ticks], ticktext=[t for _, t in ticks], **extra)


def block_matrices(pp, A, rec, years, hot=None):
    """Four small matrices, one per quarter: direction agreement between the same quarter in every two years.
    50% = what chance gives (neutral colour), green = similar, orange = different. Q1 is on the right."""
    data, ann, lay = [], [], T.base_layout(330, margin={"l": 40, "r": 16, "t": 78, "b": 40})
    lay.pop("xaxis"), lay.pop("yaxis")
    LEVEL = {"yes": "חוזר", "partial": "חוזר חלקית", "no": "לא חוזר"}
    width, gap = 0.22, 0.04
    for b, qq in enumerate(QUARTERS):
        ks = [k for k, p in enumerate(pp) if p["q"] == qq["q"]]
        labs = [f"'{str(pp[k]['year'])[2:]}" for k in ks]
        z = [[A[a][c] * 100 for c in ks] for a in ks]
        text = [[("" if a == c else f"{A[a][c] * 100:.0f}") for c in ks] for a in ks]
        ax = "" if b == 0 else str(b + 1)
        x0 = 1 - (b + 1) * width - b * gap
        lay["xaxis" + ax] = T.axis(None, domain=[x0, x0 + width], anchor="y" + ax, showgrid=False, tickfont={"size": 11, "color": T.INK2}, side="bottom")
        lay["yaxis" + ax] = T.axis(None, domain=[0, 1], anchor="x" + ax, showgrid=False, autorange="reversed", tickfont={"size": 11, "color": T.INK2})
        mark = [[(hot and {pp[a]["i"], pp[c]["i"]} == set(hot)) for c in ks] for a in ks]
        data.append({"type": "heatmap", "z": z, "x": labs, "y": labs, "xaxis": "x" + ax, "yaxis": "y" + ax, "zmin": 0, "zmax": 100,
                     "colorscale": T.diverging_scale(), "showscale": b == 0, "xgap": 2, "ygap": 2, "text": text, "texttemplate": "%{text}",
                     "textfont": {"size": 11},
                     "colorbar": {"title": {"text": "התאמת<br>כיוון"}, "ticksuffix": "%", "thickness": 10, "len": 0.9, "x": -0.06, "tickvals": [0, 25, 50, 75, 100]},
                     "hovertemplate": qq["label"] + " %{y} מול %{x}: %{z:.0f}% מהעבירות זזו לאותו כיוון<extra></extra>"})
        r = rec[b]
        ann.append({"xref": "paper", "yref": "paper", "x": x0 + width / 2, "y": 1.2, "showarrow": False, "xanchor": "center",
                    "text": f"<b>{qq['label']}</b> · {qq['months']}<br>{LEVEL[r['level']]} · ממוצע {r['obs'] * 100:.0f}%",
                    "font": {"size": 12, "color": T.INK if r["level"] != "no" else T.INK3}})
        for i, a in enumerate(ks):
            for j, c in enumerate(ks):
                if mark[i][j]:
                    lay.setdefault("shapes", []).append({"type": "rect", "xref": "x" + ax, "yref": "y" + ax, "x0": j - 0.5, "x1": j + 0.5, "y0": i - 0.5, "y1": i + 0.5,
                                                         "line": {"color": T.INK, "width": 2}})
    lay["annotations"] = ann
    return {"data": data, "layout": lay}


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


def quarter_panels(F, prof, years, highlight="flags", provisional=()):
    """Per quarter, per offence character: one dot per year = its share of the quarter's records relative to its
    usual share that year; the bar = the median over the years (dark when every year is on the same side)."""
    from ..q3_metrics import signature
    data, lay = [], T.base_layout(560, margin={"l": 16, "r": 118, "t": 60, "b": 40}, showlegend=True)
    lay.pop("xaxis"), lay.pop("yaxis")
    cats = [e.label for e in prof["ents"]]
    allr = [abs(math.log(v["ratio"])) for q in (1, 2, 3, 4) for r in signature(prof, q) for v in r["vals"]]
    lim = max(1.15, min(2.0, math.exp(sorted(allr)[int(0.9 * (len(allr) - 1))]) * 1.1)) if allr else 1.25
    lo, hi = 1 / lim, lim
    ann = []
    shown_years = set()
    for b, qq in enumerate(QUARTERS):
        ax = "" if b == 0 else str(b + 1)
        x0 = 1 - (b + 1) * 0.235 - b * 0.02
        lay["xaxis" + ax] = _ratio_axis(None, lo, hi, domain=[x0, x0 + 0.235], anchor="y" + ax, tickfont={"size": 10, "color": T.INK2})
        lay["yaxis" + ax] = T.axis(None, anchor="x" + ax, showticklabels=(b == 0), autorange="reversed", showgrid=True, gridcolor=T.WASH,
                                   categoryorder="array", categoryarray=cats, side="right")
        ann.append({"xref": "paper", "yref": "paper", "x": x0 + 0.1175, "y": 1.07, "showarrow": False, "text": f"<b>{qq['label']}</b> · {qq['months']}",
                    "font": {"size": 12, "color": T.INK}})
        rows = signature(prof, qq["q"])
        med_x, med_y, med_c = [], [], []
        for r in rows:
            fr = F["rows"][(qq["q"], r["e"].id)]
            med_x.append(min(max(fr["med"], lo), hi)); med_y.append(r["e"].label); med_c.append(T.INK if fr["consistent"] else T.MUTED)
        data.append({"type": "scatter", "mode": "markers", "x": med_x, "y": med_y, "xaxis": "x" + ax, "yaxis": "y" + ax, "showlegend": b == 0,
                     "name": "חציון השנים (כהה: דפוס קבוע)", "marker": {"symbol": "line-ns-open", "size": 18, "color": med_c, "line": {"width": 3, "color": med_c}},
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
                data.append({"type": "scatter", "mode": "markers+text", "x": xs, "y": ys, "xaxis": "x" + ax, "yaxis": "y" + ax, "text": txt,
                             "textposition": "top center", "textfont": {"size": 10, "color": T.INK2}, "name": str(y), "legendgroup": str(y),
                             "showlegend": b == 0 and y not in shown_years,
                             "marker": {"symbol": sym, "size": size, "color": col, "line": {"color": col, "width": 1.5}},
                             "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"})
                shown_years.add(y)
        lay.setdefault("shapes", []).append({"type": "line", "xref": "x" + ax, "yref": "paper", "x0": 1, "x1": 1, "y0": 0, "y1": 1, "line": {"color": T.AXIS, "width": 1}})
    lay["annotations"] = ann
    lay["legend"] = {"orientation": "h", "yanchor": "top", "y": -0.06, "xanchor": "right", "x": 1, "font": {"size": 11}}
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
    ranked = sorted(items, key=lambda d: -(abs(math.log(d["x"])) + abs(math.log(d["y"]))) * (0 if d["faint"] else 1))
    label_ids = {d["id"] for d in ranked[:n_labels]} | {d["id"] for d in items if d.get("sel")}
    for cat in dict.fromkeys(d["cat"] for d in items):
        g = [d for d in items if d["cat"] == cat]
        color = T.CATEGORY.get(cat, T.CATEGORY["other"])
        data.append({
            "type": "scatter", "mode": "markers+text", "name": cat_labels.get(cat, cat_labels.get("other", "לא מסווג")), "x": [d["x"] for d in g], "y": [d["y"] for d in g],
            "text": [d["label"] if d["id"] in label_ids else "" for d in g], "textposition": "top center", "textfont": {"size": 11, "color": T.INK},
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


def trend_panel(label, periods, index_values, fit_index, banned, counts, fit_counts):
    """One offence type over the quarters: cases as an index (100 = its average) and the dashed trend line.
    Hollow points: quarters left out of the trend (events, provisional)."""
    x = [p["label"] for p in periods]
    sym = ["circle-open" if p["i"] in banned else "circle" for p in periods]
    tips = [f"{label}, {p['label']}: {counts[p['i']]:,} תיקים · קו המגמה {fit_counts[p['i']]:,.0f}" + (" · לא נכלל בחישוב המגמה" if p["i"] in banned else "") for p in periods]
    data = [
        {"type": "scatter", "mode": "lines", "x": x, "y": fit_index, "name": "קו מגמה", "line": {"color": T.EVENT, "width": 1.5, "dash": "dash"}, "hoverinfo": "skip"},
        {"type": "scatter", "mode": "lines+markers", "x": x, "y": index_values, "name": label, "line": {"color": T.INK, "width": 2},
         "marker": {"symbol": sym, "size": 6, "color": T.INK}, "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>"},
    ]
    lay = T.base_layout(170, showlegend=False, margin={"l": 36, "r": 8, "t": 8, "b": 28},
                        xaxis=T.axis(None, showgrid=False, tickvals=[p["label"] for p in periods if p["q"] == 1], ticktext=[str(p["year"]) for p in periods if p["q"] == 1],
                                     tickfont={"size": 10, "color": T.INK3}),
                        yaxis=T.axis(None, rangemode="tozero", tickfont={"size": 10, "color": T.INK3}),
                        shapes=[{"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": 100, "y1": 100, "line": {"color": T.AXIS, "width": 1, "dash": "dot"}}])
    return {"data": data, "layout": lay}

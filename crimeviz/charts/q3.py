"""Figures for research question 3 (crime over time), as Plotly figure dictionaries."""
from __future__ import annotations

import math

from .. import theme as T
from ..q3_metrics import QUARTERS
from .q1 import rgba

RATIO_TICKS = [0.125, 0.25, 1 / 3, 0.5, 2 / 3, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 2, 3, 4, 8]
RATIO_TEXT = ["−88%", "−75%", "−67%", "−50%", "−33%", "−20%", "−10%", "0", "+10%", "+25%", "+50%", "×2", "×3", "×4", "×8"]


def change_text(r):
    if r is None:
        return "—"
    if r >= 1.995:
        return f"פי\u00a0{r:.1f}"   # no-break space: "פי 3.4" never splits across lines
    # the typographic minus, as on the ratio axes (RATIO_TEXT), so a value reads the same in a tooltip and on an axis
    return T.ltr(f"{(r - 1) * 100:+.0f}%".replace("-", "−"))


def _ratio_axis(title, lo, hi, **extra):
    """Log axis of ratios. Ticks are taken outward from 1 and skipped when closer than a tenth of the range to the
    last one, so the labels around 1 do not crowd."""
    inside = [(v, t) for v, t in zip(RATIO_TICKS, RATIO_TEXT) if lo * 0.98 <= v <= hi * 1.02]
    gap = (math.log10(hi) - math.log10(lo)) / 10
    ticks = [(1, "כצפוי")] if lo <= 1 <= hi else []   # 0 = exactly as expected
    for side in (sorted([p for p in inside if p[0] > 1]), sorted([p for p in inside if p[0] < 1], reverse=True)):
        last = 0.0
        for v, t in side:
            if abs(math.log10(v)) - last >= gap:
                ticks.append((v, t)); last = abs(math.log10(v))
    ticks.sort()
    return T.axis(title, type="log", range=[math.log10(lo), math.log10(hi)], tickvals=[v for v, _ in ticks], ticktext=[t for _, t in ticks], **extra)


def block_matrix(pp, A, mean_agree, b):
    """One quarter's small matrix: direction agreement between that quarter in every two years. 50% = what chance
    gives (neutral colour), red = similar, blue = different. The page draws the shared colour key once."""
    qq = QUARTERS[b]
    ks = [k for k, p in enumerate(pp) if p["q"] == qq["q"]]
    labs = [f"'{str(pp[k]['year'])[2:]}" for k in ks]
    z = [[A[a][c] * 100 for c in ks] for a in ks]
    text = [[("" if a == c else f"{A[a][c] * 100:.0f}") for c in ks] for a in ks]
    # category axes: Plotly would read labels such as '21 as numbers
    lay = T.base_layout(300, margin={"l": 36, "r": 8, "t": 58, "b": 30},
                        xaxis=T.axis(None, showgrid=False, tickfont={"size": 11, "color": T.INK2}, side="bottom", type="category"),
                        yaxis=T.axis(None, showgrid=False, autorange="reversed", tickfont={"size": 11, "color": T.INK2}, type="category"))
    trace = {"type": "heatmap", "z": z, "x": labs, "y": labs, "zmin": 0, "zmax": 100, "colorscale": T.diverging_scale(), "showscale": False,
             "xgap": 2, "ygap": 2, "text": text, "texttemplate": "%{text}", "textfont": {"size": 11},
             # full years in the tooltip: '21 is a data value, which the right-to-left layer does not isolate
             "customdata": [[[pp[a]["year"], pp[c]["year"]] for c in ks] for a in ks],
             "hovertemplate": "<b>" + qq["label"] + ": %{customdata[0]} מול %{customdata[1]}</b><br>%{z:.0f}% מסוגי העבירה זזו לאותו כיוון<extra></extra>"}
    lay["annotations"] = [{"xref": "paper", "yref": "paper", "x": 0.5, "y": 1.04, "yanchor": "bottom", "showarrow": False, "xanchor": "center",
                           "text": f"<b>{qq['label']}</b> · {qq['months']}<br>דמיון ממוצע {mean_agree * 100:.0f}%",
                           "font": {"size": 12, "color": T.INK}}]
    return {"data": [trace], "layout": lay}


def full_matrix(pp, A):
    """Every pair of quarters, ordered by quarter and then year, so each square along the diagonal (between the
    lines) is one quarter in the different years. Same colours as the small matrices."""
    order = sorted(range(len(pp)), key=lambda k: (pp[k]["q"], pp[k]["year"]))
    labs = [f"Q{pp[k]['q']} {pp[k]['year']}" for k in order]
    n = len(order)
    z = [[A[a][c] * 100 for c in order] for a in order]
    trace = {"type": "heatmap", "z": z, "x": labs, "y": labs, "zmin": 0, "zmax": 100, "colorscale": T.diverging_scale(), "showscale": False,
             "xgap": 1, "ygap": 1,
             "customdata": [[[T.ltr(labs[i]), T.ltr(labs[j])] for j in range(n)] for i in range(n)],
             "hovertemplate": "<b>%{customdata[0]} מול %{customdata[1]}</b><br>%{z:.0f}% מסוגי העבירה זזו לאותו כיוון<extra></extra>"}
    lay = T.base_layout(640, margin={"l": 70, "r": 10, "t": 10, "b": 70},
                        xaxis=T.axis(None, showgrid=False, tickangle=-45, tickfont={"size": 10}, type="category"),
                        yaxis=T.axis(None, showgrid=False, autorange="reversed", tickfont={"size": 10}, type="category"))
    # lines between the quarter blocks, so the same-quarter squares along the diagonal stand out
    cuts = [i for i in range(1, n) if pp[order[i]]["q"] != pp[order[i - 1]]["q"]]
    line = {"color": T.INK, "width": 1.2}
    lay["shapes"] = [{"type": "line", "xref": "x", "yref": "y", "x0": c - 0.5, "x1": c - 0.5, "y0": -0.5, "y1": n - 0.5, "line": line} for c in cuts] + \
                    [{"type": "line", "xref": "x", "yref": "y", "y0": c - 0.5, "y1": c - 0.5, "x0": -0.5, "x1": n - 0.5, "line": line} for c in cuts]
    return {"data": [trace], "layout": lay}


LIMITS = (1.1, 1.15, 1.25, 1.5, 2.0)
COVER = 0.75


def quarter_range(prof):
    """One x range shared by the four quarter panels: the first of LIMITS that covers COVER of the values, else 2.
    Values beyond it are drawn as an arrow at the edge; the tooltip keeps the exact value. Returns (1/limit, limit)."""
    from ..q3_metrics import signature
    devs = sorted(abs(math.log(v["ratio"])) for q in (1, 2, 3, 4) for r in signature(prof, q) for v in r["vals"])
    if not devs:
        return 1 / 1.25, 1.25
    pos = COVER * (len(devs) - 1)
    qv = devs[int(pos)] + (devs[min(int(pos) + 1, len(devs) - 1)] - devs[int(pos)]) * (pos - int(pos))
    lim = next((L for L in LIMITS if math.log(L) >= qv), 2.0)
    return 1 / lim, lim


def _rgba(hex_, a):
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def quarter_panel(F, prof, years, b, lo, hi, provisional=(), strip_px=170):
    """One quarter: a row per offence character; in each row a
    zero line at "usual", a grey line from the lowest to the highest year, and a bar from "usual" to the median of the
    years, red above and blue below (solid when every year is on the same side, faint otherwise). One dot per year:
    the unusual years and pattern breaks in their year colour with a short label above, the rest small and grey.
    Unusual = dark ring, pattern break = ring with a gap; a provisional quarter is hollow;
    a value beyond the axis is an arrow at the edge. The bold row labels are the consistent rows.
    One figure per quarter, inside a card drawn by the page; the legend is drawn once by the page."""
    from ..q3_metrics import signature
    qq = QUARTERS[b]
    rows = signature(prof, qq["q"])
    labels = [r["e"].label for r in rows]
    row = {lab: i for i, lab in enumerate(labels)}
    L0, L1 = math.log10(lo), math.log10(hi)
    pad = (L1 - L0) * 0.08
    to_px = lambda r: (math.log10(min(max(r, lo), hi)) - L0) / (L1 - L0) * strip_px
    strong = {r["e"].label: F["rows"][(qq["q"], r["e"].id)]["consistent"] for r in rows}
    ticktext = [(f"<b>{lab}</b>" if strong[lab] else f'<span style="color:{T.INK2}">{lab}</span>') for lab in labels]
    lay = T.base_layout(36 * len(rows) + 34, margin={"l": 16, "r": 4, "t": 28, "b": 6}, showlegend=False,
                        xaxis=T.axis(None, type="log", range=[L0 - pad, L1 + pad], side="top", showgrid=False, zeroline=False, showline=False,
                                     tickvals=[lo, math.sqrt(lo), 1, math.sqrt(hi), hi],
                                     ticktext=[change_text(lo), change_text(math.sqrt(lo)), "רגיל", change_text(math.sqrt(hi)), change_text(hi)], ticks="",
                                     tickfont={"size": 10.5, "color": T.INK3}, fixedrange=True),
                        yaxis=T.axis(None, type="linear", autorange=False, range=[len(rows) - 0.45, -0.75], showgrid=False, zeroline=False, showline=False,
                                     tickvals=list(range(len(rows))), ticktext=ticktext, side="right", ticks="", tickfont={"size": 12, "color": T.INK},
                                     fixedrange=True))
    data = []
    # grey range line per row (lowest to highest year)
    xs, ys = [], []
    for r in rows:
        v = [min(max(x["ratio"], lo), hi) for x in r["vals"]]
        xs += [min(v), max(v), None]
        ys += [row[r["e"].label], row[r["e"].label], None]
    data.append({"type": "scatter", "mode": "lines", "x": xs, "y": ys, "line": {"color": T.AXIS, "width": 2}, "hoverinfo": "skip"})
    # median bars: from usual to the median, four classes (up / down x solid / faint)
    for up in (True, False):
        for solid in (True, False):
            xs, ys, tips = [], [], []
            for r in rows:
                fr = F["rows"][(qq["q"], r["e"].id)]
                if (fr["med"] >= 1) != up or bool(fr["consistent"]) != solid:
                    continue
                m = min(max(fr["med"], lo), hi)
                tip = T.rtl(f"{r['e'].label}, {qq['label']}: חציון השנים {change_text(fr['med'])}") + ("<br>" + T.rtl("דפוס קבוע: כל השנים באותו צד") if solid else "")
                xs += [1, m, None]; ys += [row[r["e"].label], row[r["e"].label], None]; tips += [tip, tip, None]
            if xs:
                data.append({"type": "scatter", "mode": "lines", "x": xs, "y": ys, "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>",
                             "line": {"color": _rgba(T.UP if up else T.DOWN, 1 if solid else 0.35), "width": 6}})
    # dots: grey years first, highlighted years on top
    groups = {"muted": [], "show": []}
    labels_at = {lab: [] for lab in labels}
    for r in rows:
        fr = F["rows"][(qq["q"], r["e"].id)]
        for v in r["vals"]:
            y = v["year"]
            if y not in years:
                continue
            fy = fr["years"][y]
            flag = "unusual" if fy["unusual"] else ("break" if fy["brk"] else None)
            show = bool(flag)   # only the unusual years and the pattern breaks are coloured and labelled
            prov = v["i"] in provisional
            off = 1 if v["ratio"] > hi else (-1 if v["ratio"] < lo else 0)
            word = {"unusual": " · חריג", "break": " · שבירת דפוס"}.get(fy["unusual"] and "unusual" or (fy["brk"] and "break") or "", "")
            tip = T.rtl(f"{r['e'].label}, {qq['label']} {y}: {change_text(v['ratio'])} מהרגיל של השנה" + word + (" · ארעי" if prov else "") + (" · מחוץ לציר" if off else ""))
            groups["show" if show else "muted"].append({"x": hi if off > 0 else (lo if off < 0 else v["ratio"]), "y": row[r["e"].label], "year": y,
                                                         "flag": flag, "prov": prov, "off": off, "tip": tip})
            if show:
                labels_at[r["e"].label].append((to_px(v["ratio"]), f"'{str(y)[2:]}", v["ratio"]))
    for kind in ("muted", "show"):
        g = groups[kind]
        if not g:
            continue
        if kind == "show":
            # a ring with a gap for a pattern break: a thin dark circle a little larger than the dot, drawn under it
            br = [d for d in g if d["flag"] == "break" and not d["off"]]
            if br:
                data.append({"type": "scatter", "mode": "markers", "x": [d["x"] for d in br], "y": [d["y"] for d in br], "hoverinfo": "skip",
                             "marker": {"symbol": "circle-open", "size": 15, "color": T.INK, "line": {"width": 1.3, "color": T.INK}}})
        sym, size, fill, line_c, line_w = [], [], [], [], []
        for d in g:
            c = T.MUTED if kind == "muted" else T.year_color(d["year"], years)
            base = "triangle-right" if d["off"] > 0 else ("triangle-left" if d["off"] < 0 else "circle")
            sym.append(base)
            size.append((11 if d["off"] else 6) if kind == "muted" else (14 if d["off"] else 10))
            fill.append(T.SURFACE if d["prov"] else (_rgba(c, 0.6) if kind == "muted" else c))
            if d["flag"] == "unusual":
                line_c.append(T.INK); line_w.append(1.8)
            elif d["flag"] == "break":
                line_c.append(T.SURFACE); line_w.append(1.5)
            else:
                line_c.append(c if d["prov"] else T.SURFACE); line_w.append(1.6 if d["prov"] else (0.5 if kind == "muted" else 1))
        data.append({"type": "scatter", "mode": "markers", "x": [d["x"] for d in g], "y": [d["y"] for d in g], "customdata": [d["tip"] for d in g],
                     "hovertemplate": "%{customdata}<extra></extra>",
                     "marker": {"symbol": sym, "size": size, "color": fill, "line": {"color": line_c, "width": line_w}, "opacity": 1}})
    # year labels above the highlighted dots; labels closer than 16 px are merged into one
    tx, ty, tt = [], [], []
    for lab, items in labels_at.items():
        merged = []
        for px, t, ratio in sorted(items):
            if merged and px - merged[-1]["x1"] < 16:
                merged[-1]["t"] += " " + t; merged[-1]["x1"] = px; merged[-1]["r1"] = ratio
            else:
                merged.append({"x0": px, "x1": px, "t": t, "r0": ratio, "r1": ratio})
        for m in merged:
            mid = math.sqrt(min(max(m["r0"], lo), hi) * min(max(m["r1"], lo), hi))
            tx.append(min(max(mid, lo * 1.04), hi / 1.04)); ty.append(row[lab] - 0.42); tt.append(m["t"])
    if tx:
        data.append({"type": "scatter", "mode": "text", "x": tx, "y": ty, "text": tt, "textposition": "middle center", "hoverinfo": "skip",
                     "textfont": {"size": 10, "color": T.INK2}})
    lay["shapes"] = [{"type": "line", "xref": "x", "yref": "paper", "x0": v, "x1": v, "y0": 0, "y1": 1, "line": {"color": T.LINE, "width": 1, "dash": "dot"}, "layer": "below"}
                     for v in (lo, math.sqrt(lo), math.sqrt(hi), hi)] + \
                    [{"type": "line", "xref": "x", "yref": "paper", "x0": 1, "x1": 1, "y0": 0, "y1": 1, "line": {"color": T.AXIS, "width": 1.5}, "layer": "below"}]
    return {"data": data, "layout": lay}


def bubbles(items, frame, quad_labels, x_title, y_title, cat_labels, max_size, n_labels=9, side_labels=None):
    """Change in the event quarter (x) against the mean change in the quarters after (y), both relative to the
    expected level; size = records in the quarter before; pale = inside the normal range; hollow = few records.
    side_labels: what each end of the two centre lines means, as (left, right, bottom, top).
    One trace per offence character, so the legend shows and hides characters; the axes cover every bubble."""
    xs = [f[0] for f in frame] or [1]
    ys = [f[1] for f in frame] or [1]
    # symmetric in log terms around "expected", so the axes cross in the middle; the ranges cover every bubble
    mx = max(max(xs), 1 / min(xs), 1.1) * 1.08
    my = max(max(ys), 1 / min(ys), 1.1) * 1.08
    lo_x, hi_x, lo_y, hi_y = 1 / mx, mx, 1 / my, my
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
    if side_labels:
        # what each end of each axis means, written outside the plot at the ends of the axes: under the left and
        # right ends of the x axis (a row below its tick labels and title), and beside the bottom and top of the y axis
        left, right, bottom, top = side_labels
        side = {"showarrow": False, "xref": "paper", "yref": "paper", "font": {"size": 12, "color": T.INK2}}
        ann += [dict(side, x=0, y=0, text=f"<b>{left}</b>", xanchor="left", yanchor="top", yshift=-50),
                dict(side, x=1, y=0, text=f"<b>{right}</b>", xanchor="right", yanchor="top", yshift=-50),
                dict(side, x=0, y=0, text=f"<b>{bottom}</b>", xanchor="right", yanchor="bottom", xshift=-40, textangle=-90),
                dict(side, x=0, y=1, text=f"<b>{top}</b>", xanchor="right", yanchor="top", xshift=-40, textangle=-90)]
    lay = T.base_layout(600, xaxis=_ratio_axis(x_title, lo_x, hi_x), yaxis=_ratio_axis(y_title, lo_y, hi_y), shapes=shapes, annotations=ann)
    # the legend above the plot, clear of the corner labels; room below and left for the axis-end labels
    lay["margin"] = dict(lay["margin"], t=64, **({"b": 84, "l": 64} if side_labels else {}))
    lay["legend"] = dict(lay["legend"], y=1.06)
    return {"data": data, "layout": lay}


def place_labels(points, lo_x, hi_x, lo_y, hi_y, width=950, height=470, char_px=6.3, line_px=15):
    """Label positions for the bubbles (log axes), so that no two labels overlap. points: (id, x, y, label, radius in px,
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


def trend_panel(label, periods, index_values, fit_index, banned, counts, fit_counts, color=None, events=None):
    """One offence type over the quarters: cases as an
    index (100 = its average over the complete quarters, a solid reference line), the dashed trend line, y from zero
    so that rises and falls keep their true size, a separator and a label for every year, and a crosshair with the
    cases and the trend value. Hollow points: quarters left out of the trend (events and the provisional quarter);
    the event quarters also get a light band, so the jumps they explain are easy to place; the provisional quarter is
    joined with a dashed segment. The line takes the colour of the type's offence character; the trend line is dark
    grey and dashed.
    events: {period index: event label}."""
    color = color or T.INK
    events = events or {}
    n = len(periods)
    x = list(range(n))
    hollow = [p["i"] in banned or p["provisional"] for p in periods]
    last_firm = max(k for k, p in enumerate(periods) if not p["provisional"])
    # at most three lines: the quarter, the counts, and one line for an event, provisional or excluded quarter
    extra = lambda p: " · ".join(([events[p["i"]]] if p["i"] in events else []) + (["רבעון ארעי"] if p["provisional"] else [])
                                 + (["לא נכלל בחישוב המגמה"] if p["i"] in banned else []))
    tips = ["<br>".join(T.rtl(t) for t in [f"<b>{label}</b> · {p['label']}", f"תיקים בפועל: {counts[p['i']]:,} · לפי קו המגמה: {fit_counts[p['i']]:,.0f}"]
                        + ([extra(p)] if extra(p) else [])) for p in periods]
    firm = lambda vals: [v if k <= last_firm else None for k, v in enumerate(vals)]
    data = [
        {"type": "scatter", "mode": "lines+markers", "x": x, "y": firm(fit_index), "name": "קו מגמה", "hoverinfo": "skip",
         "line": {"color": T.INK2, "width": 1.5, "dash": "dash"},
         "marker": {"size": 4, "color": [T.SURFACE if h else T.INK2 for h in hollow[:last_firm + 1]] + [T.SURFACE] * (n - last_firm - 1),
                    "line": {"color": T.INK2, "width": 1}}},
    ]
    if last_firm < n - 1:
        data.append({"type": "scatter", "mode": "lines", "x": x[last_firm:], "y": index_values[last_firm:], "hoverinfo": "skip",
                     "line": {"color": color, "width": 1.5, "dash": "dot"}})
    data.append({"type": "scatter", "mode": "lines+markers", "x": x, "y": firm(index_values) if last_firm < n - 1 else index_values, "name": label,
                 "line": {"color": color, "width": 2.2}, "hoverinfo": "skip",
                 "marker": {"size": 6, "color": [T.SURFACE if h else color for h in hollow], "line": {"color": color, "width": 1.5}}})
    # one invisible point per quarter carries the tooltip, provisional quarter included
    data.append({"type": "scatter", "mode": "markers", "x": x, "y": index_values, "customdata": tips, "hovertemplate": "%{customdata}<extra></extra>",
                 "marker": {"size": 14, "color": "rgba(0,0,0,0)"}, "showlegend": False})
    years = []
    for k, p in enumerate(periods):
        if not years or years[-1][0] != p["year"]:
            years.append([p["year"], k, k])
        else:
            years[-1][2] = k
    top = max([v for v in list(index_values) + list(fit_index) if v is not None] + [100])
    shapes = [{"type": "rect", "xref": "x", "yref": "paper", "x0": k - 0.5, "x1": k + 0.5, "y0": 0, "y1": 1, "fillcolor": _rgba(T.EVENT, 0.07),
               "line": {"width": 0}, "layer": "below"} for k, p in enumerate(periods) if p["i"] in events]
    shapes += [{"type": "line", "xref": "x", "yref": "paper", "x0": a - 0.5, "x1": a - 0.5, "y0": 0, "y1": 1, "line": {"color": T.LINE, "width": 1, "dash": "dot"},
                "layer": "below"} for _, a, _ in years[1:]]
    shapes.append({"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": 100, "y1": 100, "line": {"color": T.AXIS, "width": 1.3}, "layer": "below"})
    lay = T.base_layout(220, showlegend=False, margin={"l": 38, "r": 8, "t": 8, "b": 24}, hovermode="closest",
                        xaxis=T.axis(None, showgrid=False, zeroline=False, showline=False, range=[-0.6, n - 0.4], fixedrange=True,
                                     tickvals=[(a + b) / 2 for _, a, b in years], ticktext=[str(y) for y, _, _ in years], ticks="",
                                     tickfont={"size": 10, "color": T.INK2}, showspikes=True, spikemode="across", spikesnap="data",
                                     spikecolor=T.INK3, spikethickness=1, spikedash="solid"),
                        yaxis=T.axis(None, range=[0, top * 1.08], showgrid=True, gridcolor=T.WASH, zeroline=False, showline=False, nticks=5,
                                     tickfont={"size": 9.5, "color": T.INK3}, fixedrange=True),
                        shapes=shapes)
    return {"data": data, "layout": lay}

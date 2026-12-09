"""
plotly_schema.py — a strict check of the figure dictionaries against the Plotly attributes this project uses
(names taken from the Plotly reference). Plotly is not available in the test environment, so a misspelt attribute
would otherwise surface only at run time; this catches it in the tests. Unknown keys fail the test.
"""
import re

COMMON = {"type", "name", "x", "y", "text", "customdata", "hovertemplate", "hoverinfo", "showlegend", "legendgroup", "visible",
          "xaxis", "yaxis", "marker", "line", "mode", "textposition", "textfont", "opacity", "hoverlabel", "uid"}
TRACE = {
    "bar": COMMON | {"orientation", "width", "offset", "base", "texttemplate", "error_y", "error_x"},
    "scatter": COMMON | {"error_y", "error_x", "fill", "fillcolor", "connectgaps"},
    "box": COMMON | {"boxpoints", "jitter", "pointpos", "fillcolor", "quartilemethod", "boxmean", "notched", "whiskerwidth", "hoveron"},
    "violin": COMMON | {"box", "meanline", "points", "pointpos", "jitter", "spanmode", "fillcolor", "hoveron", "side", "scalemode", "bandwidth", "width"},
    "heatmap": {"type", "z", "x", "y", "zmin", "zmax", "zmid", "colorscale", "showscale", "colorbar", "text", "texttemplate", "textfont", "xgap", "ygap",
                "hovertemplate", "reversescale", "xaxis", "yaxis", "name", "customdata", "hoverongaps"},
    "sankey": {"type", "arrangement", "node", "link", "valueformat", "valuesuffix", "orientation", "domain", "textfont", "hoverlabel", "name"},
    "scattermap": {"type", "lat", "lon", "mode", "marker", "text", "customdata", "hovertemplate", "hoverinfo", "name", "showlegend", "visible", "below",
                   "legendgroup", "textposition", "textfont", "line", "subplot", "opacity"},
}
NESTED = {
    "marker": {"color", "size", "symbol", "opacity", "line", "colorscale", "cmin", "cmax", "colorbar", "sizemode", "sizeref", "sizemin", "showscale", "reversescale"},
    "line": {"color", "width", "dash", "shape"},
    "error_y": {"type", "symmetric", "array", "arrayminus", "color", "thickness", "width", "visible"},
    "box": {"visible", "width", "fillcolor", "line"},
    "meanline": {"visible", "color", "width"},
    "colorbar": {"title", "thickness", "len", "tickvals", "ticktext", "ticksuffix", "x", "y", "xanchor", "yanchor", "orientation", "outlinewidth"},
    "node": {"label", "color", "pad", "thickness", "line", "customdata", "hovertemplate", "x", "y", "align"},
    "link": {"source", "target", "value", "color", "customdata", "hovertemplate", "label"},
    "textfont": {"family", "size", "color", "weight"},
    "font": {"family", "size", "color", "weight"},
    "title": {"text", "font", "side"},
    "hoverlabel": {"bgcolor", "bordercolor", "font", "align", "namelength"},
}
LAYOUT = {"height", "width", "margin", "paper_bgcolor", "plot_bgcolor", "font", "hoverlabel", "legend", "separators", "barmode", "bargap", "bargroupgap",
          "violinmode", "showlegend", "annotations", "shapes", "map", "title", "hovermode", "dragmode", "uirevision"}
AXIS = {"title", "gridcolor", "linecolor", "zeroline", "zerolinecolor", "tickfont", "automargin", "type", "range", "tickvals", "ticktext", "rangemode",
        "domain", "anchor", "categoryorder", "categoryarray", "ticksuffix", "showgrid", "autorange", "side", "tickangle", "showticklabels", "tickformat",
        "matches", "dtick", "showline", "mirror", "fixedrange", "ticks", "showspikes", "spikemode", "spikesnap", "spikecolor",
        "spikethickness", "spikedash", "nticks", "tickmode"}
LEGEND = {"orientation", "yanchor", "y", "xanchor", "x", "font", "bgcolor", "bordercolor", "borderwidth", "traceorder", "title"}
ANNOTATION = {"x", "y", "xref", "yref", "text", "showarrow", "xanchor", "yanchor", "font", "align", "bgcolor", "xshift", "yshift", "borderpad"}
SHAPE = {"type", "xref", "yref", "x0", "x1", "y0", "y1", "line", "fillcolor", "layer", "opacity"}
MAP = {"style", "center", "zoom", "bearing", "pitch", "bounds", "layers"}
MARGIN = {"l", "r", "t", "b", "pad", "autoexpand"}
ENUMS = {
    "mode": re.compile(r"^(lines|markers|text)(\+(lines|markers|text))*$|^none$"),
    "symbol": {"circle", "circle-open", "diamond", "diamond-open", "square", "square-open", "line-ns-open", "line-ns", "triangle-right", "triangle-left"},
    "boxpoints": {"all", "outliers", "suspectedoutliers", False},
    "points": {"all", "outliers", "suspectedoutliers", False},
    "spanmode": {"soft", "hard", "manual"},
    "quartilemethod": {"linear", "exclusive", "inclusive"},
    "axis_type": {"-", "linear", "log", "date", "category", "multicategory"},
    "map_style": {"basic", "carto-darkmatter", "carto-darkmatter-nolabels", "carto-positron", "carto-positron-nolabels", "carto-voyager",
                  "carto-voyager-nolabels", "dark", "light", "open-street-map", "outdoors", "satellite", "satellite-streets", "streets", "white-bg"},
    "textposition": {"top left", "top center", "top right", "middle left", "middle center", "middle right", "bottom left", "bottom center", "bottom right", "inside", "outside", "auto", "none"},
}


def _keys(obj, allowed, where, errors):
    for k in obj:
        if k not in allowed:
            errors.append(f"{where}: unknown attribute '{k}'")


def _nested(obj, where, errors):
    for k, v in obj.items():
        if k in NESTED and isinstance(v, dict):
            _keys(v, NESTED[k], f"{where}.{k}", errors)
            _nested(v, f"{where}.{k}", errors)


_NUMLIKE = re.compile(r"^\s*['\"%,$#\s]*[-+]?\d[\d,]*(\.\d+)?['\"%,$#\s]*$")


def _numeric_labels(errors, fig):
    """Text labels that Plotly would read as numbers ("'21", "3", "1,000") put the trace on a numeric axis unless the
    axis is a category axis; shapes or annotations placed by position then land somewhere else (8.12)."""
    lay = fig.get("layout", {})
    for i, tr in enumerate(fig.get("data", [])):
        if tr.get("type") not in ("scatter", "bar", "heatmap", "box", "violin"):
            continue
        for axis in ("x", "y"):
            vals = [v for v in (tr.get(axis) or []) if v is not None] if isinstance(tr.get(axis), (list, tuple)) else []
            if vals and all(isinstance(v, str) for v in vals) and all(_NUMLIKE.match(v) for v in vals):
                ref = tr.get(axis + "axis", axis)
                name = axis + "axis" + ref[1:]
                if (lay.get(name) or {}).get("type") != "category":
                    errors.append(f"trace {i}: {axis} labels look like numbers ({vals[:3]}) but {name} is not type 'category'")


def check(fig):
    """Return a list of problems (empty = valid as far as this schema knows)."""
    errors = []
    _numeric_labels(errors, fig)
    if set(fig) - {"data", "layout"}:
        errors.append(f"figure: unknown keys {set(fig) - {'data', 'layout'}}")
    for i, tr in enumerate(fig.get("data", [])):
        t = tr.get("type")
        if t not in TRACE:
            errors.append(f"trace {i}: unknown type {t}")
            continue
        _keys(tr, TRACE[t], f"trace {i} ({t})", errors)
        _nested(tr, f"trace {i} ({t})", errors)
        if "mode" in tr and not ENUMS["mode"].match(tr["mode"]):
            errors.append(f"trace {i}: bad mode {tr['mode']}")
        sym = (tr.get("marker") or {}).get("symbol")
        for s in (sym if isinstance(sym, list) else [sym] if sym else []):
            if s not in ENUMS["symbol"]:
                errors.append(f"trace {i}: bad symbol {s}")
        for k in ("boxpoints", "points", "spanmode", "quartilemethod"):
            if k in tr and tr[k] not in ENUMS[k]:
                errors.append(f"trace {i}: bad {k} {tr[k]}")
        tp = tr.get("textposition")
        if isinstance(tp, str) and tp not in ENUMS["textposition"]:
            errors.append(f"trace {i}: bad textposition {tp}")
        if t == "violin" and "hoveron" in tr and not set(tr["hoveron"].split("+")) <= {"violins", "points", "kde", "all"}:
            errors.append(f"trace {i}: bad hoveron")
        n = None
        for k in (("x", "y", "lat", "lon") if t != "heatmap" else ()):
            if isinstance(tr.get(k), list):
                n = len(tr[k]) if n is None else n
                if len(tr[k]) != n:
                    errors.append(f"trace {i}: {k} has {len(tr[k])} values, expected {n}")
        if t == "heatmap":
            z = tr["z"]
            if len(z) != len(tr["y"]) or any(len(row) != len(tr["x"]) for row in z):
                errors.append(f"trace {i}: heatmap z shape does not match x/y")
        if t == "sankey":
            L = tr["link"]
            if not (len(L["source"]) == len(L["target"]) == len(L["value"])):
                errors.append("sankey: link arrays differ in length")
    lay = fig.get("layout", {})
    for k, v in lay.items():
        if re.fullmatch(r"[xy]axis\d*", k):
            _keys(v, AXIS, f"layout.{k}", errors)
            if "type" in v and v["type"] not in ENUMS["axis_type"]:
                errors.append(f"layout.{k}: bad type {v['type']}")
            if isinstance(v.get("title"), dict):
                _keys(v["title"], NESTED["title"], f"layout.{k}.title", errors)
        elif k not in LAYOUT:
            errors.append(f"layout: unknown attribute '{k}'")
    if "legend" in lay:
        _keys(lay["legend"], LEGEND, "layout.legend", errors)
    if "margin" in lay:
        _keys(lay["margin"], MARGIN, "layout.margin", errors)
    for a in lay.get("annotations", []):
        _keys(a, ANNOTATION, "layout.annotation", errors)
    for s in lay.get("shapes", []):
        _keys(s, SHAPE, "layout.shape", errors)
    if "map" in lay:
        _keys(lay["map"], MAP, "layout.map", errors)
        if lay["map"].get("style") not in ENUMS["map_style"]:
            errors.append(f"layout.map: bad style {lay['map'].get('style')}")
    for k in ("font", "hoverlabel"):
        if k in lay:
            _keys(lay[k], NESTED[k], f"layout.{k}", errors)
    return errors

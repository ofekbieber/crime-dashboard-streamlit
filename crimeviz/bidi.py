"""
bidi.py — Hebrew with numbers, one way everywhere (9.12).

The problem. A browser lays out mixed Hebrew and numbers with the Unicode bidirectional algorithm, starting from the
base direction of the paragraph:
  * The Streamlit page is right to left, but a signed number or a range still comes out wrong there: "−12%" shows as
    "12%−", "19.0–25.3" as "25.3–19.0", and "'21" as "21'".
  * Plotly writes all chart text (tooltips, legends, axis titles, labels) in SVG with a left-to-right base, whatever
    the page says. "31 רשויות" then shows as "רשויות 31", and punctuation lands on the wrong side. CSS direction: rtl
    on the page does not reach this text (checked in the browser).

The fix, in the presentation layer only (the data are never changed):
  * Every piece that must read left to right is wrapped in LRI ... PDI (invisible): ranges, signed numbers and
    multipliers, period labels such as "Q4 2023" or "'21", and the formatted numbers Plotly inserts in a tooltip
    (%{y:.1f}).
  * In a chart, every line that contains Hebrew is wrapped in RLI ... PDI, so it gets a right-to-left base. Tooltips
    are split at <br> and each line is wrapped on its own (a line is a separate run for Plotly).
  * figure() applies this to every text field of a Plotly figure; ui.chart() calls it for every chart, and the ui text
    helpers call html() for page text.
Text that is already isolated is left as it is; applying the functions twice changes nothing.
"""
import re

LRI, RLI, PDI = "⁦", "⁧", "⁩"
HEB = re.compile(r"[֐-׿]")
NUM = r"[+\-−±×]?\d[\d,]*(?:\.\d+)?%?"
PH = r"%\{[^}]+\}"
_PIECES = [
    rf"(?<!{LRI}){LRI}[^{LRI}{RLI}{PDI}]*{PDI}\s*[–\-…]\s*{LRI}[^{LRI}{RLI}{PDI}]*{PDI}",   # two isolated numbers as a range: one piece
    rf"[{LRI}{RLI}][^{PDI}]*{PDI}",                              # already isolated: keep
    rf"{PH}\s*[–\-…]\s*{PH}",                                    # a range of two tooltip placeholders
    rf"Q\d(?: \d{{4}})?(?:\s?[–\-]\s?Q\d(?: \d{{4}})?)?",         # Q4 2023, Q1–Q3, Q1 2024–Q3 2024
    rf"(?<![\w.]){NUM}\s*[–\-…]\s*{NUM}",                        # 19.0–25.3, 2022–2024, −5% … +8%
    r"(?<![\w])'\d{2}(?:\s?[–\-]\s?'\d{2})?",                    # '21, '21–'23
    rf"(?<![\w.,])[+\-−±×]\d[\d,]*(?:\.\d+)?%?",                 # −12%, +0.4, ×2.9
    r"%\{[^}:]+:[^}]+\}",                                        # a formatted tooltip number: %{y:.1f}
]
_RX = re.compile("|".join(f"(?:{p})" for p in _PIECES))
_EXTRA = re.compile(r"(<extra>.*?</extra>)\s*$", re.S)
_TAG = re.compile(r"(<[^>]+>)")


def ltr(text):
    return LRI + str(text) + PDI


def rtl(text):
    return RLI + str(text) + PDI


def _isolated(s):
    return len(s) >= 2 and s[0] in (LRI, RLI) and s[-1] == PDI and s.count(PDI) == s.count(LRI) + s.count(RLI)


def _pieces(s):
    """Isolate the left-to-right pieces of a plain text (no tags)."""
    def one(m):
        t = m.group(0)
        if t[0] in (LRI, RLI) and t.endswith(PDI) and t.count(PDI) == 1:
            return t                                   # one piece that is already isolated
        return ltr(t)                                  # includes two isolated numbers joined into a range
    return _RX.sub(one, s)


def line(s):
    """One line of chart text: left-to-right pieces isolated; a right-to-left base if it contains Hebrew."""
    if not isinstance(s, str) or not s:
        return s
    inner = s[1:-1] if s[0] == RLI and _isolated(s) else s
    out = "".join(p if p.startswith("<") else _pieces(p) for p in _TAG.split(inner))
    bare = _TAG.sub("", out).strip()
    # a right-to-left base when the line has Hebrew, or a placeholder that Plotly fills with text (a name, a
    # category); not when the line is only %{customdata}: that is a whole tooltip, already made line by line
    text_ph = re.search(r"%\{(?:text|x|y|customdata(?:\[\d+\])?|fullData\.name|label)\}", out)
    if HEB.search(out) or (text_ph and bare != "%{customdata}"):
        return rtl(out)
    return out


def text(s):
    """Chart text that may have several lines (<br>) and a tooltip <extra> part."""
    if not isinstance(s, str) or not s:
        return s
    m = _EXTRA.search(s)
    extra = ""
    if m:
        s, extra = s[:m.start()], m.group(1)
        body = extra[len("<extra>"):-len("</extra>")]
        extra = "<extra>" + (line(body) if body else "") + "</extra>"
    return "<br>".join(line(x) for x in re.split(r"<br\s*/?>", s)) + extra


def html(s):
    """Page text (HTML, right-to-left page): only the left-to-right pieces are isolated; tags are not touched."""
    if not isinstance(s, str) or not s:
        return s
    return "".join(p if p.startswith("<") else _pieces(p) for p in _TAG.split(s))


def _apply(v, fn):
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, (list, tuple)):
        return [_apply(x, fn) for x in v]
    return v


_TRACE_TEXT = ("name", "text", "hovertext", "hovertemplate", "texttemplate", "customdata", "label")


def _trace(t):
    t = dict(t)
    for k in _TRACE_TEXT:
        if k in t:
            t[k] = _apply(t[k], text)
    for sub in ("node", "link"):                      # sankey
        if isinstance(t.get(sub), dict):
            t[sub] = _trace(t[sub])
    for sub in ("colorbar", "legendgrouptitle"):
        if isinstance(t.get(sub), dict) and isinstance(t[sub].get("title"), dict):
            t[sub] = dict(t[sub], title=dict(t[sub]["title"], text=text(t[sub]["title"].get("text"))))
        elif isinstance(t.get(sub), dict) and "text" in t[sub]:
            t[sub] = dict(t[sub], text=text(t[sub]["text"]))
    return t


def _axis(a):
    a = dict(a)
    if isinstance(a.get("title"), dict):
        a["title"] = dict(a["title"], text=text(a["title"].get("text")))
    elif isinstance(a.get("title"), str):
        a["title"] = text(a["title"])
    if "ticktext" in a:
        a["ticktext"] = _apply(a["ticktext"], line)
    return a


def figure(fig):
    """A copy of a Plotly figure dict with every text field made bidi-safe."""
    if not isinstance(fig, dict):
        return fig
    out = dict(fig)
    out["data"] = [_trace(t) for t in fig.get("data", [])]
    lay = dict(fig.get("layout", {}))
    for k in list(lay):
        if re.fullmatch(r"[xy]axis\d*", k) and isinstance(lay[k], dict):
            lay[k] = _axis(lay[k])
    if isinstance(lay.get("title"), dict):
        lay["title"] = dict(lay["title"], text=text(lay["title"].get("text")))
    if isinstance(lay.get("legend"), dict) and isinstance(lay["legend"].get("title"), dict):
        lay["legend"] = dict(lay["legend"], title=dict(lay["legend"]["title"], text=text(lay["legend"]["title"].get("text"))))
    if lay.get("annotations"):
        lay["annotations"] = [dict(a, text=text(a.get("text"))) if isinstance(a, dict) else a for a in lay["annotations"]]
    _category_ticks(out["data"], lay)
    out["layout"] = lay
    return out


_LTR_CHAR = re.compile(r"[0-9A-Za-z]")


def _category_ticks(traces, lay):
    """Category labels are data (x / y values), so the text fields above do not reach them, and Plotly draws a tick
    label with a left-to-right base: "אשכול פשיעה 1 (n=115)" read as "(n=115)" first. When an axis has category
    labels that mix Hebrew with digits or Latin letters, show them through tickvals / ticktext with a right-to-left
    base. The values themselves stay as they are, so the position of every mark is unchanged."""
    cats = {}
    for t in traces:
        for ax, ref in (("x", t.get("xaxis", "x")), ("y", t.get("yaxis", "y"))):
            vals = t.get(ax)
            if isinstance(vals, (list, tuple)) and vals and all(isinstance(v, str) for v in vals):
                seen = cats.setdefault(ax + "axis" + ref[1:], [])
                seen += [v for v in vals if v not in seen]
    for name, vals in cats.items():
        axis = dict(lay.get(name) or {})
        if "ticktext" in axis or "tickvals" in axis or not any(HEB.search(v) and _LTR_CHAR.search(v) for v in vals):
            continue
        axis.update(tickmode="array", tickvals=list(vals), ticktext=[line(v) for v in vals])
        lay[name] = axis

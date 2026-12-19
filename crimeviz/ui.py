"""Page building blocks shared by every page: header, finding, reading line, chart and table wrappers, filter bar.
Every text goes through bidi.html, so numbers, ranges and labels such as Q4 2023 keep their order in Hebrew."""
import html

import pandas as pd
import streamlit as st

from . import bidi, theme


def setup():
    st.markdown(theme.CSS, unsafe_allow_html=True)


def header(eyebrow, title, question):
    st.markdown(f'<p class="cv-eyebrow">{bidi.html(html.escape(eyebrow))}</p>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="cv-question">{bidi.html(html.escape(question))}</p>', unsafe_allow_html=True)


def finding(text_html):
    """A sentence computed from the data shown (never written in advance)."""
    st.markdown(f'<div class="cv-finding">{bidi.html(text_html)}</div>', unsafe_allow_html=True)


def unit(text):
    """The short "how to read" line under a chart."""
    st.markdown(f'<p class="cv-unit">{bidi.html(html.escape(text))}</p>', unsafe_allow_html=True)


def note(text_html):
    st.markdown(f'<div class="cv-note">{bidi.html(text_html)}</div>', unsafe_allow_html=True)


def section(title, question=None):
    st.subheader(title)
    if question:
        st.markdown(f'<p class="cv-question">{bidi.html(html.escape(question))}</p>', unsafe_allow_html=True)


def md(text_md):
    """Markdown text with the same treatment of numbers as the other helpers (bidi.html)."""
    st.markdown(bidi.html(text_md), unsafe_allow_html=True)


# the pages call these instead of st.markdown / st.caption / st.info / st.warning (md_at also on a column)
def md_at(where, body, **kw):
    where.markdown(bidi.html(body), **kw)


def caption_at(where, body, **kw):
    where.caption(bidi.html(body), **kw)


def info(body):
    st.info(bidi.html(body))


def warning(body):
    st.warning(bidi.html(body))


def chip(color):
    return f'<span class="cv-chip" style="background:{color}"></span>'


def color_key(title, scale, ticks):
    """A colour key shared by several small charts, drawn once under them: a gradient bar with its ticks.
    scale: Plotly colour scale [[0, colour], ..., [1, colour]]; ticks: labels spread evenly from left to right."""
    stops = ", ".join(f"{c} {p * 100:.0f}%" for p, c in scale)
    tick_html = "".join(f"<span>{bidi.html(html.escape(t))}</span>" for t in ticks)
    st.markdown(f'<div class="cv-key"><b>{html.escape(title)}</b><div class="cv-key-bar"><div style="background: linear-gradient(to right, {stops})"></div>'
                f'<div class="cv-key-ticks">{tick_html}</div></div></div>', unsafe_allow_html=True)


def legend(items):
    """A legend shared by several small charts: items = [(html of the mark, label)]."""
    st.markdown('<div class="cv-legend">' + "".join(f'<span>{mark}{bidi.html(html.escape(label))}</span>' for mark, label in items) + "</div>", unsafe_allow_html=True)


PLOTLY_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


SELECT_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["autoScale2d"]}


def chart(fig, key=None, select=False):
    # theme=None keeps the project's colours and fonts; bidi.figure gives Hebrew chart text a right-to-left base.
    # select=True: clicking or dragging over points selects them, and the selection comes back to the page.
    if not select:
        st.plotly_chart(bidi.figure(fig), config=PLOTLY_CONFIG, key=key, theme=None, width="stretch")
        return None
    return st.plotly_chart(bidi.figure(fig), config=SELECT_CONFIG, key=key, theme=None, width="stretch",
                           on_select="rerun", selection_mode=("points", "box", "lasso"))


def selected_names(key):
    """Names of the authorities selected in a chart (each point carries its name as customdata[0])."""
    ev = st.session_state.get(key) or {}
    pts = (ev.get("selection") or {}).get("points") or []
    out = set()
    for p in pts:
        cd = p.get("customdata")
        name = cd[0] if isinstance(cd, (list, tuple)) and cd else cd
        if isinstance(name, str):
            # the chart text went through bidi.figure: drop its invisible direction marks to get the plain name back
            out.add(name.translate({c: None for c in (0x200E, 0x200F, 0x2066, 0x2067, 0x2068, 0x2069)}).strip())
    return out


def table(df, key=None, height=None, column_config=None, decimals=None):
    """A table with thousands separators and "—" for missing values. Numbers show no decimals when every value is
    whole and one otherwise, unless decimals = {column: digits} says so."""
    df = pd.DataFrame(df)
    decimals = decimals or {}
    fmt = {}
    for c in df.columns:
        if pd.api.types.is_bool_dtype(df[c]):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            vals = df[c].dropna()
            d = decimals.get(c, 0 if (vals % 1 == 0).all() else 1)
            fmt[c] = (lambda d: lambda v: f"{v:,.{d}f}")(d)
        else:
            df[c] = df[c].replace("", None)
    styler = df.style.format(na_rep="—").format(fmt, na_rep="—")
    st.dataframe(styler, hide_index=True, column_config=column_config, key=key, width="stretch", placeholder="—",
                 **({"height": height} if height else {}))


def count(n, one, many):
    """'רשות אחת' for one, '12 רשויות' otherwise."""
    return one if n == 1 else f"{n:,} {many}"


def filter_bar(n):
    """The filter row at the top of a page: same place and look in every research question."""
    box = st.container(border=True)
    return box.columns(n)

"""
ui.py — the page building blocks shared by every research question: header, finding, unit line, notes, chart
and table wrappers, the filter bar. Keeps titles, explanations and filters in the same format and place everywhere.
"""
import html
import inspect

import streamlit as st

from . import theme


def setup():
    st.markdown(theme.CSS, unsafe_allow_html=True)


def header(eyebrow, title, question):
    st.markdown(f'<p class="cv-eyebrow">{html.escape(eyebrow)}</p>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="cv-question">{html.escape(question)}</p>', unsafe_allow_html=True)


def finding(text_html):
    """A sentence computed from the data shown (never written in advance)."""
    st.markdown(f'<div class="cv-finding">{text_html}</div>', unsafe_allow_html=True)


def unit(text):
    """What the chart below counts."""
    st.markdown(f'<p class="cv-unit">{html.escape(text)}</p>', unsafe_allow_html=True)


def note(text_html):
    st.markdown(f'<div class="cv-note">{text_html}</div>', unsafe_allow_html=True)


def section(title, question=None):
    st.subheader(title)
    if question:
        st.markdown(f'<p class="cv-question">{html.escape(question)}</p>', unsafe_allow_html=True)


def chip(color):
    return f'<span class="cv-chip" style="background:{color}"></span>'


def color_key(title, scale, ticks):
    """A colour key shared by several small charts, drawn once under them: a gradient bar with its ticks.
    scale: Plotly colour scale [[0, colour], ..., [1, colour]]; ticks: labels spread evenly from left to right."""
    stops = ", ".join(f"{c} {p * 100:.0f}%" for p, c in scale)
    tick_html = "".join(f"<span>{html.escape(t)}</span>" for t in ticks)
    st.markdown(f'<div class="cv-key"><b>{html.escape(title)}</b><div class="cv-key-bar"><div style="background: linear-gradient(to right, {stops})"></div>'
                f'<div class="cv-key-ticks">{tick_html}</div></div></div>', unsafe_allow_html=True)


def legend(items):
    """A legend shared by several small charts: items = [(html of the mark, label)]."""
    st.markdown('<div class="cv-legend">' + "".join(f'<span>{mark}{html.escape(label)}</span>' for mark, label in items) + "</div>", unsafe_allow_html=True)


def _stretch_kwargs(fn):
    """width="stretch" on Streamlit versions that have it, use_container_width=True on older ones."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        params = {}
    if "width" in params and params["width"].default in ("stretch", "content"):
        return {"width": "stretch"}
    return {"use_container_width": True}


PLOTLY_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


def chart(fig, key=None):
    # theme=None: the figure keeps the project's own colours and fonts instead of Streamlit's chart theme
    st.plotly_chart(fig, config=PLOTLY_CONFIG, key=key, theme=None, **_stretch_kwargs(st.plotly_chart))


def table(df, key=None, height=None, column_config=None):
    kw = _stretch_kwargs(st.dataframe)
    if height:
        kw["height"] = height
    st.dataframe(df, hide_index=True, column_config=column_config, key=key, **kw)


def filter_bar(n):
    """The filter row at the top of a page: same place and look in every research question."""
    box = st.container(border=True)
    return box.columns(n)

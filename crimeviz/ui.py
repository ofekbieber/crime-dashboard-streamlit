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


def chart(fig, key=None, select=False, on_select="rerun"):
    # theme=None keeps the project's colours and fonts; bidi.figure gives Hebrew chart text a right-to-left base.
    # select=True: clicking or dragging over points selects them, and the selection comes back to the page;
    # on_select: a callback to run first (it reads the selection from st.session_state[key]).
    if not select:
        st.plotly_chart(bidi.figure(fig), config=PLOTLY_CONFIG, key=key, theme=None, width="stretch")
        return None
    return st.plotly_chart(bidi.figure(fig), config=SELECT_CONFIG, key=key, theme=None, width="stretch",
                           on_select=on_select, selection_mode=("points", "box", "lasso"))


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


def linked(page, charts, search_key):
    """Charts whose selections mark the same authorities in all of them (with a search box): each chart's key for this
    run, the names chosen anywhere, and a callback that clears everything. Clearing starts the charts again with fresh
    keys, which empties their selections, and empties the search."""
    gen = st.session_state.get(f"{page}_sel_gen", 0)
    keys = {c: c if gen == 0 else f"{c}_{gen}" for c in charts}
    chosen = set(st.session_state.get(search_key) or []) | set().union(*(selected_names(k) for k in keys.values()))

    def clear():
        st.session_state[f"{page}_sel_gen"] = gen + 1
        st.session_state[search_key] = []
    return keys, chosen, clear


def selection_line(where, names, where_marked, missing=()):
    """The line above linked charts: which authorities are chosen (singular for one) and where they are marked;
    missing: [(reason, names)] for chosen authorities that one of the charts cannot show."""
    names = sorted(names)
    one = len(names) == 1
    text = (f"{'נבחרה' if one else 'נבחרו'} {count(len(names), 'רשות אחת', 'רשויות')}: " + ", ".join(names[:10])
            + (f" ועוד {len(names) - 10}" if len(names) > 10 else "") + f". {'היא מסומנת' if one else 'הן מסומנות'} {where_marked}.")
    text += "".join(f" {reason}: {', '.join(sorted(ns))}." for reason, ns in missing if ns)
    caption_at(where, text)


def keep(*keys):
    """Keep the value of controls that only some parts of a page show: when a part without them is open their state
    is dropped, so the value is saved here and given back when they show again. Call before creating the controls."""
    for key in keys:
        store = "_kept_" + key
        if key in st.session_state:
            st.session_state[store] = st.session_state[key]
        elif store in st.session_state:
            st.session_state[key] = st.session_state[store]


def cluster_k(where, key):
    """The number of crime clusters. One value for the whole dashboard (part ד of question 1 and the map of
    question 2): each page has its own radio, which starts from the last value chosen on either page."""
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get("cluster_k", 3)
    st.session_state["cluster_k"] = st.session_state[key]
    return where.radio("מספר אשכולות", [2, 3, 4, 5, 6], horizontal=True, key=key)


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
    """A filter row with the filters that one page, or one part of it, uses (n: how many, or their widths); the same
    look everywhere."""
    box = st.container(border=True)
    return box.columns(n)

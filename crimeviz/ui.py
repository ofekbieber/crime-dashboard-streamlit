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


# Streamlit does not send back a click on a Sankey band or on a point of the map. This small component draws nothing: it
# listens to the clicks of the chart with the given key and sends back which band or point was clicked ("" = an empty
# place in the chart, not a drag). It looks for the chart again all the time, as Streamlit may draw it anew.
_CLICK_JS = """
export default function(component) {
  const { data, setTriggerValue } = component;
  let last = 0, down = null;
  const find = () => document.querySelector('.st-key-' + data.chart + ' .js-plotly-plot');
  const onClick = (e) => {
    const p = e && e.points && e.points[0];
    if (!p) return;
    last = Date.now();
    const band = p.source !== undefined && p.target !== undefined;
    if (data.names) {
      const cd = p.customdata;
      if (cd) setTriggerValue('pick', String(Array.isArray(cd) ? cd[0] : cd));
      return;
    }
    if (data.bands && !band) return;
    setTriggerValue('pick', String(p.pointNumber !== undefined ? p.pointNumber : p.index));
  };
  // Streamlit builds the map anew after every choice: keep its zoom and position, and give them back to the new one
  const views = window.__cvViews = window.__cvViews || {}, place = data.chart.replace(/_\\d+$/, '');
  let seen = null, target = null, until = 0;
  const keepView = (g) => {
    const sub = g && g._fullLayout && g._fullLayout.map && g._fullLayout.map._subplot, map = sub && sub.map;
    if (!map) return;
    if (map !== seen) { seen = map; target = views[place]; until = Date.now() + 1500; }
    // while it loads, the new map sets its own place once more, so hold the old one for a moment (unless it is touched)
    if (target && Date.now() < until) { map.jumpTo(target); return; }
    const c = map.getCenter();
    views[place] = { center: [c.lng, c.lat], zoom: map.getZoom() };
  };
  const attach = () => {
    const g = find();
    if (data.names) keepView(g);
    if (!g || !g.on || !g._ev || g._cvEv === g._ev && g._cvOwner === onClick) return;
    if (g._cvOwner && g.removeListener) g.removeListener('plotly_click', g._cvOwner);
    g.on('plotly_click', onClick);
    g._cvEv = g._ev; g._cvOwner = onClick;
  };
  const press = (e) => { down = [e.clientX, e.clientY]; until = 0; };
  const wheel = () => { until = 0; };
  const release = (e) => {
    if (data.names) return;                 // a click on an empty place of the map changes nothing
    const g = find(), t = e.target;
    if (!g || !down || !t.closest || !g.contains(t) && !t.closest('.dragcover')) return;
    if (t.closest('.modebar, .legend, .sankey-node, .annotation')) return;
    const r = g.getBoundingClientRect();
    const inside = e.clientX > r.left && e.clientX < r.right && e.clientY > r.top && e.clientY < r.bottom;
    if (!inside || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
    setTimeout(() => { if (Date.now() - last > 600) setTriggerValue('pick', ''); }, 350);
  };
  attach();
  const timer = setInterval(attach, 250);
  document.addEventListener('pointerdown', press, true);
  document.addEventListener('wheel', wheel, true);
  document.addEventListener('pointerup', release, true);
  return () => {
    clearInterval(timer);
    document.removeEventListener('pointerdown', press, true);
    document.removeEventListener('wheel', wheel, true);
    document.removeEventListener('pointerup', release, true);
  };
}
"""


def clicks(chart_key, state_key, bands=False):
    """Call after chart(): a click on the chart with this key puts the number of the clicked link (bands=True) or
    point in st.session_state[state_key]; a second click on it, or a click on an empty place, removes it."""
    comp = f"{chart_key}_clicks"

    def picked():
        value = st.session_state[comp].pick
        if value is None:
            return
        new = int(value) if value != "" else None
        st.session_state[state_key] = None if new == st.session_state.get(state_key) else new
    st.components.v2.component("chart_clicks", js=_CLICK_JS)(key=comp, data={"chart": chart_key, "bands": bands, "names": False}, height=1, on_pick_change=picked)


def name_clicks(chart_key, on_name):
    """Call after chart(): a click on a point of the chart with this key calls on_name with the point's name (its first
    customdata value), before the page runs again."""
    comp = f"{chart_key}_clicks"

    def picked():
        value = st.session_state[comp].pick
        if value:
            on_name(_plain(value))
    st.components.v2.component("chart_clicks", js=_CLICK_JS)(key=comp, data={"chart": chart_key, "bands": False, "names": True}, height=1,
                                                             on_pick_change=picked)


def _plain(name):
    """A name that went through bidi.figure, without its invisible direction marks."""
    return name.translate({c: None for c in (0x200E, 0x200F, 0x2066, 0x2067, 0x2068, 0x2069)}).strip()


def axis_cards(items):
    """What each axis shows, in cards above a chart. items: [(arrow, axis name, what it shows, [(side, meaning)])]."""
    cards = "".join(f'<div class="cv-axis"><span class="cv-axis-arrow">{arrow}</span><div><b>{bidi.html(html.escape(name))}</b>'
                    f'<p>{bidi.html(html.escape(what))}</p><p>' + " · ".join(f"<strong>{side}</strong> = {bidi.html(html.escape(m))}" for side, m in sides)
                    + "</p></div></div>" for arrow, name, what, sides in items)
    st.markdown(f'<div class="cv-axes">{cards}</div>', unsafe_allow_html=True)


def selected_names(key):
    """Names of the authorities selected in a chart (each point carries its name as customdata[0])."""
    ev = st.session_state.get(key) or {}
    pts = (ev.get("selection") or {}).get("points") or []
    out = set()
    for p in pts:
        cd = p.get("customdata")
        name = cd[0] if isinstance(cd, (list, tuple)) and cd else cd
        if isinstance(name, str):
            out.add(_plain(name))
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
    """The number of crime clusters. One value for the whole dashboard (part ג of question 1 and the map of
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

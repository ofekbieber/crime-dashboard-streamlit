"""
streamlit_stub.py — a stand-in for the streamlit module, used to execute the page scripts in tests without a
browser or a Streamlit server. Widgets return their default value (or a value set in `choices` by the test);
st.plotly_chart and st.dataframe record what they were given; st.stop() ends the script.
It checks that every page runs end to end and feeds valid figures to Plotly; it does not test the browser rendering.
"""
import json
import sys
import types


class StopPage(Exception):
    pass


class Recorder:
    def __init__(self, choices=None):
        self.choices = choices or {}
        self.charts, self.tables, self.texts, self.warnings, self.page_links = [], [], [], [], []


REC = Recorder()


class _Ctx:
    """Anything that can be a context manager and expose the st API (columns, expanders, tabs, containers)."""

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __getattr__(self, name):
        return getattr(_MODULE, name)


def _choice(key, default):
    return REC.choices.get(key, default)


def _text(*args, **kw):
    REC.texts.append(" ".join(str(a) for a in args))


def selectbox(label, options, index=0, format_func=str, key=None, help=None, **kw):
    options = list(options)
    v = _choice(key, options[index] if options else None)
    assert v in options, (key, v)
    format_func(v)
    return v


def multiselect(label, options, default=None, format_func=str, key=None, help=None, **kw):
    options = list(options)
    v = _choice(key, list(default) if default is not None else [])
    assert all(x in options for x in v), (key, v)
    [format_func(x) for x in v]
    return v


def slider(label, min_value=None, max_value=None, value=None, step=None, key=None, help=None, **kw):
    return _choice(key, value)


def number_input(label, min_value=None, max_value=None, value=None, step=None, key=None, help=None, **kw):
    v = _choice(key, value)
    assert (min_value is None or v >= min_value) and (max_value is None or v <= max_value), (key, v)
    return v


def select_slider(label, options=(), value=None, key=None, help=None, **kw):
    v = _choice(key, value if value is not None else list(options)[0])
    assert v in list(options), (key, v)
    return v


def radio(label, options, index=0, format_func=str, horizontal=False, key=None, help=None, **kw):
    options = list(options)
    v = _choice(key, options[index])
    assert v in options, (key, v)
    format_func(v)
    return v


def toggle(label, value=False, key=None, help=None, **kw):
    return _choice(key, value)


def plotly_chart(fig, config=None, key=None, **kw):
    json.dumps(fig, default=_np_default)   # must be serialisable, as Streamlit sends it to the browser
    REC.charts.append({"key": key, "fig": fig, "kw": kw})


def _np_default(o):
    import numpy as np
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, tuple):
        return list(o)
    raise TypeError(f"not JSON serialisable: {type(o)}")


def dataframe(df, hide_index=False, column_config=None, key=None, height=None, **kw):
    REC.tables.append({"key": key, "df": df})


def columns(spec, **kw):
    n = spec if isinstance(spec, int) else len(spec)
    return [_Ctx() for _ in range(n)]


def tabs(names):
    return [_Ctx() for _ in names]


def expander(label, expanded=False, **kw):
    return _Ctx()


def container(**kw):
    return _Ctx()


def stop():
    raise StopPage()


def warning(msg, **kw):
    REC.warnings.append(str(msg))


def _decorator(*dargs, **dkw):
    if dargs and callable(dargs[0]) and not dkw:
        return dargs[0]
    return lambda f: f


class _ColumnConfig:
    @staticmethod
    def NumberColumn(*a, **k):
        return {"type": "number", **k}


def page_link(page, label=None, icon=None, **kw):
    REC.page_links.append(page)


class Page:
    def __init__(self, path, title=None, icon=None, url_path=None, default=False):
        self.path, self.title = path, title


class _Nav:
    def __init__(self, pages):
        self.pages = pages

    def run(self):
        pass


def navigation(pages, position="sidebar"):
    return _Nav(pages)


def _build():
    m = types.ModuleType("streamlit")
    for name in ["markdown", "title", "subheader", "caption", "write", "info", "error", "success", "code", "header", "text"]:
        setattr(m, name, _text)
    for f in [selectbox, multiselect, slider, select_slider, number_input, radio, toggle, plotly_chart, dataframe, columns, tabs, expander, container,
              stop, warning, page_link, navigation]:
        setattr(m, f.__name__, f)
    m.set_page_config = lambda **kw: None
    m.cache_data = _decorator
    m.cache_resource = _decorator
    m.column_config = _ColumnConfig()
    m.Page = Page
    m.session_state = {}
    return m


_MODULE = _build()


def install(choices=None):
    """Put the stub in sys.modules (before crimeviz is imported) and reset the recorder."""
    global REC
    REC = Recorder(choices)
    sys.modules["streamlit"] = _MODULE
    return REC


def recorder():
    return REC

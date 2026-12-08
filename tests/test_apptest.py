"""
A real run of every page with Streamlit's own test harness (streamlit.testing.v1.AppTest): the real Streamlit and
the real Plotly, no browser. Skipped when Streamlit or Plotly is not installed.
Each figure is also passed through plotly.graph_objects.Figure, which validates every attribute against Plotly's
schema, the check st.plotly_chart makes before sending a figure to the browser.
"""
import os
import sys

import pytest

st = pytest.importorskip("streamlit")
go = pytest.importorskip("plotly.graph_objects")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

PAGES = {
    "views/home.py": [],
    "views/q1_socioeconomic.py": [("selectbox", "q1_year", 2023), ("radio", "q1_var", "satisfaction"), ("radio", "q1_view", "עמודות"),
                                  ("selectbox", "q1_x", "unemp"), ("selectbox", "q1_y", "violence"), ("selectbox", "q1_minpop", 50000),
                                  ("selectbox", "q1_ses_lo", 3), ("selectbox", "q1_ses_hi", 8), ("number_input", "q1_maxrate", 60.0)],
    "views/q2_spatial.py": [("selectbox", "q2_cat", "life"), ("toggle", "q2_focus", False), ("radio", "q2_mode", "אשכולות הרכב הפשיעה"),
                            ("radio", "q2_k", 5), ("radio", "q2_sk", 4), ("multiselect", "q2_search", ["חיפה", "אילת"]), ("selectbox", "q2_minpop", 20000)],
    "views/q3_temporal.py": [("multiselect", "q3_years", [2022, 2023, 2024]), ("radio", "q3_view", "כל הזוגות"), ("radio", "q3_level", "אופי עבירה"),
                             ("multiselect", "q3_cats", ["security", "violence"])],
    "views/about.py": [],
}


def _figures(at):
    import json
    figs = []
    for el in at.get("plotly_chart"):
        spec = getattr(el, "proto", None)
        if spec is not None and getattr(spec, "spec", None):
            figs.append(json.loads(spec.spec))
    return figs


@pytest.mark.parametrize("page", list(PAGES))
def test_page_runs_for_real(page):
    # through app.py, as in the real app: links between pages (st.page_link) need the navigation
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)
    at.run()
    at.switch_page(page).run()
    assert not at.exception, [e.value for e in at.exception]
    for f in _figures(at):
        go.Figure(f)                       # raises on any attribute Plotly does not know
    for kind, key, value in PAGES[page]:
        widget = getattr(at, kind)(key=key)
        widget.set_value(value).run()
        assert not at.exception, (page, key, [e.value for e in at.exception])
        for f in _figures(at):
            go.Figure(f)


def test_whole_app_navigation():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    for page in ("views/q1_socioeconomic.py", "views/q2_spatial.py", "views/q3_temporal.py", "views/about.py"):
        at.switch_page(page).run()
        assert not at.exception, (page, [e.value for e in at.exception])

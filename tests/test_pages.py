"""Every page runs end to end (with a Streamlit stand-in) under its defaults and under other choices, and every
figure it draws passes the Plotly attribute check. This does not render in a browser; see tests/README.md."""
import os
import runpy
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import streamlit_stub  # noqa: E402
from plotly_schema import check  # noqa: E402


def run_page(name, choices=None):
    rec = streamlit_stub.install(choices)
    for m in [m for m in sys.modules if m.startswith("crimeviz")]:
        del sys.modules[m]
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        runpy.run_path(os.path.join(ROOT, "views", name), run_name="__main__")
    except streamlit_stub.StopPage:
        pass
    finally:
        os.chdir(cwd)
    for c in rec.charts:
        problems = check(c["fig"])
        assert not problems, (name, c["key"], problems[:5])
    return rec


CASES = [
    ("home.py", None, 0),
    ("about.py", None, 0),
    ("q1_socioeconomic.py", None, 3),   # Sankey, composition, box plot (bars and scatter removed on 8.12)
    ("q1_socioeconomic.py", {"q1_year": 2023, "q1_var": "satisfaction"}, 3),
    ("q1_socioeconomic.py", {"q1_minpop": 50000, "q1_var": "life"}, 3),
    ("q1_socioeconomic.py", {"q1_districts": ["הדרום"], "q1_ses_lo": 1, "q1_ses_hi": 3}, 2),   # too few survey cities for the Sankey
    ("q2_spatial.py", None, 4),   # map, two PCA scatters, heatmap (the violin chart was removed on 8.12)
    ("q2_spatial.py", {"q2_mode": "אשכולות הרכב הפשיעה", "q2_k": 4, "q2_sk": 2, "q2_search": ["חיפה", "אילת"]}, 4),
    ("q2_spatial.py", {"q2_k": 6, "q2_mode": "אשכולות הרכב הפשיעה", "q2_minpop": 20000}, 4),
    ("q3_temporal.py", None, 16),   # 4 small matrices + 4 quarter panels + bubbles + 7 trend panels
    ("q3_temporal.py", {"q3_years": [2022, 2023, 2024], "q3_view": "כל הזוגות", "q3_hl": 2023, "q3_level": "אופי עבירה", "q3_cats": ["security"]}, 13),
    ("q3_temporal.py", {"q3_cats": ["property", "violence"], "q3_pq": 3, "q3_py1": 2022, "q3_py2": 2025}, 16),
]


@pytest.mark.parametrize("page,choices,min_charts", CASES)
def test_page_runs(page, choices, min_charts):
    rec = run_page(page, choices)
    assert len(rec.charts) >= min_charts, (page, len(rec.charts))
    assert not [w for w in rec.warnings if "פחות משלוש" in w], rec.warnings


def test_district_filter_with_few_rows_stops_cleanly():
    rec = run_page("q1_socioeconomic.py", {"q1_districts": ["אזור יהודה והשומרון"], "q1_ses_lo": 9, "q1_ses_hi": 10})
    assert rec.warnings  # the page says why it stopped instead of failing


def test_app_navigation_lists_all_pages():
    rec = streamlit_stub.install()
    for m in [m for m in sys.modules if m.startswith("crimeviz")]:
        del sys.modules[m]
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        ns = runpy.run_path(os.path.join(ROOT, "app.py"), run_name="__main__")
    finally:
        os.chdir(cwd)
    paths = [p.path for p in ns["pages"]]
    assert all(os.path.exists(os.path.join(ROOT, p)) for p in paths) and len(paths) == 5

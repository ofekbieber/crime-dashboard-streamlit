"""Every page run with Streamlit's own test harness (real Streamlit and Plotly, no browser); each figure is checked
against Plotly's schema, and the pages' controls, tooltips and texts against the dashboard's rules."""
import json
import os
import re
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
    "views/q1_socioeconomic.py": [("selectbox", "q1_year", 2023), ("multiselect", "q1_districts", ["חיפה", "הדרום"]), ("selectbox", "q1_minpop", 50000)],
    "views/q2_spatial.py": [("radio", "q2_mode", "אשכולות הרכב הפשיעה"), ("radio", "q2_k", 5), ("multiselect", "q2_search", ["חיפה", "אילת"]),
                            ("selectbox", "q2_minpop", 20000)],
    "views/q3_temporal.py": [],
    "views/about.py": [],
}
CONTROLS = {"views/q1_socioeconomic.py": {"q1_year", "q1_districts", "q1_minpop"},
            "views/q2_spatial.py": {"q2_minpop", "q2_k", "q2_search", "q2_mode"},
            "views/q3_temporal.py": set()}
WIDGETS = ("selectbox", "multiselect", "radio", "number_input", "slider", "text_input", "checkbox", "toggle")
# what the page text must never say: file names, folders, dates of changes, or how the project got here
HISTORY = re.compile(r"\.(py|csv|xlsx|json)\b|docs/|pipeline/|(?<![\d.])[789]\.12(?!\d)|החלטת? (ה)?צוות|לבקשת|במקור|הוסר|שונה מהמקור")


def run(page):
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=240)   # through app.py: page links need it
    at.run()
    at.switch_page(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def figures(at):
    return {el.proto.id.rsplit("-", 1)[-1]: json.loads(el.proto.spec) for el in at.get("plotly_chart")}


def tooltip_lines(fig):
    """Every tooltip of a figure, as lists of lines (templates, and customdata strings shown through them)."""
    out = []
    def add(tpl, cd):
        if not isinstance(tpl, str):
            return
        tpl = re.sub(r"<extra>.*?</extra>", "", tpl)
        if tpl.strip(" \u2066\u2067\u2069") == "%{customdata}" and cd:
            out.extend(c.split("<br>") for c in cd if isinstance(c, str))
        else:
            out.append(tpl.split("<br>"))
    for t in fig["data"]:
        add(t.get("hovertemplate"), t.get("customdata"))
        for part in ("node", "link"):
            if part in t:
                add(t[part].get("hovertemplate"), t[part].get("customdata"))
    return out


@pytest.mark.parametrize("page", list(PAGES))
def test_page_runs_for_real(page):
    at = run(page)
    for f in figures(at).values():
        go.Figure(f)                       # raises on any attribute Plotly does not know
    for kind, key, value in PAGES[page]:
        getattr(at, kind)(key=key).set_value(value).run()
        assert not at.exception, (page, key, [e.value for e in at.exception])
        for f in figures(at).values():
            go.Figure(f)


@pytest.mark.parametrize("page", list(CONTROLS))
def test_only_the_simple_controls(page):
    at = run(page)
    assert {w.key for kind in WIDGETS for w in getattr(at, kind)} == CONTROLS[page]


@pytest.mark.parametrize("page", [p for p in PAGES if p != "views/home.py"])
def test_tooltips_have_at_most_three_lines(page):
    at = run(page)
    if page == "views/q2_spatial.py":
        at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    for key, f in figures(at).items():
        for lines in tooltip_lines(f):
            assert len(lines) <= 3, (key, lines)


@pytest.mark.parametrize("page", list(PAGES))
def test_page_text_has_no_file_names_or_history(page):
    at = run(page)
    texts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [i.value for i in at.info] + [w.value for w in at.warning]
    bad = [t for t in texts if HISTORY.search(re.sub(r"<style.*?</style>", "", t, flags=re.S))]
    assert not bad, bad


def test_singular_counts_in_q2_legend():
    at = run("views/q2_spatial.py")
    at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    at.radio(key="q2_k").set_value(4).run()
    names = [t.get("name", "") for t in figures(at)["q2_map"]["data"]]
    assert any("רשות אחת" in n for n in names) and not any("1 רשויות" in n for n in names)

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

PART = "part"   # an action that opens a part (tab) of a page: ("part", tab key, label)
Q1_PARTS = ["א · תחושת ביטחון ופשיעה", "ב · מצב כלכלי ופשיעה", "ג · הרכב העבירות והמצב החברתי־כלכלי"]
PAGES = {
    "views/home.py": [],
    "views/q1_socioeconomic.py": [("selectbox", "q1_year", 2023),
                                  (PART, "q1_part", Q1_PARTS[1]), ("radio", "q1_xvar", "wage"), ("radio", "q1_xvar", "acad"),
                                  ("multiselect", "q1_districts", ["חיפה", "הדרום"]), ("selectbox", "q1_minpop", 50000),
                                  (PART, "q1_part", Q1_PARTS[2]), ("radio", "q1_k", 5), ("multiselect", "q1_search", ["חיפה", "צור הדסה"]),
                                  ("selectbox", "q1_minpop", 20000)],
    "views/q2_spatial.py": [("radio", "q2_mode", "אשכולות הרכב הפשיעה"), ("radio", "q2_k", 5), ("multiselect", "q2_search", ["חיפה", "אילת"]),
                            ("selectbox", "q2_minpop", 20000), ("radio", "q2_mode", "רביעוני שיעור הפשיעה")],
    "views/q3_temporal.py": [("radio", "q3_view", "כל הזוגות יחד"), ("multiselect", "q3_cats", ["violence", "order"])],
    "views/about.py": [],
}
# the controls each page (or each part of question 1) shows: only those it uses
CONTROLS = {"views/q1_socioeconomic.py": {"q1_year"},
            "views/q2_spatial.py": {"q2_minpop", "q2_search", "q2_mode"},      # the number of clusters only with the cluster colouring
            "views/q3_temporal.py": {"q3_view", "q3_cats"}}
Q1_CONTROLS = [{"q1_year"}, {"q1_year", "q1_districts", "q1_minpop", "q1_xvar"}, {"q1_k", "q1_minpop", "q1_search"}]
WIDGETS = ("selectbox", "multiselect", "radio", "number_input", "slider", "text_input", "checkbox", "toggle")
# what the page text must never say: file names, folders, dates of changes, or how the project got here
HISTORY = re.compile(r"\.(py|csv|xlsx|json)\b|docs/|pipeline/|(?<![\d.])[789]\.12(?!\d)|החלטת? (ה)?צוות|לבקשת|במקור|הוסר|שונה מהמקור")


def run(page):
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=240)   # through app.py: page links need it
    at.run()
    at.switch_page(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def open_part(at, label, key="q1_part"):
    """Open a part (a tab that keeps state): only the open part runs."""
    at.session_state[key] = label
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def every_part(page):
    """The page after opening each of its parts in turn (question 1 has three; the other pages one)."""
    at = run(page)
    yield at
    if page == "views/q1_socioeconomic.py":
        for label in Q1_PARTS[1:]:
            yield open_part(at, label)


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
        if kind == PART:
            open_part(at, value, key)
        else:
            getattr(at, kind)(key=key).set_value(value).run()
        assert not at.exception, (page, key, [e.value for e in at.exception])
        for f in figures(at).values():
            go.Figure(f)


@pytest.mark.parametrize("page", list(CONTROLS))
def test_only_the_controls_that_are_used(page):
    at = run(page)
    assert {w.key for kind in WIDGETS for w in getattr(at, kind)} == CONTROLS[page]


def test_q2_number_of_clusters_shows_only_with_the_cluster_colouring():
    at = run("views/q2_spatial.py")
    assert not any(w.key == "q2_k" for w in at.radio)
    at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    assert any(w.key == "q2_k" for w in at.radio)


def test_each_part_of_q1_shows_only_its_own_filters():
    """Part א has only the year (the survey cities are all large), part ג no year (it counts 2022-2024)."""
    for at, want in zip(every_part("views/q1_socioeconomic.py"), Q1_CONTROLS):
        assert {w.key for kind in WIDGETS for w in getattr(at, kind)} == want


def test_a_filter_value_stays_when_a_part_without_it_is_open():
    at = run("views/q1_socioeconomic.py")
    at.selectbox(key="q1_year").set_value(2023).run()
    open_part(at, Q1_PARTS[2])                        # part ג has no year
    open_part(at, Q1_PARTS[1])
    assert at.selectbox(key="q1_year").value == 2023


@pytest.mark.parametrize("page", [p for p in PAGES if p != "views/home.py"])
def test_tooltips_have_at_most_three_lines(page):
    found = {}
    for at in every_part(page):
        found.update(figures(at))
        if page == "views/q3_temporal.py":
            at.radio(key="q3_view").set_value("כל הזוגות יחד").run()
            found.update(figures(at))
    for key, f in found.items():
        for lines in tooltip_lines(f):
            assert len(lines) <= 3, (key, lines)


@pytest.mark.parametrize("page", list(PAGES))
def test_page_text_has_no_file_names_or_history(page):
    for at in every_part(page):
        texts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [i.value for i in at.info] + [w.value for w in at.warning]
        bad = [t for t in texts if HISTORY.search(re.sub(r"<style.*?</style>", "", t, flags=re.S))]
        assert not bad, bad


def test_no_density_left_in_the_dashboard():
    for page in PAGES:
        for at in every_part(page):
            texts = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption])
            assert "צפיפות" not in re.sub(r"<style.*?</style>", "", texts, flags=re.S), page
            for f in figures(at).values():
                assert "צפיפות" not in json.dumps(f, ensure_ascii=False), page


def test_singular_counts_in_q2_legend():
    at = run("views/q2_spatial.py")
    at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    at.radio(key="q2_k").set_value(4).run()
    names = [t.get("name", "") for t in figures(at)["q2_map"]["data"]]
    assert any("רשות אחת" in n for n in names) and not any("1 רשויות" in n for n in names)


def test_q1_cluster_scatters_follow_the_population_filter():
    at = open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2])
    at.selectbox(key="q1_minpop").set_value(50000).run()
    figs = figures(at)
    plain = lambda t: re.sub("[\u2066-\u2069]", "", t)
    shown = {plain(p) for f in ("q1_pca_c", "q1_pca_s") for t in figs[f]["data"] if t.get("mode") == "markers" for p in t["text"]}
    from crimeviz import data
    A = data.q2()
    ok = set(A.loc[A["population"] >= 50000, "name"])
    assert shown and shown <= ok


def test_q3_category_filter_shows_only_the_chosen_colours_on_the_same_axes():
    at = run("views/q3_temporal.py")
    before = figures(at)["q3_bubbles"]
    at.multiselect(key="q3_cats").set_value(["violence", "order"]).run()
    after = figures(at)["q3_bubbles"]
    assert {re.sub("[\u2066-\u2069]", "", t["name"]) for t in after["data"]} == {"אלימות", "סדר ציבורי"}
    assert after["layout"]["xaxis"]["range"] == before["layout"]["xaxis"]["range"]
    assert after["layout"]["yaxis"]["range"] == before["layout"]["yaxis"]["range"]


def test_q3_similarity_colours_red_strong_blue_weak():
    at = run("views/q3_temporal.py")
    scale = figures(at)["q3_block_1"]["data"][0]["colorscale"]
    lo, hi = scale[0][1].lstrip("#"), scale[-1][1].lstrip("#")
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    assert rgb(hi)[0] > rgb(hi)[2] and rgb(lo)[2] > rgb(lo)[0]   # strong = red, weak = blue
    at.radio(key="q3_view").set_value("כל הזוגות יחד").run()
    assert figures(at)["q3_full"]["data"][0]["colorscale"] == scale


def test_q3_all_pairs_average_matches_the_quarter_averages():
    from crimeviz import data, q3_metrics as M
    D = data.q3()
    prof = M.profile(D, M.visible_types(D), list(D.complete_years()))
    A = M.agreement(prof)
    q = M.quarter_means(prof, A)
    assert abs(M.pair_kinds(prof, A)["same_quarter"]["mean"] - sum(q) / 4) < 1e-9


def test_q1_socio_groups_have_letters_and_their_own_colours():
    from crimeviz import theme
    f = figures(open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2]))["q1_pca_s"]
    groups = [t for t in f["data"] if t.get("mode") == "markers"]
    names = [re.sub("[\u2066-\u2069]", "", t["name"]) for t in groups]
    assert [n.split(" (")[0] for n in names] == [f"קבוצה חברתית־כלכלית {ch}" for ch in "אבג"]
    assert {t["marker"]["color"] for t in groups} <= set(theme.SOCIO_GROUP[:3])
    assert not set(theme.SOCIO_GROUP[:3]) & set(theme.CLUSTER[:3])     # up to three, no group shares a hue with a crime cluster


def test_the_clusters_and_the_heatmap_moved_from_q2_to_q1():
    q1 = figures(open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2]))
    q2 = figures(run("views/q2_spatial.py"))
    assert set(q1) == {"q1_pca_c", "q1_pca_s", "q1_heat"}
    assert set(q2) == {"q2_map"}                               # question 2 is the map


def test_the_number_of_clusters_is_one_value_across_the_two_pages():
    at = open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2])
    at.radio(key="q1_k").set_value(5).run()
    at.switch_page("views/q2_spatial.py").run()
    at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    assert at.radio(key="q2_k").value == 5
    names = [re.sub("[\u2066-\u2069]", "", t.get("name", "")) for t in figures(at)["q2_map"]["data"]]
    assert sum(n.startswith("אשכול פשיעה ") for n in names) == 5
    at.radio(key="q2_k").set_value(2).run()
    at.switch_page("views/q1_socioeconomic.py").run()
    open_part(at, Q1_PARTS[2])
    assert at.radio(key="q1_k").value == 2


def test_q1_x_variable_groups_have_equal_sizes_and_ranges_on_the_axis():
    at = open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[1])
    at.radio(key="q1_xvar").set_value("wage").run()
    f = figures(at)["q1_comp"]
    top = f["data"][0]
    assert len(top["x"]) == 5 and max(map(int, top["text"])) - min(map(int, top["text"])) <= 1
    assert all(re.fullmatch(r"\d+\.\d–\d+\.\d", re.sub("[\u2066-\u2069]", "", x)) for x in top["x"])
    fin = " ".join(m.value for m in at.markdown if "cv-finding" in m.value and "ספירמן" in m.value)
    assert "ρ\u00a0=\u00a0" in re.sub("[\u2066-\u2069]", "", fin)       # one piece, kept on one line


def _selected_in(fig):
    plain = lambda t: re.sub("[\u2066-\u2069]|</?b>", "", t)
    sel = [t for t in fig["data"] if plain(t.get("name", "")) == "רשויות שנבחרו"]
    return sorted(plain(c[0]) for t in sel for c in t.get("customdata", []))


def test_q2_search_marks_the_authorities_in_both_colourings_and_clear_empties_them():
    at = run("views/q2_spatial.py")
    at.multiselect(key="q2_search").set_value(["חיפה", "מטולה"]).run()
    assert _selected_in(figures(at)["q2_map"]) == ["חיפה", "מטולה"]
    assert any("נבחרו 2 רשויות" in c.value and "הן מסומנות במפה" in c.value for c in at.caption)
    at.radio(key="q2_mode").set_value("אשכולות הרכב הפשיעה").run()
    assert _selected_in(figures(at)["q2_map"]) == ["חיפה", "מטולה"]
    at.button(key="q2_clear").click().run()
    assert at.multiselect(key="q2_search").value == []
    assert all(_selected_in(f) == [] for f in figures(at).values())


def test_q1_search_marks_the_same_authorities_in_both_cluster_charts_and_clear_empties_them():
    at = open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2])
    at.multiselect(key="q1_search").set_value(["חיפה", "מטולה"]).run()
    figs = figures(at)
    for key in ("q1_pca_c", "q1_pca_s"):
        assert _selected_in(figs[key]) == ["חיפה", "מטולה"], key
    at.button(key="q1_clear").click().run()
    assert at.multiselect(key="q1_search").value == []
    pca = [f for k, f in figures(at).items() if k.startswith("q1_pca")]     # fresh keys after clearing
    assert len(pca) == 2 and all(_selected_in(f) == [] for f in pca)


def test_selection_captions_are_singular_for_one_authority_and_say_what_is_not_shown():
    at = run("views/q2_spatial.py")
    at.multiselect(key="q2_search").set_value(["אריאל"]).run()
    cap = " ".join(c.value for c in at.caption)
    assert "נבחרה רשות אחת: אריאל. היא מסומנת במפה." in cap
    at.selectbox(key="q2_minpop").set_value(50000).run()
    assert "לא מוצגות כרגע, כי מתחת לסף האוכלוסייה: אריאל" in " ".join(c.value for c in at.caption)
    at = open_part(run("views/q1_socioeconomic.py"), Q1_PARTS[2])
    at.multiselect(key="q1_search").set_value(["צור הדסה"]).run()
    cap = " ".join(c.value for c in at.caption)
    assert "נבחרה רשות אחת: צור הדסה. היא מסומנת" in cap and "חסרים נתוני למ״ס" in cap


def test_selected_names_reads_chart_selections_without_direction_marks(monkeypatch):
    from crimeviz import ui
    state = {"q2_pca_c": {"selection": {"points": [{"customdata": ["\u2067חיפה\u2069"]}, {"customdata": "רהט"}, {"x": 1}]}}}
    monkeypatch.setattr(ui.st, "session_state", state)
    assert ui.selected_names("q2_pca_c") == {"חיפה", "רהט"}
    assert ui.selected_names("missing") == set()


def test_a_click_on_the_sankey_opens_the_chart_of_the_cities():
    at = run("views/q1_socioeconomic.py")
    assert "q1_band_cities" not in figures(at)
    at.session_state["q1_band_2024"] = 2                       # what the click component stores
    at.run()
    assert not at.exception
    f = figures(at)["q1_band_cities"]["data"][0]
    assert len(f["x"]) == 18 and f["y"] == sorted(f["y"])
    assert 0 < sum(c != "#cdd3db" for c in f["marker"]["color"]) < 18
    at.selectbox(key="q1_year").set_value(2023).run()          # the click belongs to its year
    assert not at.exception and "q1_band_cities" not in figures(at)


def test_the_axes_of_the_bubble_chart_are_explained_above_it():
    at = run("views/q3_temporal.py")
    cards = [m.value for m in at.markdown if 'class="cv-axes"' in m.value]
    assert len(cards) == 1 and all(w in cards[0] for w in ("ציר אופקי", "ציר אנכי", "ימינה", "למעלה"))

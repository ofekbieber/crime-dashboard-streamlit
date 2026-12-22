"""One classification in every part: exactly seven categories, the same in the data of all three questions and in
every chart that shows categories; the unclassified police group 1200 is never drawn as a category of its own."""
import json
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

CFG = json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))
IDS = [c["id"] for c in CFG["categories"]]
LABELS = {c["label"] for c in CFG["categories"]}
q3 = json.load(open(os.path.join(ROOT, "data", "processed", "q3_quarterly.json"), encoding="utf-8"))


def test_seven_categories_and_one_residual():
    assert len(IDS) == 7 == len(set(IDS))
    groups = [g for c in CFG["categories"] for g in c["groups"]]
    types = [t for c in CFG["categories"] for t in c.get("types", [])]
    assert len(groups) == len(set(groups)) and len(types) == len(set(types))      # no group or type in two categories
    in_data = {g["code"] for g in q3["groups"]}
    assert in_data - set(groups) == {"1200"}                                      # the only unclassified group
    assert [t["code"] for t in q3["types"] if t["group"] == "1200"] == ["1200"]   # one type, "שאר עבירות"


def test_same_categories_in_all_processed_data():
    q1 = pd.read_csv(os.path.join(ROOT, "data", "processed", "q1_authorities.csv"))
    q2 = pd.read_csv(os.path.join(ROOT, "data", "processed", "q2_authorities.csv"))
    expect = ["n_" + c for c in IDS] + ["n_other"]
    assert [c for c in q1.columns if c.startswith("n_")] == expect == [c for c in q2.columns if c.startswith("n_")]
    assert list(q3["categoryCases"]["national"]) == IDS
    cl = json.load(open(os.path.join(ROOT, "data", "processed", "q2_clusters.json"), encoding="utf-8"))
    assert cl["crime"]["features"] == IDS


def _plain(x):
    """The figure as the reader sees it, without the invisible direction marks (crimeviz/bidi.py)."""
    if isinstance(x, str):
        return x.translate({c: None for c in (0x2066, 0x2067, 0x2068, 0x2069)})
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    return x


def _charts(page):
    """Every chart of a page, from all its parts (only the open part of question 1 runs)."""
    from test_apptest import every_part, figures
    out = {}
    for at in every_part(page):
        out.update({k: _plain(f) for k, f in figures(at).items()})
    return out


def _category_traces(fig):
    return [t["name"] for t in fig["data"] if t.get("name") in LABELS or "מסווג" in str(t.get("name", "")) or t.get("name") == "אחר"]


def test_category_charts_show_exactly_the_seven():
    from crimeviz import theme as T
    charts = _charts("views/q1_socioeconomic.py")
    comp = _category_traces(charts["q1_comp"])
    assert set(comp) == LABELS and len(comp) == 7
    sk = charts["q1_sankey"]                                    # the names are beside the nodes, one for each
    n = len(sk["data"][0]["node"]["x"])
    names = [re.sub(r"</?b>|[\u2066-\u2069]", "", a["text"]) for a in sk["layout"]["annotations"][:n]]
    cat_nodes = [l for l in names if l in LABELS]
    assert set(cat_nodes) == LABELS and len(cat_nodes) == 7 and n == 3 + len([l for l in names if l in T.DISTRICT_ORDER]) + 7
    assert not any("מסווג" in l or l.startswith("אחר") for l in names)


def test_residual_only_as_an_offence_type_in_question_3():
    names = [t["name"] for t in _charts("views/q3_temporal.py")["q3_bubbles"]["data"]]
    assert set(names) - LABELS <= {"לא מסווג (שאר עבירות)"}
    assert not any(n == "אחר" for n in names)

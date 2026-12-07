"""The Python port of question 3 gives the same numbers as the original JavaScript page.
Reference: tests/reference/q3_js_reference.json, made by tests/reference/make_q3_js_reference.js (Node) from the
original modules (00_core.js, 10_data.js, 20_metrics.js) on the same data/processed/q3_quarterly.json."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from crimeviz import q3_metrics as M  # noqa: E402

REF = json.load(open(os.path.join(ROOT, "tests", "reference", "q3_js_reference.json")))
CATS = json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))["categories"]
D = M.Q3Data(json.load(open(os.path.join(ROOT, "data", "processed", "q3_quarterly.json"), encoding="utf-8")), CATS)
ENTS = M.visible_types(D)
YEARS = D.complete_years()
close = lambda a, b, tol=1e-9: (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tol)


def test_mulberry32_matches_known_sequence():
    # first values of the page's U.rng, printed by Node: rng(1) and rng(20231007) (the seed the page uses)
    r = M.mulberry32(1)
    assert [f"{r():.10f}" for _ in range(3)] == ["0.6270739406", "0.0027357212", "0.5274470400"]
    r = M.mulberry32(20231007)
    assert [f"{r():.10f}" for _ in range(3)] == ["0.2382789208", "0.9197207456", "0.0301332474"]


def test_same_offence_types():
    assert [e.id for e in ENTS] == REF["typeIds"]


def test_agreement_matrix():
    A = M.agreement(M.profile(D, ENTS, "season", YEARS))
    assert all(close(A[i][j], REF["agree"][i][j], 1e-12) for i in range(len(A)) for j in range(len(A)))


def test_recurrence_permutation_test_identical():
    for a, b in zip(M.recurrence(D, ENTS, YEARS), REF["recurrence"]):
        assert a["level"] == b["level"] and a["p"] == b["p"] and close(a["obs"], b["obs"], 1e-12) and close(a["lo"], b["lo"], 1e-12)


def test_quarter_flags():
    F = M.quarter_flags(M.profile(D, M.category_entities(D), "season", YEARS))
    assert close(F["noise"], REF["flags"]["noise"], 1e-12)
    for r in REF["flags"]["rows"]:
        q, eid = r["k"].split("|")
        mine = F["rows"][(int(q), eid)]
        assert mine["consistent"] == r["consistent"]
        for y, res, unusual, brk in r["years"]:
            assert close(mine["years"][y]["residual"], res, 1e-12) and mine["years"][y]["unusual"] == unusual and mine["years"][y]["brk"] == brk


def test_event_windows():
    ev = M.EVENTS[0]
    series = [D.category_series("cases")] + [D.category_series(c["id"]) for c in CATS]
    for v, r in zip(series, REF["event"]):
        w = M.event_window(D, v, ev)
        assert w["cls"] == r["cls"] and w["far"] == r["far"] and close(w["shock"], r["shock"]) and close(w["persist"], r["persist"])
        for p, rp in zip(w["pts"], r["pts"]):
            assert all(close(a, b, 1e-6) for a, b in zip([p["k"], p["dev"], p["expected"], p["actual"], p["lo"], p["hi"], p["n"]], rp))


def test_trends():
    for e, r in zip(M.trend_candidates(D), REF["trend"]):
        t = M.trend(D, e.records)
        assert e.id == r["id"] and close(t["yearly"], r["yearly"]) and close(t["r2"], r["r2"]) and close(t["change"], r["change"])

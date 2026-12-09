"""Measures and the values the charts draw, against independent computations."""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from crimeviz import data, metrics as Mx, theme as T  # noqa: E402
from crimeviz.charts import q1 as C1, q2 as C2  # noqa: E402

q1 = pd.read_csv(os.path.join(ROOT, "data", "processed", "q1_authorities.csv"))
q2 = pd.read_csv(os.path.join(ROOT, "data", "processed", "q2_authorities.csv"))
CL = json.load(open(os.path.join(ROOT, "data", "processed", "q2_clusters.json"), encoding="utf-8"))
CATS = [c["id"] for c in json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))["categories"]]
LAB = {c: c for c in CATS} | {"other": "other"}


@pytest.mark.parametrize("n", [0, 1, 5, 20, 100, 1000])
def test_poisson_interval_close_to_exact(n):
    lo, hi = Mx.poisson_ci(n)
    elo = 0 if n == 0 else chi2.ppf(0.025, 2 * n) / 2
    ehi = chi2.ppf(0.975, 2 * n + 2) / 2
    assert abs(lo - elo) <= 0.03 * max(elo, 1) and abs(hi - ehi) <= 0.03 * ehi


def test_weighted_rate_is_not_mean_of_rates():
    df = pd.DataFrame({"offences": [10, 1000], "population": [100, 100000]})
    assert Mx.weighted_rate(df, "offences") == pytest.approx(1010 / 100100 * 1000)


def test_level_rates_and_sankey_conserve():
    Y = q1[q1["year"] == 2024]
    lv = Mx.level_rates(Y, "safety", CATS)
    S = Y.dropna(subset=["safety"])
    assert sum(l["n"] for l in lv) == len(S) == 18
    for l in lv:
        g = S[S["name"].isin(l["cities"])]
        assert l["rate_total"] == pytest.approx(g["offences"].sum() / g["population"].sum() * 1000)
        assert sum(l["rate_" + c] for c in CATS) == pytest.approx(l["rate_classified"])
        assert l["rate_classified"] + l["rate_other"] == pytest.approx(l["rate_total"])
    # the Sankey in its original shape (level -> district -> character): one denominator, the population of all
    # the cities in the chart, so the flows add up: in = out at every district, and the level flows, the district
    # flows and the character flows each add up to the classified rate of all the cities together
    fl = Mx.sankey_flows(Y, "safety", CATS, T.DISTRICT_ORDER)
    P = S["population"].sum()
    assert fl["population"] == P and fl["n_cities"] == 18
    nodes, links = fl["nodes"], fl["links"]
    total = sum(S["n_" + c].sum() for c in CATS) / P * 1000
    lvl = [l for l in links if "level" in l]
    cat = [l for l in links if "cat" in l]
    assert sum(l["value"] for l in lvl) == pytest.approx(total) and sum(l["value"] for l in cat) == pytest.approx(total)
    for i, n in enumerate(nodes):
        if n["kind"] == "district":
            assert sum(l["value"] for l in links if l["target"] == i) == pytest.approx(sum(l["value"] for l in links if l["source"] == i))
    for l in lvl:   # independent recount of one flow
        g = S[S["name"].isin(l["cities"])]
        assert set(g["district"]) == {l["district"]} and l["value"] == pytest.approx(sum(g["n_" + c].sum() for c in CATS) / P * 1000)
    for l in cat:
        g = S[S["district"] == l["district"]]
        assert l["value"] == pytest.approx(g["n_" + l["cat"]].sum() / P * 1000) and l["value"] > 0
    assert sorted(c for l in lvl for c in l["cities"]) == sorted(S["name"])   # every city exactly once
    fig = C1.sankey(lv, fl, CATS, LAB, "x")
    tr = fig["data"][0]
    assert tr["link"]["value"] == [l["value"] for l in links] and len(tr["node"]["label"]) == len(nodes)
    assert not any(n["kind"] == "cat" and n["id"] == "other" for n in nodes)
    # the weighted rates of the check made on 7.12 (2024, safety): low 49.5, middle 33.8, high 45.4 (all records)
    assert [round(l["rate_total"], 1) for l in lv] == [49.5, 33.8, 45.4]


def test_ses_composition_adds_up_and_weights_by_population():
    comp = Mx.ses_composition(q1[q1["year"] == 2024], CATS)
    shares = comp[[f"share_{c}" for c in CATS]].sum(axis=1)
    assert np.allclose(shares, 100) and "share_other" not in comp
    assert comp["unclassified"].sum() == q1[q1["year"] == 2024]["n_other"].sum()
    for _, r in comp.iterrows():
        g = q1[(q1["year"] == 2024) & (q1["ses"] == r["ses"])]
        assert r["rate"] == pytest.approx(g["offences"].sum() / g["population"].sum() * 1000) and r["n"] == len(g)
    fig = C1.ses_composition(comp, CATS, LAB)
    bars = [t for t in fig["data"] if t["type"] == "bar"]
    assert np.allclose(np.sum([b["y"] for b in bars], axis=0), 100)


def test_box_stats_match_numpy():
    v = q1[q1["year"] == 2024]["rate"].values
    b = Mx.box_stats(v)
    assert b["median"] == pytest.approx(np.median(v)) and b["q1"] == pytest.approx(np.percentile(v, 25))


def test_basemap_and_map_background():
    """The map background is project data (no internet): Israel and the West Bank and Gaza as the land, neighbours
    around them, every point inside the box; the map draws sea, neighbours, land and borders under the points."""
    bm = data.basemap()
    codes = {f["properties"]["code"]: f["properties"].get("focus") for f in bm["features"]}
    assert {f["properties"]["name"] for f in bm["features"] if f["properties"].get("lake")} == {"Sea of Galilee", "Dead Sea"}
    assert codes.get("ISR") is True and codes.get("PSX") is True and {"EGY", "JOR", "LBN", "SYR"} <= set(codes)
    x0, y0, x1, y1 = bm["box"]
    assert all(x0 <= x <= x1 and y0 <= y <= y1 for f in bm["features"] for poly in f["geometry"]["coordinates"] for ring in poly for x, y in ring)
    layers = C2.map_layers(bm)
    drawn = [l for l in layers if l["sourcetype"] == "geojson"]
    assert [(l["type"], l["color"]) for l in drawn] == [("fill", T.MAP_SEA), ("fill", T.MAP_NEIGHBOUR), ("fill", T.MAP_LAND), ("fill", T.MAP_SEA), ("line", T.MAP_BORDER)]
    assert all(l["below"] == "traces" for l in layers)
    tiles = [l for l in layers if l["sourcetype"] == "raster"]   # the street map, above the drawing, under the points
    assert layers[-len(tiles):] == tiles and all("{z}/{x}/{y}" in l["source"][0] and l["sourceattribution"] for l in tiles)
    M = q2[q2["lat"].notna()].copy()
    M["rate"], M["q"] = Mx.q2_rate(M), Mx.quartiles(Mx.q2_rate(M))
    fig = C2.map_figure(M, "quartile", basemap=bm)
    assert fig["layout"]["map"]["style"] == "white-bg" and len(fig["layout"]["map"]["layers"]) == 5 + len(C2.tile_layers())


def test_district_colours_are_fixed_per_district():
    """Each district keeps its colour whatever the filter or the order of the boxes (colour follows the entity)."""
    d24 = q1[q1["year"] == 2024]
    full = {t["name"]: t["marker"]["color"] for t in C1.box_by_district(d24)["data"]}
    part = {t["name"]: t["marker"]["color"] for t in C1.box_by_district(d24[d24["district"].isin(["הדרום", "חיפה"])])["data"]}
    assert len(set(full.values())) == len(full) == 7 and all(full[k] == v for k, v in part.items())
    assert set(full) == set(T.DISTRICT_ORDER)


def test_map_quartiles_and_clusters_cover_every_authority():
    M = q2.copy()
    M["rate"] = Mx.q2_rate(M)
    M["q"] = Mx.quartiles(M["rate"])
    fig = C2.map_figure(M, "quartile")
    assert sum(len(t["lat"]) for t in fig["data"]) == 257
    assert sorted(len(t["lat"]) for t in fig["data"]) == sorted(M["q"].value_counts().tolist())
    lab = CL["crime"]["by_k"]["3"]["labels"]
    M["cluster"] = M["key"].map(lab)
    fig = C2.map_figure(M[M["cluster"].notna()], "cluster")
    pts = [t for t in fig["data"] if t["name"].startswith("אשכול")]
    assert sum(len(t["lat"]) for t in pts) == len(lab)
    # 8.12: flagged authorities have no ring of their own; each is drawn once, inside its cluster
    assert len(pts) == len(fig["data"]) and all("חריגה" not in t["name"] for t in fig["data"])
    for k in CL["crime"]["by_k"]["3"]["far"]:
        assert sum(M.loc[M["key"] == k, "name"].iloc[0] in [c[0] for c in t["customdata"]] for t in pts) == 1


def test_outlier_explanation_and_sensitivity_leave_clusters_alone():
    for kk in ("3", "4"):
        info = CL["crime"]["by_k"][kk]
        flagged = set(info["tiny"]) | set(info["far"])
        w = info["without_flagged"]
        assert sorted(w["removed"]) == sorted(flagged) and w["of"] == len(info["labels"]) - len(flagged)
        assert 0 <= w["ari"] <= 1 and len(w["moved"]) < w["of"] and not set(w["moved"]) & flagged
        profs = Mx.outlier_profiles(q2, info["labels"], flagged, CATS, info)
        assert {o["key"] for o in profs} == flagged
        for o in profs:
            assert o["cluster"] == info["labels"][o["key"]] and o["records"] > 0
            assert all(0 <= v <= 100 and 0 <= m <= 100 for _, v, m in o["top"])
    # K=4: אשכול is alone in its cluster, so it is compared with all the other authorities
    profs = {o["name"]: o for o in Mx.outlier_profiles(q2, CL["crime"]["by_k"]["4"]["labels"], set(CL["crime"]["by_k"]["4"]["tiny"]), CATS, CL["crime"]["by_k"]["4"])}
    assert all(o["alone"] for o in profs.values())
    # the quarterly counts behind the timing sentence add up to the authority's classified records
    fq = json.load(open(os.path.join(ROOT, "data", "processed", "q2_meta.json")))["flagged_quarters"]
    for k, o in {o["key"]: o for o in Mx.outlier_profiles(q2, CL["crime"]["by_k"]["3"]["labels"], set(CL["crime"]["by_k"]["3"]["far"]), CATS, CL["crime"]["by_k"]["3"])}.items():
        assert sum(sum(fq[k]["counts"].get(c, [])) for c in CATS) == o["records"] and len(fq[k]["periods"]) == 12


def test_crosstab_rows_are_percent_and_heatmap_shows_them():
    ct = Mx.crosstab(CL["crime"]["by_k"]["3"]["labels"], CL["socio"]["by_k"]["3"]["labels"])
    assert np.allclose(ct["row_pct"].sum(axis=1), 100)
    assert ct["counts"].values.sum() == ct["n"]
    assert 0.3 < ct["cramers_v"] < 0.5          # 0.40 in the check of 7.12
    fig = C2.crosstab_heatmap(ct)
    assert np.allclose(np.array(fig["data"][0]["z"]).sum(axis=1), 100, atol=0.2)


def test_cluster_profiles_sizes_and_outliers():
    info = CL["crime"]["by_k"]["4"]
    prof, _ = Mx.cluster_profiles(q2, info["labels"], CATS, LAB, info)
    assert sorted(prof["n"].tolist(), reverse=True) == sorted(info["sizes"], reverse=True)
    tiny = prof[prof["tiny"]]
    assert len(tiny) == 1 and tiny["members"].iloc[0] == ["אשכול"]


def test_pca_axis_words():
    words = Mx.pca_axis_words(CL["crime"]["pca_loadings"], CL["crime"]["features"], LAB, 0)
    assert isinstance(words, str) and words


def test_user_requests_9_12_axes_and_labels():
    """9.12: the bubble chart is centred on "expected" and covers every bubble; the quarter panels' shared axis covers
    75% of the values (the rest are edge arrows); the composition chart's "n authorities" labels are isolated right to left."""
    import math
    from crimeviz import q3_metrics as M3
    from crimeviz.charts import q3 as C3
    items = [{"id": str(k), "label": "x", "x": x, "y": y, "size": 10, "cat": "property", "faint": False, "hollow": False, "tip": ""}
             for k, (x, y) in enumerate([(0.4, 0.7), (1.1, 1.05), (8.6, 1.2), (0.9, 0.3)])]
    fig = C3.bubbles(items, [(d["x"], d["y"]) for d in items], ["a", "b", "c", "d"], "x", "y", {"property": "רכוש"}, 10)
    xr, yr = fig["layout"]["xaxis"]["range"], fig["layout"]["yaxis"]["range"]
    assert abs(xr[0] + xr[1]) < 1e-9 and abs(yr[0] + yr[1]) < 1e-9          # symmetric around log10(1) = 0
    assert all(xr[0] <= math.log10(d["x"]) <= xr[1] and yr[0] <= math.log10(d["y"]) <= yr[1] for d in items)
    ticks = fig["layout"]["xaxis"]["tickvals"]
    gaps = [math.log10(b) - math.log10(a) for a, b in zip(ticks, ticks[1:])]
    assert min(gaps) >= (xr[1] - xr[0]) / 10 - 1e-9                          # no crowding around 1
    D3 = data.q3()
    profc = M3.profile(D3, M3.category_entities(D3), "season", list(D3.complete_years()))
    lo, hi = C3.quarter_range(profc)
    devs = [abs(math.log(v["ratio"])) for q in (1, 2, 3, 4) for r in M3.signature(profc, q) for v in r["vals"]]
    assert abs(lo * hi - 1) < 1e-9 and sum(d <= math.log(hi) + 1e-12 for d in devs) / len(devs) >= C3.COVER
    smaller = [L for L in C3.LIMITS if L < hi]
    assert all(sum(d <= math.log(L) for d in devs) / len(devs) < C3.COVER for L in smaller)   # the first that covers
    comp = Mx.ses_composition(q1[q1["year"] == 2024], CATS)
    top = C1.ses_composition(comp, CATS, LAB)["data"][0]
    assert all(t == T.rtl(f"{n} רשויות") for t, n in zip(top["text"], comp["n"]))

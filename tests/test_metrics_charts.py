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
    # the Sankey (level -> district -> character): every flow is over the population of its own level, so a level is as
    # high as its rate, and what a level sends into a district is what leaves the district for that level
    fl = Mx.sankey_flows(Y, "safety", CATS, T.DISTRICT_ORDER)
    nodes, links = fl["nodes"], fl["links"]
    assert fl["n_cities"] == 18
    pop = {l["level"]: S[S["name"].isin(l["cities"])]["population"].sum() for l in lv}
    left, right = [l for l in links if l["cat"] is None], [l for l in links if l["cat"]]
    for l in lv:
        for side in (left, right):
            assert sum(x["value"] for x in side if x["level"] == l["level"]) == pytest.approx(l["rate_classified"])
    for a in left:
        assert a["value"] == pytest.approx(sum(b["value"] for b in right if (b["level"], b["district"]) == (a["level"], a["district"])))
    for l in links:   # independent recount of every flow
        g = S[S["name"].isin(l["cities"])]
        n = sum(g["n_" + c].sum() for c in ([l["cat"]] if l["cat"] else CATS))
        assert set(g["district"]) == {l["district"]} and l["records"] == n > 0 and l["value"] == pytest.approx(n / pop[l["level"]] * 1000)
    assert sorted(c for l in left for c in l["cities"]) == sorted(S["name"])   # every city exactly once
    tr = C1.sankey(lv, fl, LAB)["data"][0]
    assert tr["link"]["value"] == [l["value"] for l in links] and len(tr["node"]["label"]) == len(nodes)
    assert not any(n["kind"] == "cat" and n["id"] == "other" for n in nodes)
    # the weighted rates of 2024, by sense of safety: low 49.5, middle 33.8, high 45.4 (all records), next to the names
    assert [round(l["rate_total"], 1) for l in lv] == [49.5, 33.8, 45.4]
    names = [a["text"] for a in C1.sankey(lv, fl, LAB)["layout"]["annotations"]]
    assert names[:3] == ["<b>נמוכה</b><br>49.5", "<b>בינונית</b><br>33.8", "<b>גבוהה</b><br>45.4"]


def test_a_clicked_band_lights_its_whole_path():
    Y = q1[q1["year"] == 2024]
    lv, links = Mx.level_rates(Y, "safety", CATS), (fl := Mx.sankey_flows(Y, "safety", CATS, T.DISTRICT_ORDER))["links"]
    lit = Mx.band_path(links, (0, "הדרום", None))              # from the left: on to every character, for that level only
    on = [l for l, o in zip(links, lit) if o]
    assert {(l["level"], l["district"]) for l in on} == {(0, "הדרום")} and {l["cat"] for l in on} == {None, *CATS}
    lit2 = Mx.band_path(links, (1, "ירושלים", "security"))     # from the right: that character, and what enters the district
    on = [l for l, o in zip(links, lit2) if o]
    assert {l["district"] for l in on} == {"ירושלים"} and {l["cat"] for l in on} == {None, "security"} and {l["level"] for l in on} == {1, 2}
    alpha = lambda f: [float(c.rsplit(",", 1)[1][:-1]) for c in f["data"][0]["link"]["color"]]
    assert all((a > 0.8) == o for a, o in zip(alpha(C1.sankey(lv, fl, LAB, lit)), lit))
    # the % under every character: its share of all the records of the district's survey cities
    S = Y.dropna(subset=["safety"])
    named = lambda fig: [a["text"] for a in fig["layout"]["annotations"]]
    for x in S["district"].unique():
        g, sh = S[S["district"] == x], Mx.district_shares(links, x)
        tot = sum(g["n_" + c].sum() for c in CATS)
        assert sum(sh.values()) == pytest.approx(100) and all(sh[c] == pytest.approx(g["n_" + c].sum() / tot * 100) for c in CATS)
        assert {f"<b>{LAB[c]}</b><br>{sh[c]:.1f}%" for c in CATS} <= set(named(C1.sankey(lv, fl, LAB, lit, sh)))
    assert {f"<b>{LAB[c]}</b>" for c in CATS} <= set(named(C1.sankey(lv, fl, LAB)))
    # one colour per district, on both sides of it
    hues = {}
    for l, c in zip(links, C1.sankey(lv, fl, LAB)["data"][0]["link"]["color"]):
        hues.setdefault(l["district"], set()).add(c.rsplit(",", 1)[0])
    assert all(len(h) == 1 for h in hues.values()) and len({next(iter(h)) for h in hues.values()}) == len(hues)


def test_a_clicked_group_keeps_its_colour_and_the_rest_fade():
    comp = Mx.ses_composition(q1[q1["year"] == 2024], CATS)
    fig = C1.ses_composition(comp, CATS, LAB, picked=3)
    for t in fig["data"][1:]:
        assert t["marker"]["opacity"] == [1 if i == 3 else 0.25 for i in range(len(comp))]
    assert fig["layout"]["yaxis"]["title"]["text"].startswith("<b>שיעור פשיעה</b>")
    assert all(t["marker"]["opacity"] == 1 for t in C1.ses_composition(comp, CATS, LAB)["data"][1:])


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
    """Each district has one colour of its own (colour follows the entity)."""
    assert len({T.district_color(d) for d in T.DISTRICT_ORDER}) == 7 == len(T.DISTRICT_ORDER)
    assert set(q1["district"]) == set(T.DISTRICT_ORDER)


def test_ordered_colours_go_from_light_to_dark():
    """Quartiles, survey levels, years and the heatmap: the colour shows the order (each step darker)."""
    def lum(h):
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    for ramp in (T.QUARTILE, T.LEVEL, T.YEAR, T.HEAT):
        L = [lum(c) for c in ramp]
        assert L == sorted(L, reverse=True), ramp
    years = [2021, 2022, 2023, 2024, 2025]
    assert [T.year_color(y, years) for y in years] == T.YEAR
    assert T.year_color(2021, years[:2]) == T.YEAR[0] and T.year_color(2022, years[:2]) == T.YEAR[-1]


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
    # flagged authorities have no mark of their own; each is drawn once, inside its cluster
    assert len(pts) == len(fig["data"]) and all("חריגה" not in t["name"] for t in fig["data"])
    for k in CL["crime"]["by_k"]["3"]["far"]:
        assert sum(M.loc[M["key"] == k, "name"].iloc[0] in [c[0] for c in t["customdata"]] for t in pts) == 1


def test_flagged_authorities_stay_in_the_clusters():
    """Outliers are only flagged: they keep their cluster."""
    for kk in ("3", "4"):
        info = CL["crime"]["by_k"][kk]
        assert set(info["tiny"]) | set(info["far"]) <= set(info["labels"])


def test_cluster_profiles_sizes_and_outliers():
    info = CL["crime"]["by_k"]["4"]
    prof, _ = Mx.cluster_profiles(q2, info["labels"], CATS, LAB, info)
    assert sorted(prof["n"].tolist(), reverse=True) == sorted(info["sizes"], reverse=True)
    tiny = prof[prof["tiny"]]
    assert len(tiny) == 1 and tiny["members"].iloc[0] == ["אשכול"]


def test_bubble_axes_quarter_range_and_composition_labels():
    """The bubble chart is centred on "expected" and covers every bubble; the quarter panels' shared axis covers 75% of
    the values (the rest are edge arrows); the composition chart labels each cluster with its number of authorities."""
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
    profc = M3.profile(D3, M3.category_entities(D3), list(D3.complete_years()))
    lo, hi = C3.quarter_range(profc)
    devs = [abs(math.log(v["ratio"])) for q in (1, 2, 3, 4) for r in M3.signature(profc, q) for v in r["vals"]]
    assert abs(lo * hi - 1) < 1e-9 and sum(d <= math.log(hi) + 1e-12 for d in devs) / len(devs) >= C3.COVER
    smaller = [L for L in C3.LIMITS if L < hi]
    assert all(sum(d <= math.log(L) for d in devs) / len(devs) < C3.COVER for L in smaller)   # the first that covers
    comp = Mx.ses_composition(q1[q1["year"] == 2024], CATS)
    top = C1.ses_composition(comp, CATS, LAB)["data"][0]
    assert top["text"] == [str(n) for n in comp["n"]]
    assert all(cd[1] == ("רשות אחת" if n == 1 else f"{n} רשויות") for cd, n in zip(top["customdata"], comp["n"]))


def test_cluster_chart_marks_the_selected_authorities_and_fades_the_rest():
    pts = {"a": [0.0, 1.0], "b": [1.0, 0.0], "c": [2.0, 2.0]}
    args = (pts, {"a": 1, "b": 2, "c": 1}, {"a": "אלף", "b": "בית", "c": "גימל"}, [0.4, 0.2], ["x", "y"], {1: "אשכול 1", 2: "אשכול 2"})
    f = C2.pca_scatter(*args, highlight={"b"})
    sel = [t for t in f["data"] if t["name"] == "רשויות שנבחרו"]
    assert len(sel) == 1 and sel[0]["x"] == [1.0] and sel[0]["customdata"] == [["בית"]]
    ops = {t["name"]: t["marker"]["opacity"] for t in f["data"] if t["name"].startswith("אשכול")}
    assert ops == {"אשכול 1": [0.18, 0.18], "אשכול 2": [0.85]}
    plain = C2.pca_scatter(*args)
    assert all(t["name"] != "רשויות שנבחרו" for t in plain["data"])
    assert all(o == 0.85 for t in plain["data"] if t["name"].startswith("אשכול") for o in t["marker"]["opacity"])


def test_crosstab_rows_are_percent_and_heatmap_shows_them():
    ct = Mx.crosstab(CL["crime"]["by_k"]["3"]["labels"], CL["socio"]["by_k"]["3"]["labels"])
    assert np.allclose(ct["row_pct"].sum(axis=1), 100)
    assert ct["counts"].values.sum() == ct["n"] == 255     # the two authorities without CBS data are left out
    assert 0.3 < ct["cramers_v"] < 0.5          # 0.40 in the check of 7.12
    fig = C2.crosstab_heatmap(ct, lambda c: "אבגדהו"[int(c) - 1])
    assert np.allclose(np.array(fig["data"][0]["z"]).sum(axis=1), 100, atol=0.2)
    assert [x.split(" (")[0] for x in fig["data"][0]["x"]] == ["קבוצה א", "קבוצה ב", "קבוצה ג"]


def test_equal_groups_and_their_weighted_rates():
    """Part ב of question 1 with wage, unemployment or education: five groups of about the same number of
    authorities, ordered by the variable, each with its weighted rate computed from its own records and residents."""
    d = q1[q1["year"] == 2024].reset_index(drop=True)
    labels, ranges = Mx.equal_groups(d["wage"], 5)
    sizes = labels.value_counts().sort_index().tolist()
    assert sum(sizes) == len(d) and max(sizes) - min(sizes) <= 1
    assert all(ranges[i][1] <= ranges[i + 1][0] for i in range(4))           # ordered, no overlap
    d["grp"] = labels
    comp = Mx.group_composition(d, "grp", CATS)
    for _, r in comp.iterrows():
        g = d[d["grp"] == r["group"]]
        assert r["rate"] == pytest.approx(g["offences"].sum() / g["population"].sum() * 1000)
    assert Mx.group_composition(d, "ses", CATS).drop(columns="group").equals(Mx.ses_composition(d, CATS).drop(columns="ses"))
    assert [Mx.n_groups(n) for n in (255, 25, 24, 16, 9, 8)] == [5, 5, 4, 4, 3, 2]


def test_spearman_matches_scipy_on_the_rows_that_have_both():
    from scipy.stats import spearmanr
    d = q1[q1["year"] == 2024]
    rho, p, n = Mx.spearman(d["wage"], d["rate"])
    assert n == len(d) == 257 and rho == pytest.approx(spearmanr(d["wage"], d["rate"]).statistic)
    assert round(rho, 2) == -0.30 and Mx.correlation_words(rho) == "קשר חלש"
    x = d["wage"].copy()
    x.iloc[:7] = float("nan")
    assert Mx.spearman(x, d["rate"])[2] == 250


def test_quartile_colours_stay_apart_on_the_map():
    """Ordered (each quartile darker) and far enough apart that any two read as different on the map: OKLab distance
    x100 at least 15 for every pair (the validator's floor for full colour vision; the single red ramp was 12)."""
    import itertools
    def oklab(h):
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        l, m, s = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                   0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
        l, m, s = l ** (1 / 3), m ** (1 / 3), s ** (1 / 3)
        return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)
    L = [oklab(c)[0] for c in T.QUARTILE]
    assert L == sorted(L, reverse=True)
    dist = [100 * sum((a - b) ** 2 for a, b in zip(oklab(x), oklab(y))) ** 0.5 for x, y in itertools.combinations(T.QUARTILE, 2)]
    assert min(dist) >= 15


def test_the_map_fades_everything_but_the_chosen_authorities():
    M = q2[q2["lat"].notna()].copy()
    M["rate"], M["q"] = Mx.q2_rate(M), Mx.quartiles(Mx.q2_rate(M))
    M["cluster"] = M["key"].map({k: int(v) for k, v in CL["crime"]["by_k"]["3"]["labels"].items()})
    for by in ("quartile", "cluster"):
        seen = {}
        for t in C2.map_figure(M, by, highlight={"חיפה", "אילת"})["data"]:
            if t["name"] != "רשויות שנבחרו":
                seen.update(zip([c[0] for c in t["customdata"]], t["marker"]["opacity"]))
        assert len(seen) == len(M) and all(o == (1 if n in ("חיפה", "אילת") else 0.2) for n, o in seen.items())
        # nothing chosen, or a chosen authority that the population filter hides: nothing fades
        for names in ((), {"אין כזו"}):
            assert all(t["marker"]["opacity"] == 0.88 for t in C2.map_figure(M, by, highlight=names)["data"])

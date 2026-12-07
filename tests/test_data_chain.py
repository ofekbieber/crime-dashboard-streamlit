"""
The data chain: source files -> processing -> joins -> measures. Each check recomputes a number by a route
independent of the pipeline (other code, other joins) and compares it with the processed data the dashboard reads.
Checks that need the raw police files are skipped when data/raw/police is empty (e.g. on GitHub).
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PROC = os.path.join(ROOT, "data", "processed")
CBS = os.path.join(ROOT, "data", "raw", "cbs")
POLICE = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "police", "*.csv")))
needs_police = pytest.mark.skipif(not POLICE, reason="raw police files not present (data/raw/police)")

q1 = pd.read_csv(os.path.join(PROC, "q1_authorities.csv"))
q1m = json.load(open(os.path.join(PROC, "q1_meta.json"), encoding="utf-8"))
q2 = pd.read_csv(os.path.join(PROC, "q2_authorities.csv"))
q2m = json.load(open(os.path.join(PROC, "q2_meta.json"), encoding="utf-8"))
q3 = json.load(open(os.path.join(PROC, "q3_quarterly.json"), encoding="utf-8"))
CFG = json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))
CATS = [c["id"] for c in CFG["categories"]]


@pytest.fixture(scope="module")
def police():
    frames = []
    for p in POLICE:
        for enc in ("cp1255", "utf-8-sig", "utf-8"):
            try:
                frames.append(pd.read_csv(p, encoding=enc, dtype=str, usecols=["FictiveIDNumber", "Year", "Quarter", "YeshuvKod", "municipalName", "StatisticGroupKod", "StatisticTypeKod"]))
                break
            except UnicodeDecodeError:
                continue
    d = pd.concat(frames, ignore_index=True)
    return d[~d["StatisticGroupKod"].str.strip().isin(["-1", "1300"])]


def lamas(year):
    return pd.read_excel(os.path.join(CBS, f"lamas_{year}.xlsx"), sheet_name=1, header=None)


# ---------------------------------------------------------------- CBS columns
def test_cbs_headers_are_the_variables_we_name():
    for y in (2023, 2024):
        L = lamas(y)
        head = lambda j: " ".join(str(L.iloc[r, j]) for r in range(1, 6))
        assert "אוכלוסייה בסוף השנה" in head(12) and "שטח" in head(10)
        assert "מדד חברתי-כלכלי" in head(250) and "2021" in head(250)
        assert "שכר ממוצע" in head(138) and "דמי אבטלה" in head(105) and "בעלי תארים" in head(171) and "יחס תלות" in head(33)


def test_q1_cbs_values_equal_the_cbs_files():
    for y in (2023, 2024):
        L = lamas(y)
        T = pd.DataFrame({"code": pd.to_numeric(L[1], errors="coerce"), "status": L[3].astype(str).str.strip(), "pop": pd.to_numeric(L[12], errors="coerce"),
                          "ses": pd.to_numeric(L[250], errors="coerce"), "wage": pd.to_numeric(L[138], errors="coerce")}).dropna(subset=["code"])
        T["key"] = T["status"].eq("מועצה אזורית").map({True: "R", False: "S"}) + T["code"].astype(int).astype(str)
        T = T.drop_duplicates("key").set_index("key")
        Y = q1[q1["year"] == y].set_index("key")
        assert (Y["population"] == T.loc[Y.index, "pop"]).all()
        assert (Y["ses"] == T.loc[Y.index, "ses"]).all()
        assert np.allclose(Y["wage"], T.loc[Y.index, "wage"], equal_nan=True)


def test_q2_socio_from_lamas_2023_as_in_q1():
    m = q2.merge(q1[q1["year"] == 2023][["key", "ses", "wage", "population"]], on="key", suffixes=("", "_q1"))
    assert len(m) >= 250
    assert (m["ses"] == m["ses_q1"]).all() and np.allclose(m["wage"], m["wage_q1"], equal_nan=True) and (m["population"] == m["population_q1"]).all()


# ---------------------------------------------------------------- joins and counts
def test_q1_police_counts_reproduce_part1_file():
    assert q1m["count_check"]["same"] == q1m["count_check"]["of"] == len(q1)
    assert q1m["classes_add_up"]
    assert (q1[[f"n_{c}" for c in CATS] + ["n_other"]].sum(axis=1) == q1["offences"]).all()


def test_q2_every_valid_record_assigned_once_or_reported():
    assert q2m["records_assigned"] + sum(q2m["unassigned"].values()) == q2m["records_valid"]
    assert int(q2["total"].sum()) == q2m["records_assigned"]
    assert q2["key"].is_unique and len(q2) == 257


def test_q2_density_and_judea_samaria():
    S = q2.dropna(subset=["area"])
    assert np.allclose(S["density"], S["population"] / S["area"])
    assert q2["density"].isna().sum() == q2["area"].isna().sum() == len(q2m["no_density"]) == 24


def test_q2_coordinates_inside_israel():
    assert q2["lat"].notna().all() and q2["lat"].between(29.4, 33.4).all() and q2["lon"].between(34.2, 35.95).all()
    nm = q2.set_index("name")
    assert abs(nm.loc["נווה מדבר", "lat"] - 31.02417) < 1e-6   # Bir Hadaj (team decision 11)


@needs_police
def test_independent_recount_cities_and_regional_council(police):
    d = police[police["Year"].isin(["2022", "2023", "2024"])]
    haifa = int((pd.to_numeric(d["YeshuvKod"], errors="coerce") == 4000).sum())
    assert haifa == int(q2.loc[q2["name"] == "חיפה", "total"].iloc[0])
    mj = int(d["municipalName"].fillna("").str.contains("מטה יהודה").sum())
    assert mj == int(q2.loc[q2["name"] == "מטה יהודה", "total"].iloc[0])
    ta24 = int(((pd.to_numeric(police["YeshuvKod"], errors="coerce") == 5000) & (police["Year"] == "2024")).sum())
    assert ta24 == int(q1[(q1["year"] == 2024) & (q1["name"].str.startswith("תל אביב"))]["offences"].iloc[0])


@needs_police
def test_independent_q3_cases_per_quarter(police):
    d = police.assign(period=police["Year"].str.strip() + "-" + police["Quarter"].str.strip().str.upper())
    cases = d.groupby("period")["FictiveIDNumber"].nunique()
    assert [int(cases[p]) for p in q3["periods"]] == q3["total"]["cases"]
    by_type = {t: c["id"] for c in CFG["categories"] for t in c.get("types", [])}
    by_group = {g: c["id"] for c in CFG["categories"] for g in c.get("groups", [])}
    d["cat"] = [by_type.get(t.strip(), by_group.get(g.strip(), "other")) for t, g in zip(d["StatisticTypeKod"], d["StatisticGroupKod"])]
    for cat in ("security", "violence"):
        s = d[d["cat"] == cat].groupby("period")["FictiveIDNumber"].nunique()
        assert [int(s.get(p, 0)) for p in q3["periods"]] == q3["categoryCases"]["national"][cat]


def test_q3_non_offences_removed_and_reported():
    ex = q3["meta"]["excluded"]
    assert set(ex) == {"2021", "2022", "2023", "2024", "2025"} and all(v["records"] > 0 for v in ex.values())
    assert not any(g["code"] in ("-1", "1300") for g in q3["groups"])


def test_q3_category_definition_matches_config():
    key = ";".join(c["id"] + ":" + ",".join(c.get("groups", [])) + "|" + ",".join(c.get("types", [])) for c in CFG["categories"])
    assert q3["categoryCases"]["key"] == key


# ---------------------------------------------------------------- clusters
def test_cluster_labels_reproduce_with_sklearn():
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    from sklearn.preprocessing import StandardScaler
    cl = json.load(open(os.path.join(PROC, "q2_clusters.json"), encoding="utf-8"))
    has = q2[q2[[f"n_{c}" for c in CATS]].sum(axis=1) > 0]
    sh = has[[f"n_{c}" for c in CATS]].div(has[[f"n_{c}" for c in CATS]].sum(axis=1), axis=0) * 100
    lab = KMeans(3, random_state=42, n_init=10).fit_predict(StandardScaler().fit_transform(sh.values))
    stored = [cl["crime"]["by_k"]["3"]["labels"][k] for k in has["key"]]
    assert adjusted_rand_score(lab, stored) == 1.0
    k3 = cl["crime"]["by_k"]["3"]
    assert sorted(k3["sizes"], reverse=True) == [117, 78, 62] and not k3["tiny"]
    names = dict(zip(q2["key"], q2["name"]))
    assert {names[k] for k in k3["far"]} == {"אשכול", "בסמ\"ה", "בית אל"}
    assert [names[k] for k in cl["crime"]["by_k"]["4"]["tiny"]] == ["אשכול"]

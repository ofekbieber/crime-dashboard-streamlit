"""
build_q2.py — data for research question 2 (physical and spatial characteristics).

Rows          the local authorities of lamas_2023 (257). Population: end of 2023, the middle of 2022-2024.
Offences      valid police records 2022-2024 assigned with common.assign; counts by offence character + other.
Rate          records / (population x 3) x 1,000 (per 1,000 residents per year, as in part 2).
Density       population / jurisdiction area (lamas_2023 columns 12 / 10). Judea and Samaria authorities have no
              jurisdiction area in the CBS file, so they have no density (team decision 8: kept out of the density
              charts, kept everywhere else).
Socio         lamas_2023, the same file and columns as part 1 (team decision 7): SES cluster (index 2021), average
              wage of salaried employees (2022), % receiving unemployment benefits, dependency ratio, % degree holders.
Clusters      as in part 2: StandardScaler on the shares of the seven characters, KMeans(K, random_state=42,
              n_init=10), K = 2..6, PCA(2). Per K: sizes, silhouette, stability (mean adjusted Rand index against 20
              other seeds) and outlier flags. Outliers stay in the computation (team decision 4); they are only
              flagged: "tiny" = member of a cluster with fewer than 3 authorities, "far" = distance from its own
              cluster centre with a robust z-score above FAR_Z = 6 (median and MAD of all distances). Distances are
              right-skewed, so the usual 3.5 flags the continuous tail (11 authorities at K=3, all between 3.8 and
              4.7); above 6 only authorities clearly apart remain (at K=3: Eshkol 22.7, Basma 13.3, Beit El 9.0).
              The same for the socio-economic variables.
Output        data/processed/q2_authorities.csv, q2_clusters.json, q2_meta.json
"""
import os
import numpy as np
from scipy.optimize import linear_sum_assignment
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
import common as C

YEARS = [2022, 2023, 2024]
KS = [2, 3, 4, 5, 6]
SOCIO = ["ses", "wage", "unemp", "dependency", "acad"]
FAR_Z = 6.0


def density_group(d):
    if d is None or not np.isfinite(d):
        return None
    return "high" if d > 3000 else ("mid" if d >= 1000 else "low")


def sensitivity(X, keys, lab, k, flagged):
    """How much the flagged authorities (tiny cluster or far from their centre) move the others: the same
    standardisation and K-Means run again without them, compared with the published labels of everyone else.
    ari = adjusted Rand index (1 = the same grouping); moved = authorities whose cluster changes after the best
    matching of the cluster numbers. Like for like: a cluster made only of flagged authorities is left out of the
    re-run (k_rerun = k minus those clusters), so the others are not forced into an extra group. Only reported on the
    page; the published clusters keep every authority."""
    if not flagged:
        return None
    keep = [i for i, kk in enumerate(keys) if kk not in flagged]
    old = np.asarray(lab)[keep]
    k2 = len(set(old.tolist()))
    Z2 = StandardScaler().fit_transform(np.asarray(X)[keep])
    lab2 = KMeans(n_clusters=k2, random_state=42, n_init=10).fit_predict(Z2)
    cont = np.zeros((k, k2))
    for a, b in zip(old, lab2):
        cont[a, b] += 1
    rows, cols = linear_sum_assignment(-cont)
    to_old = {int(c): int(r) for r, c in zip(rows, cols)}
    moved = [keys[i] for i, b in zip(keep, lab2) if to_old[int(b)] != int(lab[i])]
    return {"removed": sorted(flagged), "k_rerun": k2, "ari": round(float(adjusted_rand_score(old, lab2)), 3), "moved": moved, "of": len(keep)}


def flagged_quarters(m, crime):
    """Records by quarter and offence character for every authority flagged (tiny or far) at any K, so the page can
    say when its unusual records were made. Counts only; nothing here feeds the clustering."""
    keys = sorted({kk for v in crime.values() for kk in v["tiny"] + v["far"]})
    g = m[m["key"].isin(keys)]
    out = {}
    for kk in keys:
        t = g[g["key"] == kk].groupby([g["Year"] + "-" + g["Quarter"], "cat"]).size().unstack(fill_value=0)
        out[kk] = {"periods": t.index.tolist(), "counts": {c: [int(v) for v in t[c]] for c in t.columns}}
    return out


def cluster_all(X, keys):
    Z = StandardScaler().fit_transform(X)
    out = {}
    for k in KS:
        km = KMeans(n_clusters=k, random_state=42, n_init=10).fit(Z)
        lab = km.labels_
        dist = np.linalg.norm(Z - km.cluster_centers_[lab], axis=1)
        mad = np.median(np.abs(dist - np.median(dist))) * 1.4826
        rz = (dist - np.median(dist)) / mad if mad > 0 else np.zeros_like(dist)
        sizes = np.bincount(lab, minlength=k)
        others = [KMeans(n_clusters=k, random_state=s, n_init=10).fit_predict(Z) for s in range(1, 21)]
        out[str(k)] = {
            "labels": {kk: int(l) + 1 for kk, l in zip(keys, lab)},
            "sizes": [int(sizes[c]) for c in range(k)],
            "silhouette": round(float(silhouette_score(Z, lab)), 3),
            "stability_ari": round(float(np.mean([adjusted_rand_score(lab, o) for o in others])), 3),
            "tiny": [kk for kk, l in zip(keys, lab) if sizes[l] < 3],
            "far": [kk for kk, z in zip(keys, rz) if z > FAR_Z],
            "robust_z": {kk: round(float(z), 2) for kk, z in zip(keys, rz)},
        }
        out[str(k)]["without_flagged"] = sensitivity(X, keys, lab, k, set(out[str(k)]["tiny"]) | set(out[str(k)]["far"]))
    pca = PCA(n_components=2, random_state=42).fit(Z)
    P = pca.transform(Z)
    loadings = pca.components_.T  # variables x 2
    return out, {kk: [round(float(a), 4), round(float(b), 4)] for kk, (a, b) in zip(keys, P)}, \
        [round(float(v), 4) for v in pca.explained_variance_ratio_], [[round(float(v), 4) for v in row] for row in loadings]


def build(police):
    A = C.authorities(2023)
    A["density"] = A["population"] / A["area"]
    A["density_group"] = A["density"].map(density_group)
    xy = C.coordinates(A)
    A["lat"], A["lon"], A["coord_source"] = [p[0] for p in xy], [p[1] for p in xy], [p[2] for p in xy]

    d = police[police["Year"].isin([str(y) for y in YEARS])]
    n_read, d = len(d), d[d["valid"]].copy()
    d["key"], reason = C.assign(d, A)
    m = d.dropna(subset=["key"])
    cnt = m.groupby(["key", "cat"]).size().unstack(fill_value=0)
    for c in C.CATEGORY_IDS + ["other"]:
        A["n_" + c] = A["key"].map(cnt[c] if c in cnt.columns else {}).fillna(0).astype(int)
    A["total"] = A[C.COUNT_COLS].sum(axis=1)
    A["cases"] = A["key"].map(m.groupby("key")["FictiveIDNumber"].nunique()).fillna(0).astype(int)
    A["rate"] = A["total"] / (A["population"] * len(YEARS)) * 1000

    # ---- clusters on the composition (authorities with classified records)
    has = A[A[["n_" + c for c in C.CATEGORY_IDS]].sum(axis=1) > 0].reset_index(drop=True)
    cl = has[["n_" + c for c in C.CATEGORY_IDS]]
    shares = cl.div(cl.sum(axis=1), axis=0) * 100
    crime, crime_pca, crime_var, crime_load = cluster_all(shares.values, has["key"].tolist())
    soc = A.dropna(subset=SOCIO).reset_index(drop=True)
    socio, socio_pca, socio_var, socio_load = cluster_all(soc[SOCIO].values, soc["key"].tolist())

    cols = ["key", "name", "code", "status", "district", "population", "area", "density", "density_group", "density_cbs",
            "lat", "lon", "coord_source", "dist_ta"] + C.COUNT_COLS + ["total", "cases", "rate"] + SOCIO
    meta = {
        "years": YEARS, "records_read": int(n_read), "records_valid": int(len(d)), "records_assigned": int(d["key"].notna().sum()),
        "unassigned": {k: int(v) for k, v in reason.value_counts().items()},
        "authorities": int(len(A)), "authorities_with_records": int((A["total"] > 0).sum()),
        "by_status": {s: int((A["status"] == s).sum()) for s in C.STATUSES},
        "no_density": A[A["density"].isna()]["name"].tolist(),
        "coords_missing": A[A["lat"].isna()]["name"].tolist(),
        "coords_corrected": A[A["coord_source"].notna() & (A["coord_source"] != "city_coordinates.csv")]["name"].tolist(),
        "flagged_quarters": flagged_quarters(m, crime),
        "socio_rows": int(len(soc)), "socio_columns": {v: C.header(2023, j) for v, j in zip(SOCIO, [250, 138, 105, 33, 171])},
    }
    clusters = {"crime": {"features": C.CATEGORY_IDS, "by_k": crime, "pca": crime_pca, "pca_var": crime_var, "pca_loadings": crime_load},
                "socio": {"features": SOCIO, "by_k": socio, "pca": socio_pca, "pca_var": socio_var, "pca_loadings": socio_load}}
    return A[cols], clusters, meta


if __name__ == "__main__":
    police, info = C.read_police(years=YEARS)
    A, clusters, meta = build(police)
    C.write_csv(A, os.path.join(C.OUT_DIR, "q2_authorities.csv"))
    C.write_json(clusters, os.path.join(C.OUT_DIR, "q2_clusters.json"))
    C.write_json(meta, os.path.join(C.OUT_DIR, "q2_meta.json"))
    print(meta["records_assigned"], meta["authorities_with_records"], {k: (v["sizes"], v["silhouette"], v["stability_ari"], v["tiny"], v["far"]) for k, v in clusters["crime"]["by_k"].items()})

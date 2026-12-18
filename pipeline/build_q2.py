"""Data for research question 2: authorities of the 2023 CBS file with their records 2022-2024, rate, density, socio-
economic variables, and K-means clusters of the offence shares (K = 2..6) with outlier flags (docs/DATA.md)."""
import os
import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
import common as C

YEARS = [2022, 2023, 2024]
KS = [2, 3, 4, 5, 6]
SOCIO = ["ses", "wage", "unemp", "dependency", "acad"]
FAR_Z = 6.0   # "far" outlier: robust z-score of the distance to its cluster centre above this (median and MAD)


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
    pca = PCA(n_components=2, random_state=42).fit(Z)
    P = pca.transform(Z)
    loadings = pca.components_.T  # variables x 2
    return out, {kk: [round(float(a), 4), round(float(b), 4)] for kk, (a, b) in zip(keys, P)}, \
        [round(float(v), 4) for v in pca.explained_variance_ratio_], [[round(float(v), 4) for v in row] for row in loadings]


def build(police):
    A = C.authorities(2023)
    A["density"] = A["population"] / A["area"]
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

    cols = ["key", "name", "code", "status", "district", "population", "area", "density", "density_cbs",
            "lat", "lon", "coord_source", "dist_ta"] + C.COUNT_COLS + ["total", "cases", "rate"] + SOCIO
    meta = {
        "years": YEARS, "records_read": int(n_read), "records_valid": int(len(d)), "records_assigned": int(d["key"].notna().sum()),
        "unassigned": {k: int(v) for k, v in reason.value_counts().items()},
        "authorities": int(len(A)), "authorities_with_records": int((A["total"] > 0).sum()),
        "no_density": A[A["density"].isna()]["name"].tolist(),
        "coords_missing": A[A["lat"].isna()]["name"].tolist(),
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

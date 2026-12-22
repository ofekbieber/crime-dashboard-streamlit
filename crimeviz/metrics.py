"""Measures for research questions 1 and 2. A group's rate is always its total records over its total population
x 1,000, never a sum or mean of member rates; intervals are 95% Poisson intervals of the count (Byar)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, spearmanr

LEVELS = ["נמוכה", "בינונית", "גבוהה"]


def poisson_ci(n):
    """95% interval for a Poisson count n (Byar's approximation of the exact interval)."""
    z = 1.959964
    lo = 0.0 if n == 0 else n * (1 - 1 / (9 * n) - z / (3 * math.sqrt(n))) ** 3
    m = n + 1
    hi = m * (1 - 1 / (9 * m) + z / (3 * math.sqrt(m))) ** 3
    return lo, hi


def weighted_rate(df, count_col, pop_col="population", years=1):
    pop = df[pop_col].sum()
    return float(df[count_col].sum() / (pop * years) * 1000) if pop > 0 else float("nan")


def survey_levels(df, var):
    """Three equal-count levels of a survey variable (pd.qcut into thirds). Rows without a survey value are dropped."""
    d = df.dropna(subset=[var]).copy()
    d["level"] = pd.qcut(d[var], 3, labels=False)
    return d


def level_rates(df, var, cats):
    """Per survey level: cities, population, records and the weighted rate per 1,000 of every character and in
    total. All rates of one level share one denominator (the population of its cities), so the seven characters add up
    to rate_classified; rate_total also holds the unclassified police group 1200 ("שאר עבירות", 0.05% of records)."""
    d = survey_levels(df, var)
    out = []
    for lv in range(3):
        g = d[d["level"] == lv]
        pop = int(g["population"].sum())
        row = {"level": lv, "label": LEVELS[lv], "cities": g.sort_values(var)["name"].tolist(), "districts": sorted(g["district"].unique()),
               "n": int(len(g)), "population": pop, "records": int(g["offences"].sum()),
               "range": (float(g[var].min()), float(g[var].max())) if len(g) else (None, None)}
        for c in cats + ["other"]:
            row["rate_" + c] = float(g["n_" + c].sum() / pop * 1000) if pop else float("nan")
        row["rate_classified"] = float(sum(g["n_" + c].sum() for c in cats) / pop * 1000) if pop else float("nan")
        row["rate_total"] = float(g["offences"].sum() / pop * 1000) if pop else float("nan")
        out.append(row)
    return out


def sankey_flows(df, var, cats, district_order=None):
    """Survey level -> CBS district -> offence character, normalised by level: every flow is divided by the population
    of its own level, so a level is as high as its crime rate and levels with many residents are not wider for that.

        flow  level L -> district d                     = records (7 characters) of the cities in L and d / population of L x 1,000
        flow  district d -> character c, share of L     = records of c in the cities in L and d / population of L x 1,000

    The second kind is kept apart by level, so what enters a district from a level is what leaves it for that level (and
    a level can be followed through the whole chart). A district or a character gathers flows with different
    denominators, so its height is not its own rate: "rate" on a district node is, and is what the tooltip shows.
    Only flows with a positive value are returned.
    Returns nodes (levels, districts, characters in this order) and links."""
    d = survey_levels(df, var)
    d["classified"] = sum(d["n_" + c] for c in cats)
    present = sorted(d["district"].unique(), key=lambda x: (district_order or []).index(x) if x in (district_order or []) else 99)
    used = [c for c in cats if d["n_" + c].sum() > 0]
    nodes = [{"kind": "level", "id": lv} for lv in range(3)]
    for x in present:
        g = d[d["district"] == x]
        nodes.append({"kind": "district", "id": x, "cities": g.sort_values(var)["name"].tolist(), "rate": weighted_rate(g, "offences")})
    nodes += [{"kind": "cat", "id": c, "rate": weighted_rate(d, "n_" + c)} for c in used]
    idx = {(n["kind"], n["id"]): i for i, n in enumerate(nodes)}
    k = {lv: 1000.0 / d.loc[d["level"] == lv, "population"].sum() for lv in range(3)}
    cell = {(lv, x): g for (lv, x), g in d.groupby(["level", "district"])}
    links = []
    for lv in range(3):
        for x in present:
            g = cell.get((lv, x))
            if g is not None and g["classified"].sum() > 0:
                links.append({"source": idx[("level", lv)], "target": idx[("district", x)], "value": float(g["classified"].sum() * k[lv]),
                              "level": lv, "district": x, "cat": None, "cities": g.sort_values(var)["name"].tolist(),
                              "records": int(g["classified"].sum())})
    for x in present:
        for c in used:
            for lv in range(3):
                g = cell.get((lv, x))
                if g is not None and g["n_" + c].sum() > 0:
                    links.append({"source": idx[("district", x)], "target": idx[("cat", c)], "value": float(g["n_" + c].sum() * k[lv]),
                                  "level": lv, "district": x, "cat": c, "cities": g.sort_values(var)["name"].tolist(),
                                  "records": int(g["n_" + c].sum())})
    return {"nodes": nodes, "links": links, "n_cities": int(len(d))}


def band_path(links, band):
    """The links on the path of a clicked band. band = (level, district, character or None). A band on the left lights
    that level's way through the district to every character; a band on the right lights the whole flow of the
    district to that character, and what enters the district."""
    lv, x, c = band
    if c is None:
        return [l["level"] == lv and l["district"] == x for l in links]
    return [l["district"] == x and l["cat"] in (None, c) for l in links]


def district_shares(links, district):
    """What the offences of a district (its cities in the survey) are made of: each character's % of all its records.
    The seven add up to 100."""
    n = {}
    for l in links:
        if l["cat"] and l["district"] == district:
            n[l["cat"]] = n.get(l["cat"], 0) + l["records"]
    total = sum(n.values())
    return {k: v / total * 100 for k, v in n.items()}


def group_composition(df, col, cats):
    """Per value of column col (a socio-economic cluster, or a group from equal_groups): authorities, population,
    weighted total rate (all valid records / population) with its 95% interval, and the composition: each character's
    share of the group's classified records (the seven add up to 100%; the unclassified police group 1200 is counted
    in the rate, not in the composition, as everywhere in the project). Also the range of col in the group."""
    rows = []
    for v, g in df.groupby(col):
        rec = g["offences"].sum()
        pop = g["population"].sum()
        row = {"group": int(v), "n": int(len(g)), "population": int(pop), "records": int(rec), "rate": float(rec / pop * 1000),
               "rate_ci": tuple(x * 1000 / pop for x in poisson_ci(int(rec))), "mean_rate": float(g["rate"].mean())}
        classified = sum(g["n_" + c].sum() for c in cats)
        row["unclassified"] = int(g["n_other"].sum())
        for c in cats:
            row["share_" + c] = float(g["n_" + c].sum() / classified * 100) if classified else float("nan")
        rows.append(row)
    return pd.DataFrame(rows).sort_values("group").reset_index(drop=True)


def ses_composition(df, cats):
    """group_composition by the CBS socio-economic cluster (column ses)."""
    return group_composition(df, "ses", cats).rename(columns={"group": "ses"})


def equal_groups(values, n):
    """Group number (0 = lowest) of each value in n groups of about equal size, by rank (so equal values never
    leave a group empty), with the lowest and highest value in every group: (labels, [(low, high), ...])."""
    v = pd.Series(values, dtype=float)
    labels = pd.qcut(v.rank(method="first"), n, labels=False).astype(int)
    ranges = [(float(v[labels == g].min()), float(v[labels == g].max())) for g in range(n)]
    return labels, ranges


def n_groups(n_authorities):
    """How many equal groups a variable is cut into: five when there are at least 25 authorities (5 or more in each),
    fewer for a narrow filter."""
    return 5 if n_authorities >= 25 else 4 if n_authorities >= 16 else 3 if n_authorities >= 9 else 2


def spearman(x, y):
    """Spearman's rank correlation of two columns over the rows that have both: (rho, p, n)."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(d) < 3:
        return float("nan"), float("nan"), int(len(d))
    r = spearmanr(d["x"], d["y"])
    return float(r.statistic), float(r.pvalue), int(len(d))


def correlation_words(rho):
    """Plain words for a correlation (|rho| under 0.1 / 0.3 / 0.5, the usual reading)."""
    a = abs(rho)
    return "כמעט אין קשר" if a < 0.1 else ("קשר חלש" if a < 0.3 else ("קשר בינוני" if a < 0.5 else "קשר חזק"))


# ------------------------------------------------------------------ question 2
YEARS_Q2 = 3   # question 2 counts records over 2022-2024


def q2_rate(df, cat=None):
    """Records per 1,000 residents per year, 2022-2024 (cat=None: all records)."""
    col = "total" if cat in (None, "all") else "n_" + cat
    return df[col] / (df["population"] * YEARS_Q2) * 1000


def quartiles(rates):
    """Quartile (0-3) of each rate among the authorities given (pd.qcut)."""
    return pd.qcut(rates, 4, labels=False)


def cluster_shares(df, cats):
    c = df[["n_" + x for x in cats]]
    return c.div(c.sum(axis=1).replace(0, np.nan), axis=0) * 100


def cluster_profiles(df, labels, cats, cat_labels, k_info):
    """One row per cluster: authorities, members when it is tiny, defining traits (characters whose mean share is
    furthest above the mean of all authorities) and mean rate. Outliers ('tiny' or 'far') are listed."""
    d = df[df["key"].isin(labels)].copy()
    d["cluster"] = d["key"].map(labels)
    sh = cluster_shares(d, cats)
    overall = sh.mean()
    rows = []
    for c, g in d.groupby("cluster"):
        m = sh.loc[g.index].mean()
        ratio = (m / overall.replace(0, np.nan)).fillna(0)
        traits = [(cat, float(m["n_" + cat]), float(ratio["n_" + cat])) for cat in cats
                  if m["n_" + cat] >= 2 and ratio["n_" + cat] >= 1.25]
        traits.sort(key=lambda t: -t[2])
        low = [(cat, float(m["n_" + cat]), float(ratio["n_" + cat])) for cat in cats if m["n_" + cat] >= 2 and ratio["n_" + cat] <= 0.8]
        low.sort(key=lambda t: t[2])
        rows.append({"cluster": int(c), "n": int(len(g)), "members": g["name"].tolist() if len(g) <= 2 else [],
                     "traits": " · ".join(f"{cat_labels[t[0]]} {t[1]:.0f}% (פי {t[2]:.1f})" for t in traits[:2]) or "קרוב לממוצע",
                     "low": " · ".join(f"{cat_labels[t[0]]} {t[1]:.0f}% (פי {t[2]:.1f})" for t in low[:2]),
                     "mean_shares": {cat: float(m["n_" + cat]) for cat in cats},
                     "rate": float(q2_rate(g).mean()), "weighted_rate": weighted_rate(g, "total", years=YEARS_Q2),
                     "tiny": len(g) < 3})
    return pd.DataFrame(rows), {"overall": {cat: float(overall["n_" + cat]) for cat in cats}}


def pca_axis_words(loadings, features, labels, index):
    """What a PCA axis contrasts: the (up to) two features with the largest positive and negative loadings."""
    col = [row[index] for row in loadings]
    order = sorted(range(len(col)), key=lambda i: col[i])
    neg = [labels.get(features[i], features[i]) for i in order[:2] if col[i] < -0.2]
    pos = [labels.get(features[i], features[i]) for i in order[::-1][:2] if col[i] > 0.2]
    if pos and neg:
        return f"{' ו'.join(pos)} מול {' ו'.join(neg)}"
    return " ו".join(pos or neg) or "ללא כיוון בולט"


def crosstab(crime_labels, socio_labels):
    """Crime-composition cluster x socio-economic group for authorities in both: counts, row percentages
    (the share of each crime cluster's authorities in every socio-economic group), Cramér's V and the chi-square
    p-value (with the smallest expected count, since the test is unreliable below 5)."""
    keys = [k for k in crime_labels if k in socio_labels]
    ct = pd.crosstab(pd.Series([crime_labels[k] for k in keys], name="crime"), pd.Series([socio_labels[k] for k in keys], name="socio"))
    row_pct = ct.div(ct.sum(axis=1), axis=0) * 100
    chi2, p, dof, expected = chi2_contingency(ct)
    n = int(ct.values.sum())
    v = math.sqrt(chi2 / n / (min(ct.shape) - 1)) if min(ct.shape) > 1 else float("nan")
    return {"counts": ct, "row_pct": row_pct, "n": n, "cramers_v": v, "p": float(p), "min_expected": float(expected.min())}


def strength_words(v):
    """Plain words for Cramér's V (Cohen's conventions for this table size are roughly 0.1 / 0.3 / 0.5)."""
    return "חלש" if v < 0.2 else ("בינוני" if v < 0.4 else "חזק")


def separation_words(silhouette):
    """Plain words for a silhouette coefficient (Kaufman & Rousseeuw's usual reading)."""
    if silhouette < 0.25:
        return "חלשה"
    if silhouette < 0.5:
        return "בינונית"
    if silhouette < 0.7:
        return "סבירה"
    return "חזקה"

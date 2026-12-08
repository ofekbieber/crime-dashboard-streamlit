"""
metrics.py — every measure of research questions 1 and 2, defined once (no Streamlit, no Plotly here).

Rate of one authority      records / population x 1,000 (question 1: one year; question 2: per year over 3 years,
                           records / (population x 3) x 1,000)
Weighted rate of a group   sum of records / sum of population x 1,000 — never the sum or mean of the members'
                           rates, so a small town does not weigh as much as a large city (team decisions 1, 2)
Count interval             95% Poisson interval of a count (Byar's approximation), as a rate: counting noise only
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

LEVELS = ["נמוכה", "בינונית", "גבוהה"]


def poisson_ci(n):
    """95% interval for a Poisson count n (Byar's approximation of the exact interval)."""
    z = 1.959964
    lo = 0.0 if n == 0 else n * (1 - 1 / (9 * n) - z / (3 * math.sqrt(n))) ** 3
    m = n + 1
    hi = m * (1 - 1 / (9 * m) + z / (3 * math.sqrt(m))) ** 3
    return lo, hi


def rate_with_ci(count, population, years=1):
    k = 1000 / population / years
    lo, hi = poisson_ci(count)
    return count * k, lo * k, hi * k


def weighted_rate(df, count_col, pop_col="population", years=1):
    pop = df[pop_col].sum()
    return float(df[count_col].sum() / (pop * years) * 1000) if pop > 0 else float("nan")


def ols(x, y):
    """Least-squares line y = a + b x, with R² and n (rows with a missing value are dropped)."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(d) < 3 or d["x"].nunique() < 2:
        return None
    b, a = np.polyfit(d["x"], d["y"], 1)
    pred = a + b * d["x"]
    ss_res, ss_tot = float(((d["y"] - pred) ** 2).sum()), float(((d["y"] - d["y"].mean()) ** 2).sum())
    return {"a": float(a), "b": float(b), "r2": 1 - ss_res / ss_tot if ss_tot > 0 else 0.0, "n": int(len(d)),
            "r": float(np.corrcoef(d["x"], d["y"])[0, 1])}


# ------------------------------------------------------------------ question 1
def survey_levels(df, var):
    """Three equal-count levels of a survey variable (pd.qcut into thirds, as in part 1). Rows without a survey value are dropped."""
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


def sankey_flows(levels, cats):
    """Flows of the Sankey (team decision 1; corrected on 8.12). Every node and every flow is a rate with ONE
    denominator: the population of one survey level.

        bar   level L               height = rate_classified(L) = sum over c of n(L, c) / pop(L) x 1,000
        flow  L -> (L, c)           value  = rate(L, c)          = n(L, c) / pop(L) x 1,000
        node  (L, c)                value  = rate(L, c)  (one incoming flow, so nothing is added across levels)

    The character nodes are not shared between levels: a shared node would add rate(L1, c) + rate(L2, c) + rate(L3, c),
    rates of different populations, which is neither a total nor an average rate. (A shared node can only be valid with
    one common denominator for every flow, the population of all 18 cities; then every width is proportional to the
    record counts, the very weighting by city size the normalisation was meant to remove.)

    Drawing (8.12): the bar of a level is drawn as one piece per flow, stacked with no gap, in the colour of the level,
    so that every node of the figure has exactly one flow. With several flows leaving one node, the plotly.js inside
    Streamlit orders them by its own automatic layout even when the node positions are fixed, and thin flows crossed
    the others; with one flow per node there is nothing to order. Only flows with a positive rate get nodes.
    Returns links in level order, then category order: source = k (piece k of the left bars), target = K + k, where
    K = the number of links."""
    pairs = [(lv, c) for lv in levels for c in cats if lv["rate_" + c] and lv["rate_" + c] > 0]
    K = len(pairs)
    return [{"source": k, "target": K + k, "value": lv["rate_" + c], "cat": c, "level": lv["level"]} for k, (lv, c) in enumerate(pairs)]

def ses_composition(df, cats):
    """Per socio-economic cluster: authorities, population, weighted total rate (all valid records / population) and
    the composition: each character's share of the cluster's classified records (the seven add up to 100%; the
    unclassified police group 1200 is counted in the rate, not in the composition, as everywhere in the project)."""
    rows = []
    for ses, g in df.groupby("ses"):
        rec = g["offences"].sum()
        pop = g["population"].sum()
        row = {"ses": int(ses), "n": int(len(g)), "population": int(pop), "records": int(rec), "rate": float(rec / pop * 1000),
               "rate_ci": tuple(x * 1000 / pop for x in poisson_ci(int(rec))), "mean_rate": float(g["rate"].mean())}
        classified = sum(g["n_" + c].sum() for c in cats)
        row["unclassified"] = int(g["n_other"].sum())
        for c in cats:
            row["share_" + c] = float(g["n_" + c].sum() / classified * 100) if classified else float("nan")
        rows.append(row)
    return pd.DataFrame(rows).sort_values("ses").reset_index(drop=True)


def box_stats(values):
    """Quartiles with the linear method Plotly uses for box plots, for checking what the chart draws."""
    v = np.sort(np.asarray(values, dtype=float))
    q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75], method="linear")
    iqr = q3 - q1
    inside = v[(v >= q1 - 1.5 * iqr) & (v <= q3 + 1.5 * iqr)]
    return {"q1": float(q1), "median": float(med), "q3": float(q3), "lower_fence": float(inside.min()), "upper_fence": float(inside.max()),
            "outliers": v[(v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)].tolist(), "n": int(len(v))}


# ------------------------------------------------------------------ question 2
DENSITY_GROUPS = [("low", "צפיפות נמוכה", "פחות מ-1,000 לקמ\"ר"), ("mid", "צפיפות בינונית", "1,000–3,000 לקמ\"ר"),
                  ("high", "צפיפות גבוהה", "מעל 3,000 לקמ\"ר")]
YEARS_Q2 = 3


def q2_rate(df, cat=None):
    """Records per 1,000 residents per year, 2022-2024 (cat=None: all records)."""
    col = "total" if cat in (None, "all") else "n_" + cat
    return df[col] / (df["population"] * YEARS_Q2) * 1000


def quartiles(rates):
    """Quartile (0-3) of each rate among the authorities given (pd.qcut, as in part 2)."""
    return pd.qcut(rates, 4, labels=False)


def focus_limit(rates):
    """'Focus' hides rates above 1.15 x the 98th percentile (part 2's rule); returns the limit."""
    q = float(np.quantile(rates, 0.98)) if len(rates) else 0.0
    return q * 1.15 if q > 0 else float("inf")


def cluster_shares(df, cats):
    c = df[["n_" + x for x in cats]]
    return c.div(c.sum(axis=1).replace(0, np.nan), axis=0) * 100


def cluster_profiles(df, labels, cats, cat_labels, k_info):
    """One row per cluster: authorities, members when it is tiny, defining traits (characters whose mean share is
    furthest above the mean of all authorities), mean rate and density. Outliers ('tiny' or 'far') are listed."""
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
                     "density": float(g["density"].dropna().mean()) if g["density"].notna().any() else None,
                     "tiny": len(g) < 3})
    return pd.DataFrame(rows), {"overall": {cat: float(overall["n_" + cat]) for cat in cats}}


def separation_words(silhouette):
    """Plain words for a silhouette coefficient (Kaufman & Rousseeuw's usual reading)."""
    if silhouette < 0.25:
        return "חלשה: ההרכב משתנה ברצף, והאשכולות הם סיכום נוח ולא קבוצות מובחנות"
    if silhouette < 0.5:
        return "בינונית: יש מבנה, אבל עם חפיפה בין האשכולות"
    if silhouette < 0.7:
        return "סבירה"
    return "חזקה"


def pca_axis_words(loadings, features, labels, index):
    """What a PCA axis contrasts: the two features with the largest positive and negative loadings."""
    col = [row[index] for row in loadings]
    order = np.argsort(col)
    neg = [labels.get(features[i], features[i]) for i in order[:2] if col[i] < -0.2]
    pos = [labels.get(features[i], features[i]) for i in order[::-1][:2] if col[i] > 0.2]
    if pos and neg:
        return f"{' ו'.join(pos)} מול {' ו'.join(neg)}"
    return " ו".join(pos or neg) or "ללא כיוון בולט"


def crosstab(crime_labels, socio_labels):
    """Crime-composition cluster x socio-economic cluster for authorities in both: counts, row percentages
    (the share of each crime cluster's authorities in every socio-economic cluster), Cramér's V and the chi-square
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

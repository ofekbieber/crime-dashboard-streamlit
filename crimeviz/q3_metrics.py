"""
q3_metrics.py — the computations of research question 3 (crime over time), ported from the JavaScript of the
original sub-question 3 page (src/js/10_data.js and 20_metrics.js). Same formulas, same constants, same random
generator (mulberry32 with the same seed), so the numbers equal the original page; tests/test_q3_port.py compares
them with values produced by the original code.

Units: an offence type counts cases (a case never repeats a type, so records == cases for one type); the seven
offence characters and "all cases" count distinct cases; the quarterly composition (section A) uses records,
because shares must add up to 100%.
No Streamlit here: plain functions on plain data, cached by the caller.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

# ---- configuration (00_core.js of the original page)
QUARTERS = [
    {"q": 1, "label": "Q1", "months": "ינואר–מרץ"}, {"q": 2, "label": "Q2", "months": "אפריל–יוני"},
    {"q": 3, "label": "Q3", "months": "יולי–ספטמבר"}, {"q": 4, "label": "Q4", "months": "אוקטובר–דצמבר"},
]
EVENTS = [
    {"id": "oct7", "focus": True, "label": "7 באוקטובר", "when": "אוקטובר 2023", "period": "2023-Q4"},
    {"id": "gotw", "label": "שומר החומות", "when": "מאי 2021", "period": "2021-Q2"},
    {"id": "leb", "label": "המלחמה בלבנון", "when": "ספטמבר–נובמבר 2024", "period": "2024-Q4"},
    {"id": "iran", "label": "המלחמה עם איראן", "when": "יוני 2025", "period": "2025-Q2"},
]
STATS = {"permutations": 2000, "seed": 20231007, "pseudo": 0.5, "farMin": 1.2, "lowBase": 20}
MIN_VOLUME = 25            # offence types with fewer cases in a typical quarter are left out of sections A and B
EVENT_WINDOW = (-7, 3)
RANGE_WITHIN_YEAR = True   # the normal range uses only quarter pairs inside one year (one police file)
TRENDS = {"minMedian": 40, "minR2": 0.5, "minYearly": 0.08, "perSide": 5, "exclude": ["301"]}


# ---- small helpers with the original's semantics
def median(a):
    v = sorted(x for x in a if x is not None and math.isfinite(x))
    if not v:
        return None
    m = len(v) >> 1
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def mean(a):
    v = [x for x in a if x is not None and math.isfinite(x)]
    return sum(v) / len(v) if v else None


def quantile(sorted_vals, p):
    if not sorted_vals:
        return None
    i = (len(sorted_vals) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)


def mulberry32(seed):
    """The page's random generator (U.rng): identical sequence for the same seed."""
    state = [seed & 0xFFFFFFFF]

    def imul(a, b):
        return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF

    def rnd():
        state[0] = (state[0] + 0x6D2B79F5) & 0xFFFFFFFF
        t = state[0]
        t = imul(t ^ (t >> 15), t | 1)
        t ^= (t + imul(t ^ (t >> 7), t | 61)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return rnd


# ---- data (10_data.js)
@dataclass
class Entity:
    id: str
    level: str          # 'type' | 'group' | 'category'
    code: str
    name: str
    label: str
    group_code: str
    group_name: str
    records: list
    cases: list
    category: str | None = None


@dataclass
class Q3Data:
    payload: dict
    categories: list
    periods: list = field(default_factory=list)
    entities: dict = field(default_factory=dict)

    def __post_init__(self):
        P = self.payload
        prov = set(P["meta"].get("provisional", []))
        self.periods = [{"id": p, "i": i, "year": int(p[:4]), "q": int(p[-1]), "label": f"Q{p[-1]} {p[:4]}", "provisional": p in prov}
                        for i, p in enumerate(P["periods"])]
        self.pindex = {p["id"]: p["i"] for p in self.periods}
        gname = {g["code"]: g["name"] for g in P["groups"]}
        by_type = {t: c["id"] for c in self.categories for t in c.get("types", [])}
        by_group = {g: c["id"] for c in self.categories for g in c.get("groups", [])}
        names = {}
        for t in P["types"]:
            names[t["name"]] = names.get(t["name"], 0) + 1
        for g in P["groups"]:
            s = P["groupSeries"][g["code"]]
            self.entities["g:" + g["code"]] = Entity("g:" + g["code"], "group", g["code"], g["name"], g["name"], g["code"], g["name"],
                                                     s.get("records", s["cases"]), s["cases"])
        for t in P["types"]:
            s = P["typeSeries"][t["code"]]
            gn = gname.get(t["group"], "")
            label = t["name"]
            if t["name"] == gn:
                label = t["name"] + " (סוג כללי)"
            elif names[t["name"]] > 1:
                label = t["name"] + " – " + re.sub(r"^עבירות\s+", "", gn)
            self.entities["t:" + t["code"]] = Entity("t:" + t["code"], "type", t["code"], t["name"], label, t["group"], gn,
                                                     s.get("records", s["cases"]), s["cases"], by_type.get(t["code"], by_group.get(t["group"], "other")))

    # periods
    def years(self):
        return sorted({p["year"] for p in self.periods})

    def year_periods(self, y):
        return [self.pindex.get(f"{y}-Q{q}") for q in (1, 2, 3, 4)]

    def complete_years(self):
        return [y for y in self.years() if all(i is not None for i in self.year_periods(y))]

    def total(self):
        return self.payload["total"]

    def types(self):
        return [e for e in self.entities.values() if e.level == "type"]

    def category_series(self, cat_id, district=None, unit="cases"):
        """Per period: 'cases' = all distinct cases, 'total' = all records, a category id = distinct cases
        with an offence of that character (unit='records': its offence records, used where shares add up)."""
        P = self.payload
        if cat_id == "cases":
            return list(P["districtTotal"][district]["cases"] if district else P["total"]["cases"])
        if cat_id == "total":
            return list(P["districtTotal"][district]["records"] if district else P["total"]["records"])
        if unit != "records":
            src = P["categoryCases"]["districts"].get(district, {}) if district else P["categoryCases"]["national"]
            return list(src.get(cat_id, [0] * len(self.periods)))
        out = [0] * len(self.periods)
        for e in self.types():
            if e.category == cat_id:
                out = [a + b for a, b in zip(out, e.records)]
        return out

    def type_in_district(self, code, district):
        arr = self.payload["districtTypes"].get(district, {}).get(code)
        return list(arr) if arr else [0] * len(self.periods)


def volume(e):
    return median(e.records) or 0


def visible_types(D, min_volume=MIN_VOLUME):
    return [e for e in D.types() if volume(e) >= min_volume]


def category_entities(D):
    """The seven characters as entities with offence-record counts (section A composition)."""
    return [Entity("c:" + c["id"], "category", c["id"], c["label"], c["label"], "", "", D.category_series(c["id"], unit="records"), [], c["id"])
            for c in D.categories]


# ---- section A: does the same quarter repeat across years?
def profile_periods(D, years=None):
    ys = [y for y in D.complete_years() if years is None or y in years]
    return [{"i": i, "year": y, "q": k + 1} for y in ys for k, i in enumerate(D.year_periods(y))]


def profile(D, ents, mode="season", years=None):
    pp = profile_periods(D, years)
    tot = D.total()["records"]
    ys = sorted({p["year"] for p in pp})
    pseudo = STATS["pseudo"]
    Dv = []
    for e in ents:
        L = [math.log((e.records[p["i"]] + pseudo) / tot[p["i"]]) for p in pp]
        if mode == "raw":
            m = mean(L)
            Dv.append([x - m for x in L])
            continue
        lev = [median(L[k * 4:k * 4 + 4]) for k in range(len(ys))]
        out = [0.0] * len(L)
        for k in range(len(ys)):
            a, b = max(0, k - 1), min(len(ys) - 1, k + 1)
            g = (lev[b] - lev[a]) / ((ys[b] - ys[a]) * 4) if b > a else 0
            z = [L[k * 4 + q] - g * (q - 1.5) for q in range(4)]
            c = median(z)
            for q in range(4):
                out[k * 4 + q] = z[q] - c
        Dv.append(out)
    w = [math.sqrt(volume(e)) for e in ents]
    return {"ents": ents, "w": w, "pp": pp, "Dv": Dv, "mode": mode}


def noise_zone(e):
    return math.log(1 + 1 / math.sqrt(max(1, volume(e))))


def _signs(prof):
    out = []
    for t, d in enumerate(prof["Dv"]):
        z = noise_zone(prof["ents"][t])
        out.append([1 if x > z else (-1 if x < -z else 0) for x in d])
    return out


def agreement(prof):
    """Direction agreement between every two profile periods (section A similarity)."""
    st, w = _signs(prof), prof["w"]
    n = len(prof["pp"])
    A = [[1.0] * n for _ in range(n)]
    for a in range(n):
        for b in range(a + 1, n):
            num = den = 0.0
            for t in range(len(st)):
                if not st[t][a] or not st[t][b]:
                    continue
                den += w[t]
                if st[t][a] == st[t][b]:
                    num += w[t]
            A[a][b] = A[b][a] = num / den if den else 0.5
    return A


def pair_kinds(prof, A):
    """Direction agreement summarised by kind of pair (for the all-pairs view): the same quarter in different years,
    different quarters in different years, and different quarters of the same year (tied by the yearly normalisation)."""
    pp = prof["pp"]
    vals = {"same_quarter": [], "different": [], "same_year": []}
    for a in range(len(pp)):
        for b in range(a + 1, len(pp)):
            kind = "same_year" if pp[a]["year"] == pp[b]["year"] else ("same_quarter" if pp[a]["q"] == pp[b]["q"] else "different")
            vals[kind].append(A[a][b])
    return {k: {"n": len(v), "mean": float(np.mean(v)), "median": float(np.median(v)), "min": float(min(v)), "max": float(max(v)),
                "below_half": int(sum(x < 0.5 for x in v))}
            for k, v in vals.items() if v}


def pair_agree(prof, a, b):
    """Each type's part in the agreement of periods a and b."""
    sw = sum(prof["w"])
    rows = []
    for t, d in enumerate(prof["Dv"]):
        z = noise_zone(prof["ents"][t])
        sa = 1 if d[a] > z else (-1 if d[a] < -z else 0)
        sb = 1 if d[b] > z else (-1 if d[b] < -z else 0)
        rows.append({"e": prof["ents"][t], "ra": math.exp(d[a]), "rb": math.exp(d[b]), "zone": math.exp(z) - 1, "weight": prof["w"][t] / sw,
                     "state": "skip" if not sa or not sb else ("same" if sa == sb else "diff")})
    return sorted(rows, key=lambda r: -r["weight"])


def self_similarity(prof, M, exclude=()):
    """Mean similarity of the same quarter in different years, with a permutation test (labels shuffled within years)."""
    pp, n = prof["pp"], len(prof["pp"])
    skip = set(exclude)
    pairs = [(a, b, M[a][b]) for a in range(n) for b in range(a + 1, n) if pp[a]["year"] != pp[b]["year"] and a not in skip and b not in skip]

    def stat(lab):
        s, c = [0.0] * 5, [0] * 5
        for a, b, r in pairs:
            if lab[a] == lab[b]:
                s[lab[a]] += r; c[lab[a]] += 1; s[4] += r; c[4] += 1
        return [s[k] / c[k] if c[k] else None for k in range(5)]
    obs = stat([p["q"] - 1 for p in pp])
    rnd = mulberry32(STATS["seed"])
    nulls, ge = [[] for _ in range(5)], [0] * 5
    years = n // 4
    lab = [0] * n
    for _ in range(STATS["permutations"]):
        for y in range(years):
            perm = [0, 1, 2, 3]
            for i in range(3, 0, -1):
                j = math.floor(rnd() * (i + 1))
                perm[i], perm[j] = perm[j], perm[i]
            for q in range(4):
                lab[y * 4 + q] = perm[q]
        v = stat(lab)
        for k, x in enumerate(v):
            if x is not None:
                nulls[k].append(x)
                if x >= obs[k] - 1e-12:
                    ge[k] += 1
    out = []
    for k in range(5):
        s = sorted(nulls[k])
        out.append({"q": k + 1, "obs": obs[k], "lo": quantile(s, 0.025), "hi": quantile(s, 0.975), "p": (ge[k] + 1) / (STATS["permutations"] + 1)})
    return out


def recurrence(D, ents, years):
    """Per quarter: 'yes' (significant, also leaving out any single year), 'partial' (only with all years), 'no'."""
    prof = profile(D, ents, "season", years)
    self = self_similarity(prof, agreement(prof))
    ys = sorted({p["year"] for p in prof["pp"]})
    loo = None
    if len(ys) >= 4:
        loo = []
        for y in ys:
            pr = profile(D, ents, "season", [x for x in ys if x != y])
            loo.append(self_similarity(pr, agreement(pr)))
    res = []
    for i, r in enumerate(self[:4]):
        level = "no" if r["p"] >= 0.05 else ("yes" if not loo or all(l[i]["p"] < 0.05 for l in loo) else "partial")
        res.append({**r, "level": level, "looP": [{"year": ys[k], "p": l[i]["p"]} for k, l in enumerate(loo)] if loo else None})
    return res


def signature(prof, q):
    ks = [k for k, p in enumerate(prof["pp"]) if p["q"] == q]
    rows = []
    for t, e in enumerate(prof["ents"]):
        vals = [{"year": prof["pp"][k]["year"], "i": prof["pp"][k]["i"], "ratio": math.exp(prof["Dv"][t][k])} for k in ks]
        rows.append({"e": e, "vals": vals, "med": median([v["ratio"] for v in vals]),
                     "above": sum(v["ratio"] > 1 + 1e-9 for v in vals), "below": sum(v["ratio"] < 1 - 1e-9 for v in vals), "n": len(vals)})
    return rows


def quarter_flags(prof):
    """Unusual years and pattern breaks in the quarter panels (rules measured on the data shown)."""
    sigs = [(q, signature(prof, q)) for q in (1, 2, 3, 4)]
    res = []
    cache = {}
    for q, rows in sigs:
        for r in rows:
            L = [math.log(v["ratio"]) for v in r["vals"]]
            rr = []
            for k, x in enumerate(L):
                o = [L[j] for j in range(len(L)) if j != k]
                rr.append({"x": x, "o": o, "med": median(o)})
                res.append(abs(x - median(o)))
            cache[(q, r["e"].id)] = (L, rr)
    s = sorted(res)
    noise, unusual_at = quantile(s, 0.5), quantile(s, 0.95)
    out = {}
    for q, rows in sigs:
        for r in rows:
            L, rr = cache[(q, r["e"].id)]
            med = median(L)
            consistent = (all(x > 0 for x in L) or all(x < 0 for x in L)) and abs(med) > noise
            years = {}
            for k, v in enumerate(r["vals"]):
                z = rr[k]
                others_agree = (all(x > 0 for x in z["o"]) or all(x < 0 for x in z["o"])) and abs(z["med"]) > noise
                sign = lambda x: (x > 0) - (x < 0)
                brk = others_agree and (sign(z["x"]) != sign(z["med"]) or abs(z["x"]) <= noise)
                years[v["year"]] = {"residual": z["x"] - z["med"], "unusual": abs(z["x"] - z["med"]) > unusual_at, "brk": brk, "othersMed": math.exp(z["med"])}
            out[(q, r["e"].id)] = {"q": q, "e": r["e"], "consistent": consistent, "med": math.exp(med), "vals": r["vals"], "years": years}
    return {"noise": math.exp(noise) - 1, "unusualAt": math.exp(unusual_at) - 1, "rows": out}


# ---- section B: around an event
def banned_periods(D):
    out = {D.pindex[e["period"]] for e in EVENTS if e["period"] in D.pindex}
    out |= {p["i"] for p in D.periods if p["provisional"]}
    return out


def season_factors(D, v, skip=None):
    yrs = D.complete_years()
    pseudo = STATS["pseudo"]
    L = [[math.log(v[i] + pseudo) for i in D.year_periods(y)] for y in yrs]
    lev = [median(row) for row in L]
    idx = []
    for k, row in enumerate(L):
        a, b = max(0, k - 1), min(len(yrs) - 1, k + 1)
        g = (lev[b] - lev[a]) / ((yrs[b] - yrs[a]) * 4) if b > a else 0
        z = [x - g * (q - 1.5) for q, x in enumerate(row)]
        c = median(z)
        idx.append([x - c for x in z])
    out = []
    for q in range(4):
        vals = [r[q] for k, r in enumerate(idx) if not (skip and D.year_periods(yrs[k])[q] in skip)]
        out.append(math.exp(median(vals)))
    return out


def event_window(D, v, ev):
    """Actual / expected level around an event (expected = the quarter before x the usual seasonal change),
    the normal range of that forecast in ordinary quarters, the shock and the mean deviation after."""
    P = D.periods
    e = D.pindex.get(ev["period"])
    if e is None or e < 1:
        return None
    a = e - 1
    sf = season_factors(D, v, {e})
    banned = banned_periods(D)

    def fc(frm, to):
        return v[to] / (v[frm] * sf[P[to]["q"] - 1] / sf[P[frm]["q"] - 1]) if v[frm] > 0 else None
    pts = []
    for k in range(EVENT_WINDOW[0], EVENT_WINDOW[1] + 1):
        j = e + k
        if j < 0 or j >= len(P):
            continue
        lag = j - a
        errs = []
        if lag != 0:
            for x in range(len(P)):
                y = x + lag
                if y < 0 or y >= len(P):
                    continue
                lo, hi = min(x, y), max(x, y)
                if RANGE_WITHIN_YEAR and P[x]["year"] != P[y]["year"]:
                    continue
                if any(t in banned for t in range(lo, hi + 1)):
                    continue
                r = fc(x, y)
                if r is not None and math.isfinite(r):
                    errs.append(r)
        enough = len(errs) >= 5
        pts.append({"k": k, "i": j, "dev": 1 if lag == 0 else fc(a, j),
                    "expected": v[a] * sf[P[j]["q"] - 1] / sf[P[a]["q"] - 1] if v[a] > 0 else None, "actual": v[j],
                    "lo": min(errs) if enough else None, "hi": max(errs) if enough else None, "n": len(errs),
                    "other": k != 0 and j in banned and not P[j]["provisional"], "provisional": P[j]["provisional"]})
    at = next((p for p in pts if p["k"] == 0), None)
    cls, far = "na", False
    if at and at["lo"] is not None and at["dev"] is not None:
        width = math.log(at["hi"] / at["lo"])
        if at["dev"] > at["hi"]:
            cls, far = "above", math.log(at["dev"] / at["hi"]) > max(width, math.log(STATS["farMin"]))
        elif at["dev"] < at["lo"]:
            cls, far = "below", math.log(at["lo"] / at["dev"]) > max(width, math.log(STATS["farMin"]))
        else:
            cls = "within"
    after = []
    for p in pts:
        if p["k"] < 1:
            continue
        if p["other"] or p["provisional"] or p["dev"] is None:
            break
        after.append(p["dev"])
        if len(after) == 3:
            break
    persist = math.exp(mean([math.log(x) for x in after])) if after else None
    return {"e": e, "a": a, "pts": pts, "shock": at["dev"] if at else None, "cls": cls, "far": far, "persist": persist,
            "nAfter": len(after), "base": v[a], "small": v[a] < STATS["lowBase"]}


# ---- section C: long-term trend
def trend(D, v):
    """OLS of log(v + 0.5) on time in years, without event and provisional quarters."""
    P = D.periods
    banned = banned_periods(D)
    xs = [p["i"] / 4 for p in P if p["i"] not in banned]
    ys = [math.log(v[p["i"]] + STATS["pseudo"]) for p in P if p["i"] not in banned]
    if len(xs) < 6:
        return None
    mx, my = mean(xs), mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    b = sxy / sxx
    a = my - b * mx
    sse = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    usable = [p["i"] for p in P if not p["provisional"]]
    first_idx, last_idx = usable[:4], usable[-4:]
    first, last = mean([v[i] for i in first_idx]), mean([v[i] for i in last_idx])
    return {"yearly": math.exp(b) - 1, "r2": 1 - sse / syy if syy > 0 else 0,
            "fit": [math.exp(a + b * p["i"] / 4) - STATS["pseudo"] for p in P],
            "first": first, "last": last, "change": last / first if first > 0 else None, "firstIdx": first_idx, "lastIdx": last_idx}


def trend_candidates(D):
    """Offence types examined for steady trends (typical quarter of at least 40 cases; murder left out, as in the original)."""
    return [e for e in D.types() if volume(e) >= TRENDS["minMedian"] and e.code not in TRENDS["exclude"]]


def steady_trends(D):
    """(rising, falling): types with R² >= 0.5 and at least 8% a year, steepest first (by the last-vs-first change)."""
    ents = trend_candidates(D)
    tr = {e.id: trend(D, e.records) for e in ents}
    steady = [e for e in ents if tr[e.id] and tr[e.id]["r2"] >= TRENDS["minR2"] and abs(tr[e.id]["yearly"]) >= TRENDS["minYearly"]]
    ups = sorted([e for e in steady if tr[e.id]["yearly"] > 0], key=lambda e: -tr[e.id]["change"])
    downs = sorted([e for e in steady if tr[e.id]["yearly"] < 0], key=lambda e: tr[e.id]["change"])
    return ups, downs, tr

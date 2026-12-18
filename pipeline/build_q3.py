"""Data for research question 3: national quarterly counts of cases and records per offence type and character,
from the police files, with input errors and definition clauses removed."""
import datetime, os, sys
import common as C

NAME_FIXES = {"406": "חטיפה, כפייה ומאסר שווא", "609": "סחר, יבוא ויצוא סמים", "610": "גידול, ייצור והפקת סמים",
              "711": "גניבה, שמוש רכב ללא רשות", "1101": "נשק, תחמושת וחמרי נפץ", "1103": "מלאכות, תעשיות, עסקים"}


def clean_name(name):
    """Labels stored with a mirrored parenthesis: '(abc (def' -> 'abc (def)'."""
    name = " ".join(str(name).split())
    if name.startswith("(") and name.count("(") > name.count(")"):
        name = name[1:] + ")"
    return name


def build(police, provisional=("2025-Q4",)):
    d = police.copy()
    d["Quarter"] = d["Quarter"].astype(str).str.strip().str.upper()
    bad = ~d["Quarter"].isin(["Q1", "Q2", "Q3", "Q4"]) | ~d["Year"].str.fullmatch(r"\d{4}")
    d = d[~bad]
    d["period"] = d["Year"] + "-" + d["Quarter"]
    removed = d[~d["valid"]]
    excluded = {y: {"records": int((removed["Year"] == y).sum()),
                    "cases": int(d[d["Year"] == y]["FictiveIDNumber"].nunique() - d[(d["Year"] == y) & d["valid"]]["FictiveIDNumber"].nunique())}
                for y in sorted(d["Year"].unique())}
    d = d[d["valid"]].copy()
    periods = sorted(d["period"].unique())
    per_id = d.groupby("FictiveIDNumber")["period"].nunique()
    checks = {
        "rows": int(len(d)), "cases": int(d["FictiveIDNumber"].nunique()),
        "duplicate_case_type_rows": int(d.duplicated(["FictiveIDNumber", "StatisticTypeKod"]).sum()),
        "cases_in_more_than_one_period": int((per_id > 1).sum()),
        "type_codes_with_more_than_one_name": int((d.groupby("StatisticTypeKod")["StatisticType"].nunique() > 1).sum()),
        "type_codes_in_more_than_one_group": int((d.groupby("StatisticTypeKod")["StatisticGroupKod"].nunique() > 1).sum()),
    }

    def by_period(s):
        return [int(s.get(p, 0)) for p in periods]

    total = {"cases": by_period(d.groupby("period")["FictiveIDNumber"].nunique()), "records": by_period(d.groupby("period").size())}
    # police group names only, for the offence-type labels (the dashboard shows offence types and characters)
    g_names = d.groupby("g")["StatisticGroup"].agg(lambda s: s.value_counts().index[0])
    groups = [{"code": code, "name": clean_name(g_names[code])} for code in sorted(g_names.index, key=lambda c: (len(c), c))]
    types, type_series = [], {}
    t_info = d.groupby("t").agg(name=("StatisticType", lambda s: s.value_counts().index[0]), group=("g", "first"))
    t_cases, t_rows = d.groupby(["t", "period"])["FictiveIDNumber"].nunique(), d.groupby(["t", "period"]).size()
    for code in sorted(t_info.index, key=lambda c: (len(c), c)):
        types.append({"code": code, "name": NAME_FIXES.get(code, clean_name(t_info.loc[code, "name"])), "raw": t_info.loc[code, "name"], "group": t_info.loc[code, "group"]})
        cases, rows = by_period(t_cases[code]), by_period(t_rows[code])
        type_series[code] = {"cases": cases} if cases == rows else {"cases": cases, "records": rows}

    cats, _ = C.categories()
    cc = d.groupby(["cat", "period"])["FictiveIDNumber"].nunique()
    category_cases = {
        "key": ";".join(c["id"] + ":" + ",".join(c.get("groups", [])) + "|" + ",".join(c.get("types", [])) for c in cats),  # definition fingerprint
        "national": {c["id"]: by_period(cc[c["id"]]) if c["id"] in cc.index.get_level_values(0) else [0] * len(periods) for c in cats},
    }
    return {
        "meta": {"generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "pipeline": "pipeline/build_q3.py",
                 "unit": "case = distinct FictiveIDNumber; record = one offence type inside a case",
                 "provisional": sorted(p for p in provisional if p in periods), "excluded": excluded, "checks": checks},
        "periods": periods, "total": total, "groups": groups, "types": types, "typeSeries": type_series, "categoryCases": category_cases,
    }


if __name__ == "__main__":
    police, info = C.read_police()
    years = [y for i in info for y in i["years"]]
    if len(years) != len(set(years)):
        sys.exit("The same year appears in two police files; remove one of them.")
    out = build(police)
    out["meta"]["sources"] = info
    C.write_json(out, os.path.join(C.OUT_DIR, "q3_quarterly.json"))
    print(len(out["periods"]), "periods;", out["meta"]["excluded"])

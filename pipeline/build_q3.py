"""
build_q3.py — data for research question 3 (crime over time), from the police files to one compact JSON.

Ported from the sub-question 3 pipeline (pipeline/build_data.py of the original project, kept unchanged in its own
backup). One change (team decision 10): records of police groups -1 (input error) and 1300 (definition clauses) are
removed before counting, as in questions 1 and 2. The number of records and cases removed per year is written to
meta.excluded.

Units
  records = rows of the police file (one offence type inside a case)
  cases   = distinct FictiveIDNumber (an investigation case; a case can hold several records)
  Question 3 counts cases; a single offence type has records == cases (a case never repeats a type).
Output  data/processed/q3_quarterly.json (same structure as the original crime_quarterly.json)
"""
import datetime, json, os, sys
import pandas as pd
import common as C

DISTRICTS = {
    "מחוז צפון": ("north", "צפון"), "מחוז חוף": ("coast", "חוף"), "מחוז תא": ("ta", "תל אביב"),
    "מחוז מרכז": ("center", "מרכז"), "מחוז ירושלים": ("jlm", "ירושלים"), "מחוז שי": ("js", "יהודה ושומרון"),
    "מחוז דרומי": ("south", "דרום"),
}
NO_LOCATION = ("none", "ללא מיקום")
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
    groups, group_series = [], {}
    g_names = d.groupby("g")["StatisticGroup"].agg(lambda s: s.value_counts().index[0])
    g_cases, g_rows = d.groupby(["g", "period"])["FictiveIDNumber"].nunique(), d.groupby(["g", "period"]).size()
    for code in sorted(g_names.index, key=lambda c: (len(c), c)):
        groups.append({"code": code, "name": clean_name(g_names[code])})
        group_series[code] = {"cases": by_period(g_cases[code]), "records": by_period(g_rows[code])}
    types, type_series = [], {}
    t_info = d.groupby("t").agg(name=("StatisticType", lambda s: s.value_counts().index[0]), group=("g", "first"))
    t_cases, t_rows = d.groupby(["t", "period"])["FictiveIDNumber"].nunique(), d.groupby(["t", "period"]).size()
    for code in sorted(t_info.index, key=lambda c: (len(c), c)):
        types.append({"code": code, "name": NAME_FIXES.get(code, clean_name(t_info.loc[code, "name"])), "raw": t_info.loc[code, "name"], "group": t_info.loc[code, "group"]})
        cases, rows = by_period(t_cases[code]), by_period(t_rows[code])
        type_series[code] = {"cases": cases} if cases == rows else {"cases": cases, "records": rows}

    d["district"] = d["PoliceDistrict"].fillna("").astype(str).str.strip().map(lambda x: DISTRICTS.get(x, NO_LOCATION)[0])
    names = dict(list(DISTRICTS.values()) + [NO_LOCATION])
    districts, district_total, district_types = [], {}, {}
    dt_rows = d.groupby(["district", "t", "period"]).size()
    for did in [v[0] for v in DISTRICTS.values()] + [NO_LOCATION[0]]:
        sub = d[d["district"] == did]
        if sub.empty:
            continue
        districts.append({"id": did, "name": names[did]})
        district_total[did] = {"cases": by_period(sub.groupby("period")["FictiveIDNumber"].nunique()), "records": by_period(sub.groupby("period").size())}
        district_types[did] = {code: arr for code in sorted(sub["t"].unique(), key=lambda c: (len(c), c)) if any(arr := by_period(dt_rows[did][code]))}

    cats, _ = C.categories()
    cc = d.groupby(["cat", "period"])["FictiveIDNumber"].nunique()
    cdc = d.groupby(["district", "cat", "period"])["FictiveIDNumber"].nunique()
    category_cases = {
        "key": ";".join(c["id"] + ":" + ",".join(c.get("groups", [])) + "|" + ",".join(c.get("types", [])) for c in cats),  # definition fingerprint
        "national": {c["id"]: by_period(cc[c["id"]]) if c["id"] in cc.index.get_level_values(0) else [0] * len(periods) for c in cats},
        "districts": {did: {c["id"]: by_period(cdc[did][c["id"]]) for c in cats if did in cdc.index.get_level_values(0) and c["id"] in cdc[did].index.get_level_values(0)}
                      for did in district_total},
    }
    return {
        "meta": {"generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "pipeline": "pipeline/build_q3.py",
                 "unit": "case = distinct FictiveIDNumber; record = one offence type inside a case",
                 "provisional": sorted(p for p in provisional if p in periods), "excluded": excluded, "checks": checks},
        "periods": periods, "total": total, "groups": groups, "types": types, "groupSeries": group_series, "typeSeries": type_series,
        "districts": districts, "districtTotal": district_total, "districtTypes": district_types, "categoryCases": category_cases,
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

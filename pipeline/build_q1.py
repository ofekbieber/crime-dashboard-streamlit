"""
build_q1.py — data for research question 1 (socio-economic and urban characteristics).

Rows       part 1's merged file data/raw/cbs/crime_x_cbs_main_en.csv after the filters of its pre_processing.py
           (population, SES cluster and rate present; population over 1,000): one row per authority and year
           (2023, 2024). The file has no processing script; this step rebuilds and checks it:
             * offences by police group, recounted from the police files with common.assign, must equal the
               merged file's off_* columns in every row (written to meta.count_check);
             * the CBS columns must equal lamas_<year>.xlsx (tests/test_sources.py).
Offences   valid records (common.NOT_OFFENCES removed), by the seven offence characters + "other".
Survey     CBS social survey, sheet "נתוני הסקר החברתי" of the same year's file (2023 -> lamas_2023,
           2024 -> lamas_2024), columns 5 (satisfaction with the area), 23 (feeling safe walking alone in the
           dark) and 29 (satisfaction with life); matched by name without part 1's Herzliya replacement.
Output     data/processed/q1_authorities.csv, data/processed/q1_meta.json
"""
import os
import pandas as pd
import common as C

GROUP_COL = {"700": "off_property", "200": "off_public_order", "400": "off_body", "100": "off_security", "800": "off_fraud",
             "600": "off_morality", "500": "off_sexual", "900": "off_economic", "10000": "off_traffic", "300": "off_person",
             "1100": "off_licensing", "1000": "off_admin", "1200": "off_other"}
SURVEY = {5: "satisfaction", 23: "safety", 29: "life"}
REFYEARS = {  # reference year of each variable by crime year (from the CBS column headers; docs/DATA.md)
    2023: {"population": "סוף 2023", "wage": "2022", "unemp": "2023 (שנת העדכון של הקובץ)", "acad": "תשפ\"ד 2023/24", "ses": "2021", "survey": "2023"},
    2024: {"population": "סוף 2024", "wage": "2023", "unemp": "2024 (שנת העדכון של הקובץ)", "acad": "תשפ\"ה 2024/25", "ses": "2021", "survey": "2024"},
}


def read_survey(year):
    path = os.path.join(C.CBS_DIR, f"lamas_{year}.xlsx")
    s = pd.read_excel(path, sheet_name="נתוני הסקר החברתי", header=None)
    headers = {v: " | ".join(str(s.iloc[r, c]).replace("\n", " ").strip() for r in range(0, 7) if pd.notna(s.iloc[r, c])) for c, v in SURVEY.items()}
    sv = s.iloc[7:, [0] + list(SURVEY)].copy()
    sv.columns = ["raw"] + list(SURVEY.values())
    sv = sv.dropna(subset=["raw"])
    sv["clean"] = sv["raw"].astype(str).str.replace(" - סך הכל", "", regex=False).str.strip()
    sv = sv[~sv["raw"].astype(str).str.contains("יהודים|ערבים|הערה|טעות דגימה", na=False)]
    for c in SURVEY.values():
        sv[c] = pd.to_numeric(sv[c], errors="coerce")
    sv = sv.drop_duplicates(subset=["clean"]).dropna(subset=list(SURVEY.values()), how="all")
    return sv.set_index("clean")[list(SURVEY.values())], headers, str(s.iloc[2, 0]).strip()


def build(police):
    full = pd.read_csv(os.path.join(C.CBS_DIR, "crime_x_cbs_main_en.csv"))
    base = full.dropna(subset=["population", "ses_cluster", "offences_per_1000"])
    base = base[base["population"] > 1000].dropna(subset=["name", "district", "offences_per_1000"]).reset_index(drop=True)
    dropped = full.loc[~full.index.isin(full.dropna(subset=["population", "ses_cluster", "offences_per_1000"]).query("population > 1000").index)]
    years = sorted(int(y) for y in base["year"].unique())

    rows, check_bad, survey_meta = [], [], {}
    for y in years:
        A = C.authorities(y)
        d = police[(police["Year"] == str(y)) & police["valid"]].copy()
        d["key"], _ = C.assign(d, A)
        by_group = d.dropna(subset=["key"]).groupby(["key", "g"]).size().unstack(fill_value=0)
        by_cat = d.dropna(subset=["key"]).groupby(["key", "cat"]).size().unstack(fill_value=0)
        sv, headers, note = read_survey(y)
        survey_meta[str(y)] = {"file": f"lamas_{y}.xlsx", "note": note, "headers": headers}
        b = base[base["year"] == y]
        for _, r in b.iterrows():
            key = ("R" if r["status"] == "מועצה אזורית" else "S") + str(int(r["code"]))
            grp = by_group.loc[key] if key in by_group.index else pd.Series(dtype=int)
            if any(int(grp.get(g, 0)) != int(r[col]) for g, col in GROUP_COL.items()):
                check_bad.append(f"{r['name']} {y}")
            cat = by_cat.loc[key] if key in by_cat.index else pd.Series(dtype=int)
            s = sv.loc[r["name"].replace(" -יפו", "-יפו").strip()] if r["name"].replace(" -יפו", "-יפו").strip() in sv.index else None
            rows.append({
                "year": y, "key": key, "name": r["name"], "status": r["status"], "district": r["district"],
                "population": int(r["population"]), "ses": int(r["ses_cluster"]),
                "wage": r["avg_wage"], "unemp": r["unemp_pct"], "acad": r["higher_ed_pct"],
                "offences": int(r["offences_total"]), "rate_file": float(r["offences_per_1000"]),
                **{"n_" + c: int(cat.get(c, 0)) for c in C.CATEGORY_IDS + ["other"]},
                "satisfaction": None if s is None else s["satisfaction"], "safety": None if s is None else s["safety"],
                "life": None if s is None else s["life"],
            })
    out = pd.DataFrame(rows)
    out["rate"] = out["offences"] / out["population"] * 1000
    meta = {
        "years": years, "rows_merged_file": int(len(full)), "rows": int(len(out)),
        "rows_by_year": {str(y): int((out["year"] == y).sum()) for y in years},
        "dropped_by_preprocessing": (dropped["year"].astype(str) + " " + dropped["name"].astype(str)).tolist(),
        "count_check": {"same": int(len(out) - len(check_bad)), "of": int(len(out)), "different": check_bad},
        "classes_add_up": bool((out[C.COUNT_COLS].sum(axis=1) == out["offences"]).all()),
        "survey": survey_meta, "survey_cities": {str(y): sorted(out[(out["year"] == y) & out["safety"].notna()]["name"]) for y in years},
        "refyears": {str(k): v for k, v in REFYEARS.items()},
    }
    return out, meta


if __name__ == "__main__":
    police, info = C.read_police(years=[2023, 2024])
    out, meta = build(police)
    C.write_csv(out, os.path.join(C.OUT_DIR, "q1_authorities.csv"))
    C.write_json(meta, os.path.join(C.OUT_DIR, "q1_meta.json"))
    print(meta["rows_by_year"], meta["count_check"]["same"], "/", meta["count_check"]["of"], "classes add up:", meta["classes_add_up"])

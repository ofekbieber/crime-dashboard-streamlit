"""
common.py — definitions shared by every pipeline step (one place, so the three research questions use the
same rules).

Valid offence record  a row of the police files whose offence group is not -1 ("input error") or 1300
                      ("definition clauses"): those two are not offences (team decision 10). Applies to all parts.
Offence classes       the seven offence characters of config/categories.json (team decision 9): a type-level
                      override wins over the group; group 1200 ("other offences") has no character and is kept as
                      "other", so classes + other = all valid records.
Authorities           the CBS local-authority table (lamas_YYYY.xlsx, sheet 2): one row per authority. Key = status +
                      code, because CBS numbers regional councils separately and a code can be both (e.g. 31).
Matching              cities and local councils by settlement code (YeshuvKod); regional councils by the council name
                      in municipalName ("מועצה אזורית X"), spelling-insensitive. Records with no settlement, "no
                      municipal status" and two industrial zones stay unassigned and are reported.
"""
import glob, json, os, re, unicodedata
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RAW = os.path.join(ROOT, "data", "raw")
POLICE_DIR = os.path.join(RAW, "police")
CBS_DIR = os.path.join(RAW, "cbs")
REF_DIR = os.path.join(ROOT, "data", "reference")
OUT_DIR = os.path.join(ROOT, "data", "processed")
NOT_OFFENCES = ("-1", "1300")
STATUSES = ("עירייה", "מועצה מקומית", "מועצה אזורית")
ENCODINGS = ("cp1255", "utf-8-sig", "utf-8", "iso-8859-8")


def loose(v):
    """Spelling-insensitive name key: no spaces, dashes, quotes, brackets; doubled yod/vav collapsed."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    v = unicodedata.normalize("NFKC", str(v))
    v = re.sub(r"[\s\-‐-―'\"׳״(),.]", "", v)
    v = re.sub("וו", "ו", re.sub("יי", "י", v))
    return v or None


def num(s):
    return pd.to_numeric(pd.Series(s).astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def categories():
    """The offence classification: list of {id, label, desc, color, groups, types} and a classifier
    of(type_code, group_code) -> category id, or "other" for a valid record without a character."""
    cfg = json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))
    cats = cfg["categories"]
    by_type = {t: c["id"] for c in cats for t in c.get("types", [])}
    by_group = {g: c["id"] for c in cats for g in c.get("groups", [])}

    def of(t, g):
        return by_type.get(t, by_group.get(g, "other"))
    return cats, of


CATEGORY_IDS = [c["id"] for c in categories()[0]]
COUNT_COLS = ["n_" + c for c in CATEGORY_IDS] + ["n_other"]


def read_police(years=None, cols=("FictiveIDNumber", "Year", "Quarter", "YeshuvKod", "Yeshuv", "municipalName", "PoliceDistrict",
                                  "StatisticGroupKod", "StatisticGroup", "StatisticTypeKod", "StatisticType"), folder=None):
    """All police CSV files in data/raw/police (any name), restricted to `years`. Adds g (group code), t (type
    code), valid (not -1/1300) and cat (offence character or "other"). Returns (frame, [file info])."""
    folder = folder or POLICE_DIR
    frames, info = [], []
    for path in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        df = None
        for enc in ENCODINGS:
            try:
                df = pd.read_csv(path, encoding=enc, dtype=str, usecols=lambda c: c in cols)
                break
            except UnicodeDecodeError:
                df = None
        if df is None or not set(cols) <= set(df.columns):
            continue
        df["Year"] = df["Year"].astype(str).str.strip()
        if years is not None:
            df = df[df["Year"].isin([str(y) for y in years])]
        if len(df):
            info.append({"file": os.path.basename(path), "encoding": enc, "rows": int(len(df)), "years": sorted(df["Year"].unique().tolist())})
            frames.append(df)
    if not frames:
        raise SystemExit(f"No police CSV files found in {folder}. See data/raw/README.md.")
    d = pd.concat(frames, ignore_index=True)
    d["g"] = d["StatisticGroupKod"].fillna("").astype(str).str.strip()
    d["t"] = d["StatisticTypeKod"].fillna("").astype(str).str.strip()
    d["valid"] = ~d["g"].isin(NOT_OFFENCES)
    _, of = categories()
    d["cat"] = [of(t, g) for t, g in zip(d["t"], d["g"])]
    return d, info


def authorities(year):
    """CBS local authorities of lamas_<year>.xlsx: key, name, code, status, district, population (end of year),
    area (km², jurisdiction), CBS density column (5,000+ residents only), and the socio-economic variables used by
    sub-questions 1 and 2 (column positions verified against the headers; docs/DATA.md)."""
    L = pd.read_excel(os.path.join(CBS_DIR, f"lamas_{year}.xlsx"), sheet_name=1, header=None)
    cols = {"dist_ta": 4, "area": 10, "density_cbs": 11, "population": 12, "dependency": 33,
            "unemp": 105, "wage": 138, "acad": 171, "ses": 250}
    A = pd.DataFrame({"name": L[0].astype(str).str.strip(), "code": num(L[1]).values, "district": L[2].astype(str).str.strip(),
                      "status": L[3].astype(str).str.strip(), **{k: num(L[j]).values for k, j in cols.items()}})
    A = A[A["code"].notna() & A["status"].isin(STATUSES)].reset_index(drop=True)
    A["code"] = A["code"].astype(int)
    A["key"] = A["status"].eq("מועצה אזורית").map({True: "R", False: "S"}) + A["code"].astype(str)
    assert A["key"].is_unique, "authority keys must be unique"
    A["loose"] = A["name"].map(loose)
    return A


def header(year, col):
    """The header text of a column in lamas_<year>.xlsx sheet 2 (rows 1-5), for documentation and tests."""
    L = pd.read_excel(os.path.join(CBS_DIR, f"lamas_{year}.xlsx"), sheet_name=1, header=None, nrows=6)
    return " / ".join(str(L.iloc[r, col]).replace("\n", " ").strip() for r in range(1, 6) if pd.notna(L.iloc[r, col]))


def assign(records, A):
    """Authority key for each record (aligned with records) and the reason for records without one."""
    code = pd.to_numeric(records["YeshuvKod"], errors="coerce")
    mn = records["municipalName"].fillna("").astype(str).str.strip()
    ye = records["Yeshuv"].fillna("").astype(str).str.strip()
    nonreg, reg = A[A["status"] != "מועצה אזורית"], A[A["status"] == "מועצה אזורית"]
    by_code = dict(zip(nonreg["code"], nonreg["key"]))
    by_reg = dict(zip(reg["loose"], reg["key"]))
    key = code.map(by_code)
    is_rc = mn.str.startswith("מועצה אזורית")
    rc = mn.where(is_rc).str.replace("מועצה אזורית", "", regex=False).map(lambda v: by_reg.get(loose(v)) if isinstance(v, str) else None)
    key = key.where(key.notna(), rc)
    reason = pd.Series(None, index=records.index, dtype=object)
    none = key.isna()
    reason[none & (ye == "")] = "בלי יישוב"
    reason[none & (mn == "חסר מעמד מוניציפלי")] = "חסר מעמד מוניציפלי"
    reason[none & reason.isna()] = "יישוב שאינו רשות מקומית"
    return key, reason


def coordinates(A):
    """lat, lon, source per authority: data/reference/coordinate_corrections.json (checked corrections with
    sources) first, then city_coordinates.csv (geopy, part 2) by spelling-insensitive name."""
    co = pd.read_csv(os.path.join(REF_DIR, "city_coordinates.csv"))
    cmap = {loose(r["YeshuvRaw"]): (float(r["Lat"]), float(r["Lon"])) for _, r in co.dropna(subset=["Lat", "Lon"]).iterrows()}
    fix = json.load(open(os.path.join(REF_DIR, "coordinate_corrections.json"), encoding="utf-8"))
    fix = {loose(k): v for k, v in fix.items() if not k.startswith("_")}
    out = []
    for n in A["loose"]:
        if n in fix:
            out.append((fix[n][0], fix[n][1], fix[n][2]))
        elif n in cmap:
            out.append((cmap[n][0], cmap[n][1], "city_coordinates.csv"))
        else:
            out.append((None, None, None))
    return out


def clean(o):
    """JSON-safe: NaN/inf -> None, numpy scalars -> Python, recursively."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if not np.isfinite(o) else float(o)
    return o


def write_json(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(clean(obj), f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, path)


def write_csv(df, path):
    tmp = path + ".tmp"
    df.to_csv(tmp, index=False, encoding="utf-8")
    os.replace(tmp, path)

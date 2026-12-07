"""
run_all.py — rebuild every processed data file from the source files, reading the police files once.

    python pipeline/run_all.py

Inputs   data/raw/police/*.csv (the Israel Police open data files, any names; see data/raw/README.md)
         data/raw/cbs/lamas_2023.xlsx, lamas_2024.xlsx, crime_x_cbs_main_en.csv
         data/reference/city_coordinates.csv, coordinate_corrections.json, config/categories.json
Outputs  data/processed/*.csv / *.json (small; these are what the dashboard reads) and data/processed/build_info.json
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import build_q1, build_q2, build_q3

if __name__ == "__main__":
    t0 = time.time()
    os.makedirs(C.OUT_DIR, exist_ok=True)
    police, info = C.read_police()
    years = [y for i in info for y in i["years"]]
    if len(years) != len(set(years)):
        sys.exit("The same year appears in two police files; remove one of them.")
    print(f"read {len(police):,} records from {len(info)} files in {time.time() - t0:.0f}s")

    q1, q1meta = build_q1.build(police[police["Year"].isin(["2023", "2024"])])
    C.write_csv(q1, os.path.join(C.OUT_DIR, "q1_authorities.csv"))
    C.write_json(q1meta, os.path.join(C.OUT_DIR, "q1_meta.json"))
    print("q1:", q1meta["rows_by_year"], "police counts reproduce the merged file:", q1meta["count_check"]["same"], "/", q1meta["count_check"]["of"])

    q2, clusters, q2meta = build_q2.build(police)
    C.write_csv(q2, os.path.join(C.OUT_DIR, "q2_authorities.csv"))
    C.write_json(clusters, os.path.join(C.OUT_DIR, "q2_clusters.json"))
    C.write_json(q2meta, os.path.join(C.OUT_DIR, "q2_meta.json"))
    print("q2:", q2meta["authorities_with_records"], "authorities,", f"{q2meta['records_assigned']:,}", "records assigned")

    q3 = build_q3.build(police)
    q3["meta"]["sources"] = info
    C.write_json(q3, os.path.join(C.OUT_DIR, "q3_quarterly.json"))
    print("q3:", len(q3["periods"]), "periods; excluded:", q3["meta"]["excluded"])

    C.write_json({"sources": info, "built": q3["meta"]["generated"], "seconds": round(time.time() - t0)}, os.path.join(C.OUT_DIR, "build_info.json"))
    print(f"done in {time.time() - t0:.0f}s")

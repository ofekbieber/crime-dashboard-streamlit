"""
data.py — loads the processed data (data/processed, written by pipeline/run_all.py). The dashboard reads only
these small files, never the raw police files, so it fits the memory of Streamlit Community Cloud.
Inside Streamlit every loader is cached; outside (tests) a plain in-process cache is used.
"""
import json
import os
from functools import lru_cache

import pandas as pd

from . import theme
from .q3_metrics import Q3Data

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PROCESSED = os.path.join(ROOT, "data", "processed")
CONFIG = os.path.join(ROOT, "config", "categories.json")

try:  # inside Streamlit: cached across reruns and sessions
    import streamlit as _st
    _cache_data = _st.cache_data(show_spinner=False)
    _cache_resource = _st.cache_resource(show_spinner=False)
except Exception:  # tests, scripts
    _cache_data = _cache_resource = lru_cache(maxsize=None)


def _json(name):
    with open(os.path.join(PROCESSED, name), encoding="utf-8") as f:
        return json.load(f)


@_cache_data
def categories():
    """The seven offence characters (config/categories.json) with their fixed colours, then 'other'."""
    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    cats = [{"id": c["id"], "label": c["label"], "desc": c.get("desc", ""), "groups": c.get("groups", []), "types": c.get("types", []),
             "color": theme.CATEGORY[c["id"]]} for c in cfg["categories"]]
    return cats


UNCLASSIFIED = "לא מסווג (שאר עבירות)"   # police group 1200: counted in totals, never a category of its own


def category_labels(with_other=True):
    lab = {c["id"]: c["label"] for c in categories()}
    if with_other:
        lab["other"] = UNCLASSIFIED
    return lab


@_cache_data
def police_groups():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f).get("police_groups", [])


@_cache_data
def q1():
    return pd.read_csv(os.path.join(PROCESSED, "q1_authorities.csv"))


@_cache_data
def q1_meta():
    return _json("q1_meta.json")


@_cache_data
def q2():
    return pd.read_csv(os.path.join(PROCESSED, "q2_authorities.csv"))


@_cache_data
def q2_clusters():
    return _json("q2_clusters.json")


@_cache_data
def q2_meta():
    return _json("q2_meta.json")


@_cache_data
def basemap():
    """The map background of question 2 (Natural Earth outlines, data/reference/basemap_israel.geojson)."""
    with open(os.path.join(ROOT, "data", "reference", "basemap_israel.geojson"), encoding="utf-8") as f:
        return json.load(f)


@_cache_data
def q3_payload():
    return _json("q3_quarterly.json")


@_cache_resource
def q3():
    """Research question 3 data as a Q3Data object (crimeviz.q3_metrics)."""
    with open(CONFIG, encoding="utf-8") as f:
        cats = json.load(f)["categories"]
    return Q3Data(q3_payload(), cats)


@_cache_data
def build_info():
    path = os.path.join(PROCESSED, "build_info.json")
    return _json("build_info.json") if os.path.exists(path) else {}

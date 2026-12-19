"""Research question 2: crime, density and location."""
import pandas as pd
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q2 as C

CATS = [c["id"] for c in data.categories()]
LAB = data.category_labels()
SOCIO_LAB = {"ses": "אשכול חברתי־כלכלי", "wage": "שכר ממוצע", "unemp": "דמי אבטלה", "dependency": "יחס תלות", "acad": "בעלי תואר"}

A, CL = data.q2(), data.q2_clusters()
NAMES = dict(zip(A["key"], A["name"]))
A["rate"] = Mx.q2_rate(A)
ui.header("שאלה 2 · מרחב וצפיפות", "פשיעה, צפיפות ומיקום",
          "האם צפיפות האוכלוסייה והמיקום הגאוגרפי של רשות מקומית קשורים לשיעור הפשיעה המדווחת ולהרכב העבירות בה?")

c1, c2, c3 = ui.filter_bar(3)
min_pop = c1.selectbox("גודל אוכלוסייה", [0, 5000, 20000, 50000], key="q2_minpop",
                       format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים")
K = c2.radio("מספר אשכולות", [2, 3, 4, 5, 6], index=1, horizontal=True, key="q2_k")
search = c3.multiselect("חיפוש רשות (במפה ובתרשימי האשכולות)", sorted(A["name"]), key="q2_search", placeholder="הקלידו שם רשות")

V = A[A["population"] >= min_pop]
ui.caption_at(st, f"רשויות בתצוגה: {len(V)} מתוך {len(A)}. שיעור = רשומות עבירה לכל 1,000 תושבים בשנה, ממוצע 2022–2024.")
if search:   # the search marks the same authorities on the map and on both cluster charts (linked views)
    shown = [n for n in search if n in set(V["name"])]
    hidden = [n for n in search if n not in shown]
    no_socio = [n for n in shown if A.loc[A["name"] == n, "key"].iloc[0] not in CL["socio"]["pca"]]
    ui.caption_at(st, (f"{'מסומנת' if len(shown) == 1 else 'מסומנות'} בעיגול כהה במפה ובשני תרשימי האשכולות שמתחתיה: {', '.join(shown)}." if shown else "")
                  + (f" חסרים נתוני למ״ס, ולכן לא בתרשים החברתי־כלכלי: {', '.join(no_socio)}." if no_socio else "")
                  + (f" {'לא מוצגת' if len(hidden) == 1 else 'לא מוצגות'}, כי מתחת לסף האוכלוסייה: {', '.join(hidden)}." if hidden else ""))

info = CL["crime"]["by_k"][str(K)]
labels = {k: int(v) for k, v in info["labels"].items()}
outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
sizes = pd.Series(labels).value_counts().to_dict()
cl_names = {c: f"אשכול {c} ({ui.count(sizes.get(c, 0), 'רשות אחת', 'רשויות')})" for c in sorted(sizes)}

tab_map, tab_t = st.tabs(["א · מפה ואשכולות", "טבלה"])

with tab_map:
    ui.section("איפה השיעורים גבוהים, ואילו רשויות דומות בהרכב העבירות?")
    mode = st.radio("צביעת המפה", ["רביעוני שיעור הפשיעה", "אשכולות הרכב הפשיעה"], horizontal=True, key="q2_mode")
    Mp = V[V["lat"].notna()].copy()
    Mp["cluster"] = Mp["key"].map(labels)
    if mode.startswith("רביעוני"):
        Mp["q"] = Mx.quartiles(Mp["rate"])
        top_q = Mp[Mp["q"] == 3]
        top = Mp.loc[Mp["rate"].idxmax()]
        ui.finding(f"ברביעון העליון השיעור {top_q['rate'].min():.1f}–{top_q['rate'].max():.1f} רשומות לכל 1,000 תושבים בשנה; "
                   f"הגבוה ביותר: <b>{top['name']}</b> ({top['rate']:.1f}).")
        ui.chart(C.map_figure(Mp, "quartile", highlight=search, basemap=data.basemap()), key="q2_map")
        ui.unit("צבע = רביעון של שיעור הפשיעה (4 = הגבוה ביותר); גודל העיגול = אוכלוסייה. לחיצה על פריט במקרא מסתירה אותו.")
    else:
        words = Mx.separation_words(info["silhouette"])
        ui.finding(f"עם {K} אשכולות: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}; "
                   f"ההפרדה ביניהם <b>{words}</b> (מקדם צללית {info['silhouette']:.2f}).")
        ui.chart(C.map_figure(Mp, "cluster", highlight=search, labels=cl_names, basemap=data.basemap()), key="q2_map")
        ui.unit("צבע = אשכול של רשויות עם הרכב עבירות דומה; גודל העיגול = אוכלוסייה."
                + (f" רשויות חריגות (הרכב שונה מאוד משאר האשכול): {', '.join(NAMES[k] for k in outl)}." if outl else ""))

    ui.md_at(st, "#### מה מאפיין כל אשכול")
    prof, _ = Mx.cluster_profiles(A, labels, CATS, LAB, info)
    tbl = pd.DataFrame({"אשכול": prof["cluster"].map(lambda c: f"אשכול {c}"), "רשויות": prof["n"], "מאפיין בולט": prof["traits"],
                        "נמוך במיוחד": prof["low"], "שיעור משוקלל": prof["weighted_rate"], "צפיפות ממוצעת": prof["density"],
                        "חברי אשכול קטן": prof["members"].map(", ".join)})
    ui.table(tbl, key="q2_prof", decimals={"שיעור משוקלל": 1, "צפיפות ממוצעת": 0})

    ui.md_at(st, "#### האשכולות בשני ממדים")
    sinfo = CL["socio"]["by_k"][str(K)]
    slabels = {k: int(v) for k, v in sinfo["labels"].items()}
    ssizes = pd.Series(slabels).value_counts().to_dict()
    # letters and colours of their own, so they are not read as the crime clusters 1, 2, 3 or the CBS cluster (1-10)
    s_names = {c: f"קבוצה חברתית־כלכלית {'אבגדהו'[c - 1]} ({ui.count(ssizes[c], 'רשות אחת', 'רשויות')})" for c in sorted(ssizes)}
    in_view = lambda pts: {k: v for k, v in pts.items() if k in set(V["key"])}
    cw = [Mx.pca_axis_words(CL["crime"]["pca_loadings"], CL["crime"]["features"], LAB, i) for i in (0, 1)]
    sw = [Mx.pca_axis_words(CL["socio"]["pca_loadings"], CL["socio"]["features"], SOCIO_LAB, i) for i in (0, 1)]
    p1, p2 = st.columns(2)
    with p1:
        ui.md_at(st, "**לפי הרכב העבירות**")
        ui.chart(C.pca_scatter(in_view(CL["crime"]["pca"]), labels, NAMES, CL["crime"]["pca_var"], cw, cl_names, outliers=set(outl),
                               highlight=search), key="q2_pca_c")
    with p2:
        ui.md_at(st, "**לפי המצב החברתי־כלכלי (הלמ״ס 2023)**")
        ui.chart(C.pca_scatter(in_view(CL["socio"]["pca"]), slabels, NAMES, CL["socio"]["pca_var"], sw, s_names,
                               outliers=set(sinfo["tiny"]) | set(sinfo["far"]), color=T.socio_color, highlight=search), key="q2_pca_s")
    ui.unit(f"נקודה = רשות; טבעת = רשות חריגה; עיגול כהה = רשות שחיפשתם, מסומנת גם במפה; נקודות קרובות = רשויות דומות. אלה שתי חלוקות נפרדות של הרשויות, כל אחת ל-{K}: "
            "לפי הרכב העבירות (אשכולות 1, 2, 3...) ולפי חמשת המשתנים של הלמ״ס (קבוצות א, ב, ג...), ולכן קבוצה א אינה אשכול 1. "
            "לצירים אין יחידות: כל ציר מסכם כמה משתנים, וכתוב עליו מה הוא מבדיל.")

with tab_t:
    show = V[["name", "status", "district", "population", "density", "total", "rate"] + ["n_" + c for c in CATS]].copy()
    show["cluster"] = V["key"].map(labels)
    show = show.sort_values("rate", ascending=False).rename(columns={"name": "רשות", "status": "מעמד", "district": "מחוז", "population": "אוכלוסייה",
                                                                     "density": "צפיפות", "total": "רשומות 2022–2024", "rate": "שיעור לכל 1,000 בשנה",
                                                                     "cluster": "אשכול"} | {"n_" + c: LAB[c] for c in CATS})
    ui.table(show, key="q2_table", height=520, decimals={"שיעור לכל 1,000 בשנה": 1, "צפיפות": 0})

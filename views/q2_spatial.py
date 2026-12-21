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
search = c3.multiselect("חיפוש רשות", sorted(A["name"]), key="q2_search", placeholder="הקלידו שם רשות")

V = A[A["population"] >= min_pop]
ui.caption_at(st, f"רשויות בתצוגה: {len(V)} מתוך {len(A)}. שיעור = רשומות עבירה לכל 1,000 תושבים בשנה, ממוצע 2022–2024.")

info = CL["crime"]["by_k"][str(K)]
labels = {k: int(v) for k, v in info["labels"].items()}
outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
sizes = pd.Series(labels).value_counts().to_dict()
cl_names = {c: f"אשכול {c} ({ui.count(sizes.get(c, 0), 'רשות אחת', 'רשויות')})" for c in sorted(sizes)}

# Linked charts: authorities clicked on the map or boxed in either cluster chart are marked in all three.
# "Clear" starts the three charts again with fresh keys, which empties their selections.
gen = st.session_state.get("q2_sel_gen", 0)
KEYS = {name: name if gen == 0 else f"{name}_{gen}" for name in ("q2_map", "q2_pca_c", "q2_pca_s")}
chosen = set(search) | set().union(*(ui.selected_names(k) for k in KEYS.values()))
chosen_keys = {k for k, n in NAMES.items() if n in chosen}


def clear_selection():
    st.session_state["q2_sel_gen"] = gen + 1
    st.session_state["q2_search"] = []


ui.section("איפה השיעורים גבוהים, ואילו רשויות דומות בהרכב העבירות?")
mode = st.radio("צביעת המפה", ["רביעוני שיעור הפשיעה", "אשכולות הרכב הפשיעה"], horizontal=True, key="q2_mode")
if chosen:
    names_sel = sorted(chosen)
    s1, s2 = st.columns([5, 1])
    one = len(names_sel) == 1
    hidden = [n for n in names_sel if n not in set(V["name"])]     # chosen by search, or before the population filter changed
    no_socio = [n for n in names_sel if n not in hidden and next(k for k, v in NAMES.items() if v == n) not in CL["socio"]["pca"]]
    ui.caption_at(s1, f"{'נבחרה' if one else 'נבחרו'} {ui.count(len(names_sel), 'רשות אחת', 'רשויות')}: " + ", ".join(names_sel[:10])
                  + (f" ועוד {len(names_sel) - 10}" if len(names_sel) > 10 else "")
                  + f". {'היא מסומנת' if one else 'הן מסומנות'} במפה ובשני גרפי האשכולות."
                  + (f" חסרים נתוני למ״ס, ולכן לא בגרף החברתי־כלכלי: {', '.join(no_socio)}." if no_socio else "")
                  + (f" לא מוצגות כרגע, כי מתחת לסף האוכלוסייה: {', '.join(hidden)}." if hidden else ""))
    s2.button("ניקוי הבחירה", on_click=clear_selection, key="q2_clear")
else:
    ui.caption_at(st, "לחיצה על רשות במפה, או גרירת מלבן באחד מגרפי האשכולות למטה, מסמנת את הרשויות בשלושת התרשימים.")
Mp = V[V["lat"].notna()].copy()
Mp["cluster"] = Mp["key"].map(labels)
if mode.startswith("רביעוני"):
    Mp["q"] = Mx.quartiles(Mp["rate"])
    top_q = Mp[Mp["q"] == 3]
    top = Mp.loc[Mp["rate"].idxmax()]
    ui.finding(f"ברביעון העליון השיעור {top_q['rate'].min():.1f}–{top_q['rate'].max():.1f} רשומות לכל 1,000 תושבים בשנה; "
               f"הגבוה ביותר: <b>{top['name']}</b> ({top['rate']:.1f}).")
    ui.chart(C.map_figure(Mp, "quartile", highlight=chosen, basemap=data.basemap()), key=KEYS["q2_map"], select=True)
    ui.unit("צבע = רביעון של שיעור הפשיעה (4 = הגבוה ביותר); גודל העיגול = אוכלוסייה.")
else:
    words = Mx.separation_words(info["silhouette"])
    ui.finding(f"עם {K} אשכולות: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}; "
               f"ההפרדה ביניהם <b>{words}</b> (מקדם צללית {info['silhouette']:.2f}).")
    ui.chart(C.map_figure(Mp, "cluster", highlight=chosen, labels=cl_names, basemap=data.basemap()), key=KEYS["q2_map"], select=True)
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
                          highlight=chosen_keys), key=KEYS["q2_pca_c"], select=True)
with p2:
    ui.md_at(st, "**לפי המצב החברתי־כלכלי (הלמ״ס 2023)**")
    ui.chart(C.pca_scatter(in_view(CL["socio"]["pca"]), slabels, NAMES, CL["socio"]["pca_var"], sw, s_names,
                           outliers=set(sinfo["tiny"]) | set(sinfo["far"]), color=T.socio_color, highlight=chosen_keys),
             key=KEYS["q2_pca_s"], select=True)
ui.unit(f"נקודה = רשות; טבעת = רשות חריגה; נקודות קרובות = רשויות דומות. אלה שתי חלוקות נפרדות של הרשויות, כל אחת ל-{K}: "
        "לפי הרכב העבירות (אשכולות 1, 2, 3...) ולפי חמשת המשתנים של הלמ״ס (קבוצות א, ב, ג...), ולכן קבוצה א אינה אשכול 1. "
        "לצירים אין יחידות: כל ציר מסכם כמה משתנים, וכתוב עליו מה הוא מבדיל.")

# Does the crime cluster go with the socio-economic group? On every authority that has both, whatever the filters.
ui.md_at(st, "#### האם אשכול הפשיעה קשור למצב החברתי־כלכלי?")
ct = Mx.crosstab(labels, slabels)
p_text = "p קטן מ-0.001" if ct["p"] < 0.001 else T.ltr(f"p = {ct['p']:.3f}")   # no "<": it would be mirrored in the Hebrew line
v_text = T.ltr(f"Cramér's V = {ct['cramers_v']:.2f}")
ui.finding(f"עוצמת הקשר: <b>{v_text}</b> (קשר {Mx.strength_words(ct['cramers_v'])}; 0 = אין קשר, 1 = קשר מלא). "
           f"מבחן חי בריבוע: {p_text}, על {ct['n']} רשויות.")
ui.chart(C.crosstab_heatmap(ct, lambda c: "אבגדהו"[int(c) - 1]), key="q2_heat")
ui.unit(f"כל שורה היא אשכול פשיעה, וסכומה 100%: איזה חלק מהרשויות שלו נמצא בכל קבוצה חברתית־כלכלית. בסוגריים: מספר הרשויות. "
        f"החישוב על כל {ct['n']} הרשויות שיש להן את שני הסיווגים, בלי קשר לסינון האוכלוסייה. "
        "קשר כזה מתאר חפיפה בין שתי החלוקות, ואינו מוכיח שהמצב הכלכלי גורם להרכב הפשיעה.")
missing = sorted(NAMES[k] for k in labels if k not in slabels)
min_exp = "פחות מ-0.1" if ct["min_expected"] < 0.1 else f"{ct['min_expected']:.1f}"
notes = ([f"חסרים נתוני למ״ס, ולכן לא בטבלה הזו: {', '.join(missing)}."] if missing else []) + \
        ([f"בחלק מהמשבצות הספירה הצפויה קטנה מ-5 (הקטנה: {min_exp}), ולכן ערך p הוא קירוב בלבד."] if ct["min_expected"] < 5 else [])
if notes:
    ui.note(" ".join(notes))

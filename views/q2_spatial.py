"""Research question 2: where crime is reported, on one map coloured either by the crime rate or by composition."""
import streamlit as st

from crimeviz import data, metrics as Mx, ui
from crimeviz.charts import q2 as C

A, CL = data.q2(), data.q2_clusters()
NAMES = dict(zip(A["key"], A["name"]))
A["rate"] = Mx.q2_rate(A)
ui.header("שאלה 2 · מרחב", "פשיעה במרחב",
          "איפה בארץ שיעור הפשיעה המדווחת גבוה, ואיפה נמצאות רשויות עם הרכב עבירות דומה?")

c1, c2 = ui.filter_bar(2)
min_pop = c1.selectbox("גודל אוכלוסייה", [0, 5000, 20000, 50000], key="q2_minpop",
                       format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים")
c2.multiselect("חיפוש רשות", sorted(A["name"]), key="q2_search", placeholder="הקלידו שם רשות")

V = A[(A["population"] >= min_pop) & A["lat"].notna()].copy()
ui.caption_at(st, f"רשויות בתצוגה: {len(V)} מתוך {len(A)}. שיעור = רשומות עבירה לכל 1,000 תושבים בשנה, ממוצע 2022–2024.")
KEYS, chosen, clear_selection = ui.linked("q2", ("q2_map",), "q2_search")


def add_clicked(name):
    """An authority clicked on the map goes into the search box, and a second click takes it out. The search box keeps
    the choice when the map is drawn again (a new colouring, a filter, the mark itself)."""
    if name in NAMES.values():
        st.session_state["q2_search"] = sorted(set(st.session_state.get("q2_search") or []) ^ {name})


# The text and the controls of the map on one side, the map (tall, framed on the country) on the other; on a phone the
# map comes under the text.
col_text, col_map = st.columns([2, 3], gap="large")
with col_text:
    mode = st.radio("צביעת המפה", ["רביעוני שיעור הפשיעה", "אשכולות הרכב הפשיעה"], horizontal=True, key="q2_mode")
    if mode.startswith("רביעוני"):
        ui.section("איפה השיעורים גבוהים?")
        V["q"] = Mx.quartiles(V["rate"])
        top_q = V[V["q"] == 3]
        top = V.loc[V["rate"].idxmax()]
        ui.finding(f"ברביעון העליון השיעור {top_q['rate'].min():.1f}–{top_q['rate'].max():.1f} רשומות לכל 1,000 תושבים בשנה; "
                   f"הגבוה ביותר: <b>{top['name']}</b> ({top['rate']:.1f}).")
        fig = C.map_figure(V, "quartile", highlight=chosen, basemap=data.basemap())
        ui.unit("צבע = רביעון של שיעור הפשיעה בין הרשויות שבתצוגה: מהבהיר (1, הנמוך) לכהה (4, הגבוה); גודל העיגול = אוכלוסייה.")
    else:
        ui.section("איפה רשויות עם הרכב עבירות דומה?")
        K = ui.cluster_k(st, "q2_k")          # only with the cluster colouring, the only place it changes anything
        info = CL["crime"]["by_k"][str(K)]
        labels = {k: int(v) for k, v in info["labels"].items()}
        outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
        total = {c: sum(1 for v in labels.values() if v == c) for c in range(1, K + 1)}
        cl_names = {c: f"אשכול פשיעה {c} ({ui.count(total[c], 'רשות אחת', 'רשויות')})" for c in total}
        V["cluster"] = V["key"].map(labels)
        ui.finding(f"עם {K} אשכולות: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}; "
                   f"ההפרדה ביניהם <b>{Mx.separation_words(info['silhouette'])}</b> (מקדם צללית {info['silhouette']:.2f}).")
        fig = C.map_figure(V, "cluster", highlight=chosen, labels=cl_names, basemap=data.basemap())
        ui.unit("צבע = אשכול של רשויות עם הרכב עבירות דומה; גודל העיגול = אוכלוסייה. מה מאפיין כל אשכול, ואיך הוא קשור למצב "
                "החברתי־כלכלי: בשאלה 1, חלק ג."
                + (f" רשויות חריגות (הרכב שונה מאוד משאר האשכול): {', '.join(NAMES[k] for k in outl)}." if outl else ""))
    if chosen:
        ui.selection_line(st, chosen, "במפה",
                          [("לא מוצגות כרגע, כי מתחת לסף האוכלוסייה", [n for n in chosen if n not in set(V["name"])])])
        st.button("ניקוי הבחירה", on_click=clear_selection, key="q2_clear")
    else:
        ui.caption_at(st, "לחיצה על רשות במפה, או חיפוש שלה, מדגישה אותה ומחלישה את כל השאר. לחיצה נוספת עליה מבטלת. הסימון נשאר גם כשמחליפים את צביעת המפה.")
with col_map:
    ui.chart(fig, key=KEYS["q2_map"])
    ui.name_clicks(KEYS["q2_map"], add_clicked)

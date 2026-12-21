"""Research question 2: where crime is reported, on two maps of the same authorities."""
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

V = A[(A["population"] >= min_pop) & A["lat"].notna()]
ui.caption_at(st, f"רשויות בתצוגה: {len(V)} מתוך {len(A)}. שיעור = רשומות עבירה לכל 1,000 תושבים בשנה, ממוצע 2022–2024.")

# The two maps are linked: an authority clicked on either one, or found by the search, is marked on both.
KEYS, chosen, clear_selection = ui.linked("q2", ("q2_map_rate", "q2_map_cl"), "q2_search")
if chosen:
    s1, s2 = st.columns([5, 1])
    ui.selection_line(s1, chosen, "בשתי המפות",
                      [("לא מוצגות כרגע, כי מתחת לסף האוכלוסייה", [n for n in chosen if n not in set(V["name"])])])
    s2.button("ניקוי הבחירה", on_click=clear_selection, key="q2_clear")
else:
    ui.caption_at(st, "לחיצה על רשות באחת המפות, או חיפוש, מסמנת אותה בשתיהן.")

# Side by side on a wide screen, one under the other on a phone; each map tall and framed on the country.
col_rate, col_cl = st.columns(2, gap="large")

# ---------------------------------------------------------------- the crime rate
with col_rate:
    ui.section("איפה השיעורים גבוהים?")
    Mq = V.copy()
    Mq["q"] = Mx.quartiles(Mq["rate"])
    top_q = Mq[Mq["q"] == 3]
    top = Mq.loc[Mq["rate"].idxmax()]
    ui.finding(f"ברביעון העליון השיעור {top_q['rate'].min():.1f}–{top_q['rate'].max():.1f} רשומות לכל 1,000 תושבים בשנה; "
               f"הגבוה ביותר: <b>{top['name']}</b> ({top['rate']:.1f}).")
    ui.chart(C.map_figure(Mq, "quartile", highlight=chosen, basemap=data.basemap()), key=KEYS["q2_map_rate"], select=True)
    ui.unit("צבע = רביעון של שיעור הפשיעה בין הרשויות שבתצוגה: מהבהיר (1, הנמוך) לכהה (4, הגבוה); גודל העיגול = אוכלוסייה.")

# ---------------------------------------------------------------- the composition clusters
with col_cl:
    ui.section("איפה רשויות עם הרכב עבירות דומה?")
    K = ui.cluster_k(st, "q2_k")
    info = CL["crime"]["by_k"][str(K)]
    labels = {k: int(v) for k, v in info["labels"].items()}
    outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
    total = {c: sum(1 for v in labels.values() if v == c) for c in range(1, K + 1)}
    cl_names = {c: f"אשכול פשיעה {c} ({ui.count(total[c], 'רשות אחת', 'רשויות')})" for c in total}
    Mc = V.assign(cluster=V["key"].map(labels))
    ui.finding(f"עם {K} אשכולות: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}; "
               f"ההפרדה ביניהם <b>{Mx.separation_words(info['silhouette'])}</b> (מקדם צללית {info['silhouette']:.2f}).")
    ui.chart(C.map_figure(Mc, "cluster", highlight=chosen, labels=cl_names, basemap=data.basemap()), key=KEYS["q2_map_cl"], select=True)
    ui.unit("צבע = אשכול של רשויות עם הרכב עבירות דומה; גודל העיגול = אוכלוסייה. מה מאפיין כל אשכול, ואיך הוא קשור למצב "
            "החברתי־כלכלי: בשאלה 1, חלק ד."
            + (f" רשויות חריגות (הרכב שונה מאוד משאר האשכול): {', '.join(NAMES[k] for k in outl)}." if outl else ""))

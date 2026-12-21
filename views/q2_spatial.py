"""Research question 2: crime, location and density."""
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q2 as C

A, CL = data.q2(), data.q2_clusters()
NAMES = dict(zip(A["key"], A["name"]))
A["rate"] = Mx.q2_rate(A)
ui.header("שאלה 2 · מרחב וצפיפות", "פשיעה, מיקום וצפיפות",
          "איפה בארץ שיעור הפשיעה המדווחת גבוה, ואיפה נמצאות רשויות עם הרכב עבירות דומה? והאם ברשויות צפופות יותר יש יותר פשיעה?")

c1, c2 = ui.filter_bar(2)
min_pop = c1.selectbox("גודל אוכלוסייה", [0, 5000, 20000, 50000], key="q2_minpop",
                       format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים")
c2.multiselect("חיפוש רשות", sorted(A["name"]), key="q2_search", placeholder="הקלידו שם רשות")

V = A[A["population"] >= min_pop]
ui.caption_at(st, f"רשויות בתצוגה: {len(V)} מתוך {len(A)}. שיעור = רשומות עבירה לכל 1,000 תושבים בשנה, ממוצע 2022–2024.")

# Linked charts: authorities clicked on the map, boxed in the density chart or found by the search are marked in both.
KEYS, chosen, clear_selection = ui.linked("q2", ("q2_map", "q2_dens"), "q2_search")


def selection_row():
    if not chosen:
        ui.caption_at(st, "לחיצה על רשות במפה, או גרירת מלבן בתרשים הצפיפות, מסמנת את הרשויות בשני התרשימים.")
        return
    s1, s2 = st.columns([5, 1])
    in_view = set(V["name"])
    no_density = set(A.loc[A["density"].isna(), "name"])
    ui.selection_line(s1, chosen, "במפה ובתרשים הצפיפות",
                      [("אין להן צפיפות, ולכן לא בתרשים הצפיפות", [n for n in chosen if n in in_view and n in no_density]),
                       ("לא מוצגות כרגע, כי מתחת לסף האוכלוסייה", [n for n in chosen if n not in in_view])])
    s2.button("ניקוי הבחירה", on_click=clear_selection, key="q2_clear")


# Side by side on a wide screen (one under the other on a phone): the map, tall and framed on the country, and density.
selection_row()
col_map, col_dens = st.columns(2, gap="large")

# ---------------------------------------------------------------- the map
with col_map:
    ui.section("איפה השיעורים גבוהים, ואיפה כל אשכול?")
    mode = st.radio("צביעת המפה", ["רביעוני שיעור הפשיעה", "אשכולות הרכב הפשיעה"], horizontal=True, key="q2_mode")
    Mp = V[V["lat"].notna()].copy()
    if mode.startswith("רביעוני"):
        Mp["q"] = Mx.quartiles(Mp["rate"])
        top_q = Mp[Mp["q"] == 3]
        top = Mp.loc[Mp["rate"].idxmax()]
        ui.finding(f"ברביעון העליון השיעור {top_q['rate'].min():.1f}–{top_q['rate'].max():.1f} רשומות לכל 1,000 תושבים בשנה; "
                   f"הגבוה ביותר: <b>{top['name']}</b> ({top['rate']:.1f}).")
        ui.chart(C.map_figure(Mp, "quartile", highlight=chosen, basemap=data.basemap()), key=KEYS["q2_map"], select=True)
        ui.unit("צבע = רביעון של שיעור הפשיעה בין הרשויות שבתצוגה, מבהיר (1, הנמוך) לכהה (4, הגבוה); גודל העיגול = אוכלוסייה.")
    else:
        K = ui.cluster_k(st, "q2_k")
        info = CL["crime"]["by_k"][str(K)]
        labels = {k: int(v) for k, v in info["labels"].items()}
        outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
        total = {c: sum(1 for v in labels.values() if v == c) for c in range(1, K + 1)}
        cl_names = {c: f"אשכול פשיעה {c} ({ui.count(total[c], 'רשות אחת', 'רשויות')})" for c in total}
        Mp["cluster"] = Mp["key"].map(labels)
        ui.finding(f"עם {K} אשכולות: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}; "
                   f"ההפרדה ביניהם <b>{Mx.separation_words(info['silhouette'])}</b> (מקדם צללית {info['silhouette']:.2f}).")
        ui.chart(C.map_figure(Mp, "cluster", highlight=chosen, labels=cl_names, basemap=data.basemap()), key=KEYS["q2_map"], select=True)
        ui.unit("צבע = אשכול של רשויות עם הרכב עבירות דומה; גודל העיגול = אוכלוסייה. מה מאפיין כל אשכול, ואיך הוא קשור למצב "
                "החברתי־כלכלי: בשאלה 1, חלק ד."
                + (f" רשויות חריגות (הרכב שונה מאוד משאר האשכול): {', '.join(NAMES[k] for k in outl)}." if outl else ""))

# ---------------------------------------------------------------- density
with col_dens:
    ui.section("האם ברשויות צפופות יותר יש יותר פשיעה?")
    Dn = V.dropna(subset=["density"])
    if len(Dn) < 10:
        ui.info(f"בסינון הנוכחי יש צפיפות ל-{ui.count(len(Dn), 'רשות אחת', 'רשויות')} בלבד. הרחיבו את סינון האוכלוסייה.")
    else:
        rho, p, n = Mx.spearman(Dn["density"], Dn["rate"])
        p_text = "p קטן מ-0.001" if p < 0.001 else T.stat(f"p = {p:.3f}")   # no "<": it would be mirrored in the Hebrew line
        ui.finding(f"מתאם ספירמן בין הצפיפות לשיעור הפשיעה: <b>{T.stat(f'ρ = {rho:.2f}')}</b> ({Mx.correlation_words(rho)}; {p_text}), "
                   f"על {n} רשויות, כל אחת פעם אחת.")
        ui.chart(C.density_scatter(Dn, Mx.binned_medians(Dn["density"], Dn["rate"]), highlight=chosen), key=KEYS["q2_dens"], select=True)
        ui.unit("נקודה = רשות. הקו השחור עובר דרך השיעור החציוני בכל עשירון של צפיפות, ולכן מראה את המגמה בלי להניח לה צורה. "
                "שני הצירים לוגריתמיים: כל קו רשת ראשי רחוק פי 10 מהקודם בצפיפות.")
        no_d = int(V["density"].isna().sum())
        if no_d:
            ui.note(f"{ui.count(no_d, 'רשות אחת', 'רשויות')} ביהודה ושומרון לא בתרשים: הלמ״ס אינה מפרסמת להן שטח שיפוט, ולכן אין להן צפיפות. "
                    "ברשויות עם הרבה תיירים או עובדים מבחוץ (כמו אילת ותמר) השיעור לכל 1,000 תושבים גבוה מהפשיעה שחווים התושבים.")

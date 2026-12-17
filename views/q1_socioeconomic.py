"""Research question 1: crime and the socio-economic characteristics of local authorities."""
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q1 as C

CATS = [c["id"] for c in data.categories()]
LAB = data.category_labels()
SURVEY_VAR, SURVEY_LABEL = "safety", "תחושת ביטחון"

df_all = data.q1()
ui.header("שאלה 1 · חברה וכלכלה", "פשיעה ומאפיינים חברתיים־כלכליים",
          "האם המצב החברתי־כלכלי של רשות קשור לשיעור הפשיעה המדווחת ולהרכבה, ומה הקשר לתחושת הביטחון של התושבים?")

c1, c2, c3 = ui.filter_bar(3)
year = c1.selectbox("שנה", sorted(df_all["year"].unique(), reverse=True), key="q1_year")
districts = sorted(df_all["district"].unique())
sel_d = c2.multiselect("מחוז", districts, key="q1_districts", placeholder="כל המחוזות") or districts
min_pop = c3.selectbox("גודל אוכלוסייה", [0, 5000, 20000, 50000], key="q1_minpop",
                       format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים")

Y = df_all[df_all["year"] == year]
F = Y[Y["district"].isin(sel_d) & (Y["population"] >= min_pop)]
ui.caption_at(st, f"רשויות בתצוגה: {len(F)} מתוך {len(Y)} ב-{year}.")
if len(F) < 3:
    ui.warning("נשארו פחות משלוש רשויות. הרחיבו את המסננים.")
    st.stop()

tab_a, tab_b, tab_c, tab_t = st.tabs(["א · תחושת ביטחון ופשיעה", "ב · מצב כלכלי ופשיעה", "ג · פיזור לפי מחוז", "טבלה"])

# ---------------------------------------------------------------- A: sense of safety
with tab_a:
    ui.section("האם בערים שבהן התושבים מרגישים פחות בטוחים יש יותר פשיעה מדווחת?")
    S = F.dropna(subset=[SURVEY_VAR])
    if len(S) < 6:
        ui.info(f"לסקר החברתי יש נתונים ל-{ui.count(len(S), 'עיר אחת', 'ערים')} בלבד בסינון הנוכחי. כדי לחלק לשלוש רמות צריך לפחות 6.")
    else:
        levels = Mx.level_rates(S, SURVEY_VAR, CATS)
        ui.finding(f"ברמה הנמוכה של תחושת הביטחון השיעור המשוקלל הוא <b>{levels[0]['rate_total']:.1f}</b> רשומות לכל 1,000 תושבים, "
                   f"ברמה הבינונית <b>{levels[1]['rate_total']:.1f}</b> וברמה הגבוהה <b>{levels[2]['rate_total']:.1f}</b> ({year}, {len(S)} ערים).")
        flows = Mx.sankey_flows(S, SURVEY_VAR, CATS, T.DISTRICT_ORDER)
        ui.chart(C.sankey(levels, flows, CATS, LAB, SURVEY_LABEL), key="q1_sankey")
        ui.unit("משמאל: רמת תחושת הביטחון; באמצע: המחוז; מימין: קטגוריית העבירה. רוחב הרצועה = רשומות עבירה לכל 1,000 תושבים של כל הערים בתרשים.")

# ---------------------------------------------------------------- B: economy
with tab_b:
    ui.section("האם רשויות במצב כלכלי שונה נבדלות בשיעור הפשיעה ובהרכבה?")
    comp = Mx.ses_composition(F, CATS)
    hi, lo = comp.loc[comp["rate"].idxmax()], comp.loc[comp["rate"].idxmin()]
    if len(comp) == 1:
        ui.finding(f"באשכול {hi['ses']} השיעור המשוקלל הוא <b>{hi['rate']:.1f}</b> רשומות לכל 1,000 תושבים.")
    else:
        few = lambda r: f"; {ui.count(int(r['n']), 'רשות אחת', 'רשויות')} בלבד" if r["n"] < 5 else ""
        ui.finding(f"השיעור המשוקלל הגבוה ביותר באשכול <b>{hi['ses']}</b> ({hi['rate']:.1f} רשומות לכל 1,000 תושבים{few(hi)}), "
                   f"והנמוך ביותר באשכול <b>{lo['ses']}</b> ({lo['rate']:.1f}{few(lo)}).")
    ui.chart(C.ses_composition(comp, CATS, LAB), key="q1_comp")
    ui.unit("למעלה: השיעור המשוקלל של כל אשכול (1 = הנמוך ביותר), עם טווח 95%. למטה: הרכב שבע הקטגוריות באחוזים.")

# ---------------------------------------------------------------- C: districts
with tab_c:
    ui.section("איך מתפזר שיעור הפשיעה בתוך כל מחוז?")
    stats = {d: Mx.box_stats(g["rate"]) for d, g in F.groupby("district")}
    top_d, top = max(stats.items(), key=lambda kv: kv[1]["median"])
    ui.finding(f"החציון הגבוה ביותר: <b>מחוז {top_d}</b>, {top['median']:.1f} רשומות לכל 1,000 תושבים ({ui.count(top['n'], 'רשות אחת', 'רשויות')}).")
    ui.chart(C.box_by_district(F), key="q1_box")
    ui.unit("נקודה = רשות. הקו בקופסה = חציון; הקופסה = מהרביעון התחתון עד העליון.")

with tab_t:
    show = F[["name", "district", "rate", "offences", "population", "ses", "wage", "unemp", "acad", "safety", "satisfaction"]].sort_values("rate", ascending=False)
    ui.table(show.rename(columns={"name": "רשות", "district": "מחוז", "population": "אוכלוסייה", "ses": "אשכול", "wage": "שכר ממוצע לשכיר",
                                  "unemp": "% מקבלי דמי אבטלה", "acad": "% בעלי תואר", "safety": "תחושת ביטחון", "satisfaction": "שביעות רצון מהאזור",
                                  "offences": "רשומות עבירה", "rate": "שיעור לכל 1,000"}),
             key="q1_table", height=520, decimals={"שכר ממוצע לשכיר": 0, "% מקבלי דמי אבטלה": 1, "% בעלי תואר": 1, "תחושת ביטחון": 1, "שביעות רצון מהאזור": 1, "שיעור לכל 1,000": 1})

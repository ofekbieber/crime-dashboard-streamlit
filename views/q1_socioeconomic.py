"""Research question 1 — socio-economic and urban characteristics (part 1 of the project)."""
import pandas as pd
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q1 as C

CATS = [c["id"] for c in data.categories()]
LAB = data.category_labels()
SURVEY_VARS = {"safety": "תחושת ביטחון", "satisfaction": "שביעות רצון מאזור המגורים", "life": "שביעות רצון מהחיים"}
SURVEY_HELP = {"safety": "אחוז המרגישים ביטחון כשהם הולכים לבד בחושך באזור מגוריהם", "satisfaction": "אחוז המרוצים מאזור המגורים",
               "life": "אחוז המרוצים מחייהם"}
X_VARS = {"wage": ("שכר ממוצע לשכיר (₪)", ",.0f"), "unemp": ("אחוז מקבלי דמי אבטלה (20–67)", ".1f"),
          "acad": ("אחוז בעלי תואר מישראל (בני 35–55)", ".1f"), "ses": ("אשכול חברתי־כלכלי (1–10)", ".0f")}

df_all, meta = data.q1(), data.q1_meta()
ui.header("שאלה 1 · חברה וכלכלה", "פשיעה ומאפיינים חברתיים־כלכליים",
          "האם השכר, האבטלה, ההשכלה והאשכול החברתי־כלכלי של רשות קשורים לשיעור הפשיעה המדווחת ולהרכבה, ומה הקשר לתחושת הביטחון של התושבים?")

# ---------------------------------------------------------------- filters (same row, same order on every page)
c1, c2, c3, c4 = ui.filter_bar(4)
year = c1.selectbox("שנה", sorted(df_all["year"].unique(), reverse=True), key="q1_year")
districts = sorted(df_all["district"].unique())
# empty = every district: seven chips do not fit in the box, so the chosen ones were hidden (browser check, 8.12)
sel_d = c2.multiselect("מחוזות (חלוקת הלמ\"ס)", districts, key="q1_districts", placeholder="כל המחוזות",
                       help="בלי בחירה מוצגים כל המחוזות. בחירה של מחוז אחד או יותר מציגה רק אותם.") or districts
# two lists, not a range slider: in a Hebrew-language browser Streamlit's slider mirrors the handles but not the filled
# track, so the bar showed a different range from the handles (found in the browser check, 8.12)
s1, s2 = c3.columns(2)
ses_lo = s1.selectbox("אשכול מ־", list(range(1, 11)), index=0, key="q1_ses_lo",
                      help="האשכול החברתי־כלכלי של הלמ\"ס: 1 = הנמוך ביותר, 10 = הגבוה ביותר. מוצגות רשויות מהאשכול הזה ועד האשכול שבחרתם משמאל.")
ses_hi = s2.selectbox("עד אשכול", list(range(1, 11)), index=9, key="q1_ses_hi")
ses_rng = (min(ses_lo, ses_hi), max(ses_lo, ses_hi))
min_pop = c4.selectbox("גודל אוכלוסייה", [0, 2000, 5000, 10000, 20000, 50000], format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים", key="q1_minpop",
                       help="ביישוב קטן כמה עבירות בודדות משנות את השיעור לכל 1,000 במידה רבה, ולכן השיעור תנודתי. הסינון כבוי כברירת מחדל, ומתחת לפקדים כתוב כמה רשויות הוסתרו.")
with st.expander("מסננים נוספים"):
    e1, e2 = st.columns(2)
    Y = df_all[df_all["year"] == year]
    cities = e1.multiselect("רשויות מסוימות בלבד", sorted(Y["name"]), key="q1_cities", placeholder="כל הרשויות")
    max_rate = e2.number_input("שיעור פשיעה מקסימלי לכל 1,000 (0 = בלי הגבלה)", min_value=0.0, value=0.0, step=1.0, format="%.0f", key="q1_maxrate")

Y = df_all[df_all["year"] == year]
F = Y[Y["district"].isin(sel_d) & Y["ses"].between(*ses_rng)]
if max_rate > 0:
    F = F[F["rate"] <= max_rate]
if cities:
    F = F[F["name"].isin(cities)]
before_pop = len(F)
F = F[F["population"] >= min_pop]
RY = meta["refyears"][str(year)]
hidden_pop = before_pop - len(F)
st.caption(f"מוצגות {len(F)} מתוך {len(Y)} רשויות בקובץ לשנת {year}."
           + (f" {hidden_pop} רשויות שאוכלוסייתן קטנה מ-{min_pop:,} מוסתרות לפי בחירתכם." if min_pop and hidden_pop else "")
           + f" יחידת הספירה: רשומת עבירה (שורה בקובץ המשטרה), בלי שגיאות הזנה וסעיפי הגדרה. שנות ייחוס: אוכלוסייה {RY['population']}, סקר חברתי {RY['survey']},"
           f" השכלה {RY['acad']}; קודמים לשנת הפשיעה: שכר ממוצע {RY['wage']}, אשכול חברתי־כלכלי {RY['ses']}.")
if len(F) < 3:
    st.warning("נשארו פחות משלוש רשויות. הרחיבו את המסננים.")
    st.stop()

tab_a, tab_b, tab_c, tab_t = st.tabs(["א · תחושת ביטחון ופשיעה", "ב · מצב כלכלי ופשיעה", "ג · פיזור לפי מחוז", "טבלה"])

# ---------------------------------------------------------------- A: survey levels
with tab_a:
    ui.section("האם בערים שבהן התושבים מרגישים פחות בטוחים יש יותר פשיעה מדווחת?")
    a1, a2 = st.columns([2, 1])
    var = a1.radio("מדד מהסקר החברתי", list(SURVEY_VARS), format_func=SURVEY_VARS.get, horizontal=True, key="q1_var", help=SURVEY_HELP["safety"])
    view = a2.radio("תצוגה", ["זרימה", "עמודות"], horizontal=True, key="q1_view")
    S = F.dropna(subset=[var])
    if len(S) < 6:
        st.info(f"לסקר החברתי יש נתונים ל-{len(S)} רשויות בלבד בסינון הנוכחי. כדי לחלק לשלוש רמות צריך לפחות 6.")
    else:
        levels = Mx.level_rates(S, var, CATS)
        lo, hi = levels[0], levels[2]
        ui.finding(f"ברמה הנמוכה של {SURVEY_VARS[var]} השיעור המשוקלל הוא <b>{lo['rate_total']:.1f}</b> רשומות לכל 1,000 תושבים, "
                   f"ברמה הבינונית <b>{levels[1]['rate_total']:.1f}</b> וברמה הגבוהה <b>{hi['rate_total']:.1f}</b> ({year}, {len(S)} ערים).")
        ui.unit("שיעור משוקלל = סך רשומות העבירה של הערים ברמה ÷ סך האוכלוסייה שלהן × 1,000. כך עיר גדולה ועיר קטנה שוקלות לפי גודלן, ושיעורים של ערים שונות אינם מחוברים. "
                "בכל רמה כל המספרים חולקים מכנה אחד, האוכלוסייה של הערים שלה.")
        if view == "זרימה":
            ui.chart(C.sankey(levels, Mx.sankey_flows(levels, CATS), CATS, LAB, SURVEY_VARS[var]), key="q1_sankey")
            ui.note("<b>איך לקרוא:</b> כל רמה (משמאל) מתפצלת לשבע הקטגוריות שלה (מימין). גובה הרמה = סך השיעורים של שבע הקטגוריות בערים שלה; "
                    "כל רצועה = השיעור של קטגוריה אחת באותן ערים, לכל 1,000 תושבים. לכל רמה יש צמתי קטגוריה משלה, ולכן אין צומת שמחבר שיעורים של אוכלוסיות שונות. "
                    "כל התרשים על אותו קנה מידה: משווים רצועות באותו צבע בין הרמות. "
                    "שכבת המחוזות של התרשים המקורי הוסרה, כי שיעורים של קבוצות שונות אינם מצטברים; המחוזות והערים של כל רמה מופיעים בחלונית."
                    + (" המספר ליד כל רמה הוא סך שבע הקטגוריות; השיעור במשפט שמעל התרשים כולל גם רשומות \"שאר עבירות\" שאינן משויכות לקטגוריה, "
                       "ולכן הוא מעט גבוה יותר (" + ", ".join(f"{lv['label']}: {lv['rate_classified']:.1f} לעומת {lv['rate_total']:.1f}" for lv in levels) + ")."
                       if any(f"{lv['rate_classified']:.1f}" != f"{lv['rate_total']:.1f}" for lv in levels) else ""))
        else:
            ui.chart(C.levels_bars(levels, CATS, LAB, SURVEY_VARS[var]), key="q1_levelbars")
        cols = st.columns(3)
        for col, lv in zip(cols, levels):  # right to left under RTL: low, middle, high
            col.markdown(f'<div class="cv-card">{ui.chip(T.LEVEL[lv["level"]])}<b>רמה {lv["label"]}</b> ({lv["n"]} ערים, {lv["range"][0]:.0f}–{lv["range"][1]:.0f}%)<br>'
                         f'<span style="color:{T.INK2}">{", ".join(lv["cities"])}</span></div>', unsafe_allow_html=True)
        ui.note(f"<b>מגבלה:</b> הסקר החברתי של הלמ\"ס כולל רק את {len(meta['survey_cities'][str(year)])} הערים הגדולות, ולכן כל רמה מבוססת על כ-6 ערים. "
                f"מעבר של עיר אחת בין רמות יכול לשנות את התמונה (כך קרה כשעברנו לסקר של אותה שנה). הממצא מתאר את הערים האלה בלבד ואינו מוכיח קשר סיבתי.")

# ---------------------------------------------------------------- B: economy
with tab_b:
    ui.section("האם רשויות במצב כלכלי שונה נבדלות בשיעור הפשיעה?")
    b1, b2 = st.columns(2)
    xvar = b1.selectbox("משתנה כלכלי (ציר אופקי)", list(X_VARS), format_func=lambda k: X_VARS[k][0], key="q1_x")
    yopts = {"rate": "שיעור פשיעה כולל"} | {c: f"{LAB[c]}" for c in CATS}
    yvar = b2.selectbox("שיעור (ציר אנכי)", list(yopts), format_func=yopts.get, key="q1_y")
    if yvar == "rate":
        y_get, n_get, ylab = (lambda d: d["rate"]), (lambda d: d["offences"]), "רשומות עבירה לכל 1,000 תושבים"
    else:
        y_get, n_get, ylab = (lambda d: d["n_" + yvar] / d["population"] * 1000), (lambda d: d["n_" + yvar]), f"{LAB[yvar]}: רשומות לכל 1,000 תושבים"
    P = F.dropna(subset=[xvar])
    fig, fit = C.scatter(P, xvar, X_VARS[xvar][0], y_get, ylab, n_get, X_VARS[xvar][1])
    if fit:
        strength = "חלש" if abs(fit["r"]) < 0.3 else ("בינוני" if abs(fit["r"]) < 0.5 else "חזק")
        ui.finding(f"המתאם בין {X_VARS[xvar][0]} ל{yopts[yvar]} הוא <b>{T.ltr('%+.2f' % fit['r'])}</b> (קשר {strength}); המשתנה מסביר {fit['r2'] * 100:.0f}% מההבדלים בין {fit['n']} הרשויות.")
    ui.unit("נקודה לכל רשות. הצבע: האשכול החברתי־כלכלי. בחלונית: מספר הרשומות וטווח 95% של השיעור (רעש ספירה בלבד).")
    ui.chart(fig, key="q1_scatter")

    st.markdown("#### הרכב הפשיעה לפי אשכול חברתי־כלכלי")
    comp = Mx.ses_composition(F, CATS)
    ui.unit("למעלה: השיעור הכולל המשוקלל של כל אשכול (סך הרשומות ÷ סך האוכלוסייה). למטה: איזה חלק מהרשומות המסווגות שייך לכל אחת משבע הקטגוריות (סכום 100%). "
            "\"שאר עבירות\" של המשטרה (קבוצה 1200, כ-0.05% מהרשומות) נספרות בשיעור הכולל ולא בהרכב. שני המדדים מוצגים בנפרד, על אותו ציר אשכולות.")
    ui.chart(C.ses_composition(comp, CATS, LAB), key="q1_comp")
    few = comp[comp["n"] < 5]["ses"].tolist()
    if few:
        ui.note(f"באשכולות {', '.join(map(str, few))} יש פחות מ-5 רשויות בסינון הנוכחי, ולכן הנתון שלהם תנודתי.")

# ---------------------------------------------------------------- C: districts
with tab_c:
    ui.section("איך מתפזר שיעור הפשיעה בתוך כל מחוז?")
    stats = {d: Mx.box_stats(g["rate"]) for d, g in F.groupby("district")}
    top = max(stats.items(), key=lambda kv: kv[1]["median"])
    ui.finding(f"החציון הגבוה ביותר: <b>מחוז {top[0]}</b>, {top[1]['median']:.1f} רשומות לכל 1,000 תושבים ({top[1]['n']} רשויות).")
    ui.unit("קופסה לכל מחוז: הקו = חציון, הקופסה = הרבעון התחתון עד העליון, השפמים = עד פי 1.5 מטווח הקופסה; כל רשות היא נקודה. מחוז לפי הלמ\"ס (לא מחוז משטרה).")
    ui.chart(C.box_by_district(F), key="q1_box")

with tab_t:
    show = F[["name", "district", "population", "ses", "wage", "unemp", "acad", "safety", "satisfaction", "offences", "rate"]].sort_values("rate", ascending=False)
    ui.table(show.rename(columns={"name": "רשות", "district": "מחוז", "population": "אוכלוסייה", "ses": "אשכול", "wage": "שכר ממוצע לשכיר", "unemp": "% מקבלי דמי אבטלה",
                                  "acad": "% בעלי תואר", "safety": "תחושת ביטחון", "satisfaction": "שביעות רצון מהאזור", "offences": "רשומות עבירה", "rate": "שיעור לכל 1,000"}),
             key="q1_table", height=520,
             column_config={"שיעור לכל 1,000": st.column_config.NumberColumn(format="%.1f"), "שכר ממוצע לשכיר": st.column_config.NumberColumn(format="%d")})

with st.expander("הערות: מה נבדק, מה שונה מהמקור ומה המגבלות"):
    cc = meta["count_check"]
    st.markdown(f"""
- **שחזור הקובץ המאוחד של חלק 1:** הספירות לפי קבוצת משטרה, שחושבו מחדש מקובצי המשטרה, זהות לקובץ ב-{cc['same']} מתוך {cc['of']} שורות. עמודות הלמ"ס זהות לקובצי lamas_2023/2024 (נבדק בבדיקות האוטומטיות).
- **סוגי העבירה:** שבע הקטגוריות המאוחדות של הפרויקט (ראו "נתונים והגדרות"). "איומים" ו"קטטות" נכללים באלימות, ולכן "אלימות" גדולה בערך פי 2 מ"עבירות נגד גוף" של המשטרה.
- **הסקר החברתי:** כל שנה מהקובץ של אותה שנה (2023 ← lamas_2023, 2024 ← lamas_2024). הרצלייה משויכת לסקר (במקור נפלה בגלל הבדל כתיב).
- **Sankey:** הרוחב הוא שיעור משוקלל לכל 1,000 בתוך כל רמה. במקור הוא היה סכום של שיעורי ערים, מספר בלי משמעות. לכל רמה צמתי קטגוריה משלה, ושכבת המחוזות הוסרה, כי בשני המקרים היו מתחברים שיעורים של אוכלוסיות שונות.
- **"שאר עבירות"** (קבוצה 1200 של המשטרה) אינה קטגוריה: נספרת בשיעורים הכוללים ולא בהרכב, כמו בכל הפרויקט.
- **שטח מצטבר ← עמודות הרכב:** החלפה שאושרה. השיעור הכולל משוקלל באוכלוסייה.
- **גרף האנומליות הוסר** לפי החלטת הצוות; גרף הקופסאות נשאר.
- **סינון:** העיבוד המקורי של חלק 1 משאיר רק רשויות עם אוכלוסייה מעל 1,000, אשכול חברתי־כלכלי ושיעור. הוצאו: {', '.join(meta['dropped_by_preprocessing'])}. אלה מועצות שהוקמו אחרי 2021, ובקובץ 2023 אין להן אשכול; בקובץ 2024 יש. לכן 255 רשויות ב-2023 ו-257 ב-2024.
""")

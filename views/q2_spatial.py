"""Research question 2 — physical and spatial characteristics (part 2 of the project)."""
import pandas as pd
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q2 as C

CATS = [c["id"] for c in data.categories()]
LAB = data.category_labels()
SOCIO_LAB = {"ses": "אשכול חברתי־כלכלי", "wage": "שכר ממוצע", "unemp": "דמי אבטלה", "dependency": "יחס תלות", "acad": "בעלי תואר"}

A, meta, CL = data.q2(), data.q2_meta(), data.q2_clusters()
NAMES = dict(zip(A["key"], A["name"]))
A["rate"] = Mx.q2_rate(A)
ui.header("שאלה 2 · מרחב וצפיפות", "פשיעה, צפיפות ומיקום",
          "האם צפיפות האוכלוסייה והמיקום הגאוגרפי של רשות מקומית קשורים לשיעור הפשיעה המדווחת ולהרכב העבירות בה?")

c2, c3, c4 = ui.filter_bar(3)
min_pop = c2.selectbox("גודל אוכלוסייה", [0, 2000, 5000, 10000, 20000, 50000], format_func=lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים", key="q2_minpop",
                       help="ברשות קטנה כמה עבירות משנות את השיעור במידה רבה. כבוי כברירת מחדל; כתוב כמה רשויות הוסתרו.")
K = c3.radio("מספר אשכולות (K)", [2, 3, 4, 5, 6], index=1, horizontal=True, key="q2_k", help="ברירת המחדל 3: החלוקה היציבה ביותר, בלי אשכול של רשות אחת.")
search = c4.multiselect("חיפוש רשות במפה", sorted(A["name"]), key="q2_search", placeholder="הקלידו שם רשות")

V = A[A["population"] >= min_pop]
hidden = len(A) - len(V)
st.caption(f"יחידת הספירה: רשומת עבירה (שורה בקובץ המשטרה) ב-2022–2024, בלי שגיאות הזנה וסעיפי הגדרה. {meta['records_assigned']:,} רשומות שויכו ל-{meta['authorities_with_records']} רשויות "
           f"לפי סמל היישוב (מועצות אזוריות לפי שם המועצה). שיעור = רשומות ÷ (אוכלוסייה סוף 2023 × 3) × 1,000."
           + (f" {hidden} רשויות שאוכלוסייתן קטנה מ-{min_pop:,} מוסתרות לפי בחירתכם." if hidden else ""))

# 8.12: the violin chart of rate by density group was removed at the user's request; density stays in the table,
# in the cluster profiles and in the map's hover text
tab_map, tab_t = st.tabs(["א · מפה ואשכולות", "טבלה"])
MONTHS = {"Q1": "ינואר–מרץ", "Q2": "אפריל–יוני", "Q3": "יולי–ספטמבר", "Q4": "אוקטובר–דצמבר"}


def timing_text(fq, o):
    """When the authority's records were made (q2_meta.flagged_quarters): one quarter holding a quarter or more of
    them is named, with the shares of its two most unusual characters; otherwise the spread is stated."""
    if not fq:
        return ""
    tot = [sum(fq["counts"].get(c, [0] * len(fq["periods"]))[i] for c in CATS) for i in range(len(fq["periods"]))]
    i = max(range(len(tot)), key=tot.__getitem__)
    share = tot[i] / sum(tot) * 100
    if share < 25:
        return f" הרשומות שלה מתפזרות על פני כל {len(tot)} הרבעונים (ברבעון העמוס ביותר {share:.0f}%), כך שההרכב החריג אינו תוצאה של רבעון אחד."
    y, q = fq["periods"][i].split("-")
    when = f"{MONTHS[q]} {y}" + (" (הרבעון שבו החלה המלחמה ב-7 באוקטובר)" if fq["periods"][i] == "2023-Q4" else "")
    part = "; ".join(f"{fq['counts'][c][i] / sum(fq['counts'][c]) * 100:.0f}% מרשומות {LAB[c]}" for c, _, _ in o["top"][:2] if sum(fq["counts"].get(c, [0])) and fq["counts"][c][i] / sum(fq["counts"][c]) >= 0.25)
    return (f" {share:.0f}% מהרשומות שלה נרשמו ברבעון אחד, {when}" + (f", ובהן {part}" if part else "") +
            ". זה תיאור של העיתוי בלבד: הנתונים לא אומרים מה גרם לרישום.")


def outlier_text(K, info, profs, fqs):
    """The written explanation of the flagged authorities under the map: why each is unusual (from the data), when its
    records were made, and how much they move the clustering of the others (pipeline/build_q2.sensitivity)."""
    rows = []
    for o in profs:
        (c1, v1, m1), (c2, v2, m2) = o["top"][0], o["top"][1]
        peers = "שאר הרשויות" if o["alone"] else f"שאר חברי אשכול {o['cluster']}"
        why = (f"היא לבדה באשכול {o['cluster']}, כי הרכב העבירות שלה שונה מכל השאר" if o["alone"] else
               f"היא רחוקה מאוד ממרכז אשכול {o['cluster']}: ציון מרחק {T.ltr('%.1f' % o['z'])}, כשהסף לסימון הוא 6")
        rows.append(f"<li><b>{o['name']}</b> ({o['status']}, {o['population']:,} תושבים, {o['records']:,} רשומות מסווגות ב-2022–2024). {why}. "
                    f"ההבדלים הגדולים ביותר: {LAB[c1]}, {v1:.0f}% מהרשומות שלה לעומת {m1:.0f}% בממוצע אצל {peers}; "
                    f"{LAB[c2]}, {v2:.0f}% לעומת {m2:.0f}%.{timing_text(fqs.get(o['key']), o)}</li>")
    w = info.get("without_flagged")
    effect = ""
    if w:
        share = len(w["moved"]) / w["of"] * 100
        size = "קטנה" if w["ari"] >= 0.9 else ("בינונית" if w["ari"] >= 0.7 else "גדולה")
        rerun = (f"עם K={w['k_rerun']}, כי האשכול שהיה מורכב רק מרשויות חריגות נשאר ריק" if w["k_rerun"] != K else f"עם אותו K={K}")
        effect = (f"<p><b>איך הן עשויות להשפיע על הניתוח:</b> K-Means מציב כל מרכז אשכול בממוצע של חבריו, ולכן רשות רחוקה מושכת אליה את מרכז האשכול שלה, "
                  f"והרכב חריג מאוד יכול לקבל אשכול משלו ולהקטין את מספר האשכולות שנשארים לשאר הרשויות. כדי למדוד את זה, האשכולות חושבו שוב בלי הרשויות המסומנות, {rerun}: "
                  f"{len(w['moved'])} מתוך {w['of']} הרשויות האחרות ({share:.0f}%) עברו לאשכול אחר, ומדד ראנד המתוקנן הוא {T.ltr('%.2f' % w['ari'])} "
                  f"(1 = אותה חלוקה בדיוק). ההשפעה שלהן על החלוקה של שאר הרשויות <b>{size}</b> "
                  "(קטנה: מדד 0.9 ומעלה; בינונית: 0.7 עד 0.9; גדולה: מתחת ל-0.7).</p>")
    return (f'<div class="cv-note"><b>רשויות חריגות בחלוקה הנוכחית (K={K})</b>'
            f"<ul>{''.join(rows)}</ul>"
            "<p>ציון המרחק משווה את המרחק של הרשות ממרכז האשכול שלה למרחקים של כל הרשויות: 0 = מרחק טיפוסי, וכל יחידה היא סטייה טיפוסית אחת (לפי החציון, כך שהחריגות עצמן לא משנות את הסולם). "
            f"אצל שאר הרשויות בחלוקה הזו הציון הגבוה ביותר הוא {T.ltr('%.1f' % max(z for kk, z in info['robust_z'].items() if kk not in set(info['far']) | set(info['tiny'])))}.</p>"
            f"{effect}"
            "<p>הן נשארות בנתונים, באשכולות ובכל החישובים, ומוצגות במפה כמו שאר חברי האשכול שלהן. אפשר למצוא אותן בחיפוש שמעל המפה, "
            "בחלונית שנפתחת מעל הנקודה ובטבלה; בתרשימי המבנה בשני ממדים הן מסומנות בטבעת.</p></div>")


no_d = A[A["density_group"].isna()]

with tab_map:
    ui.section("איפה השיעורים גבוהים, ואילו רשויות דומות בהרכב העבירות?")
    mode = st.radio("צביעת המפה", ["רבעוני שיעור הפשיעה", "אשכולות הרכב הפשיעה"], horizontal=True, key="q2_mode")
    info = CL["crime"]["by_k"][str(K)]
    labels = {k: int(v) for k, v in info["labels"].items()}
    outl = set(info["tiny"]) | set(info["far"])
    Mp = V[V["lat"].notna()].copy()
    Mp["cluster"] = Mp["key"].map(labels)
    Mp["cluster_label"] = Mp["cluster"].map(lambda c: f" · אשכול {int(c)}" if c == c else "")
    sizes = pd.Series(labels).value_counts().to_dict()
    cl_names = {c: f"אשכול {c} ({sizes.get(c, 0)} רשויות)" + (" — רשות חריגה, לא קבוצה" if sizes.get(c, 0) < 3 else "") for c in sorted(sizes)}
    if mode.startswith("רבעוני"):
        Mp["q"] = Mx.quartiles(Mp["rate"])
        fig = C.map_figure(Mp, "quartile", highlight=search, basemap=data.basemap())
        cuts = Mp.groupby("q")["rate"].agg(["min", "max"])
        ui.unit("רבעונים של השיעור הכולל, מחושבים על הרשויות שבמפה: " + " · ".join(f"רבעון {q + 1}: {r['min']:.1f}–{r['max']:.1f}" for q, r in cuts.iterrows()) + ". גודל העיגול: לפי האוכלוסייה.")
    else:
        fig = C.map_figure(Mp, "cluster", highlight=search, labels=cl_names, basemap=data.basemap())
        ui.unit("צבע = אשכול הרכב הפשיעה (ראו הטבלה למטה). רשויות חריגות מוצגות כמו שאר חברי האשכול שלהן; ההסבר עליהן מתחת למפה. לחיצה על פריט במקרא מסתירה או מציגה אותו.")
    ui.chart(fig, key="q2_map")
    if not mode.startswith("רבעוני") and outl:
        st.markdown(outlier_text(K, info, Mx.outlier_profiles(A, labels, outl, CATS, info), meta.get("flagged_quarters", {})), unsafe_allow_html=True)
    ui.note("כל רשות מוצגת כנקודה אחת: מרכז היישוב או משרדי המועצה. <b>נווה מדבר</b> מוצגת במיקום של ביר הדאג', היישוב הגדול שלה; הנקודה מייצגת את המועצה לצורך ההצגה ולא את כל שטח השיפוט. "
            f"המיקום של {len(meta['coords_corrected'])} רשויות תוקן לפי מקורות מתועדים (data/reference/coordinate_corrections.json). רקע המפה: קווי המתאר של ישראל, יהודה ושומרון ועזה והמדינות השכנות, מתוך Natural Earth (נחלת הכלל). הרקע שמור בפרויקט ואינו נטען מהאינטרנט.")

    # ---- cluster profiles
    st.markdown("#### מה מאפיין כל אשכול")
    prof, ov = Mx.cluster_profiles(A, labels, CATS, LAB, info)
    words = Mx.separation_words(info["silhouette"])
    ui.finding(f"עם K={K}: גודלי האשכולות {', '.join(map(str, sorted(info['sizes'], reverse=True)))}. ההפרדה בין האשכולות <b>{words}</b> (מקדם צללית {info['silhouette']:.2f}); "
               f"היציבות {info['stability_ari']:.2f} (1 = אותה חלוקה בכל 20 הרצות עם זרעים שונים).")
    tbl = prof.assign(**{"אשכול": prof["cluster"].map(lambda c: f"אשכול {c}"), "רשויות": prof["n"],
                         "מאפיין בולט (חלק ממוצע; פי כמה מהממוצע)": prof["traits"], "נמוך במיוחד": prof["low"],
                         "שיעור ממוצע לכל 1,000": prof["rate"].round(1), "שיעור משוקלל": prof["weighted_rate"].round(1),
                         "צפיפות ממוצעת": prof["density"].round(0), "חברי אשכול קטן": prof["members"].map(", ".join)})
    ui.table(tbl[["אשכול", "רשויות", "מאפיין בולט (חלק ממוצע; פי כמה מהממוצע)", "נמוך במיוחד", "שיעור ממוצע לכל 1,000", "שיעור משוקלל", "צפיפות ממוצעת", "חברי אשכול קטן"]], key="q2_prof")
    if outl:
        ui.note("<b>רשויות חריגות</b> בחלוקה הזו: " + ", ".join(NAMES[k] for k in sorted(outl, key=lambda k: -info["robust_z"][k])) +
                ". הן נשארות באשכולות ובכל החישובים; ההסבר מופיע מתחת למפה כשהמפה צבועה לפי אשכולות.")

    # ---- PCA views
    st.markdown("#### מבנה האשכולות בשני ממדים")
    sk = st.radio("מספר אשכולות חברתיים־כלכליים", [2, 3, 4, 5, 6], index=K - 2, horizontal=True, key="q2_sk")
    sinfo = CL["socio"]["by_k"][str(sk)]
    slabels = {k: int(v) for k, v in sinfo["labels"].items()}
    p1, p2 = st.columns(2)
    cw = [Mx.pca_axis_words(CL["crime"]["pca_loadings"], CL["crime"]["features"], LAB, i) for i in (0, 1)]
    sw = [Mx.pca_axis_words(CL["socio"]["pca_loadings"], CL["socio"]["features"], SOCIO_LAB, i) for i in (0, 1)]
    with p1:
        st.markdown("**אשכולות הרכב הפשיעה**")
        ui.chart(C.pca_scatter(CL["crime"]["pca"], labels, NAMES, CL["crime"]["pca_var"], cw, "אשכול", outliers=outl), key="q2_pca_c")
    with p2:
        st.markdown("**אשכולות חברתיים־כלכליים (למ\"ס 2023)**")
        ui.chart(C.pca_scatter(CL["socio"]["pca"], slabels, NAMES, CL["socio"]["pca_var"], sw, "אשכול חב\"כ", outliers=set(sinfo["tiny"]) | set(sinfo["far"])), key="q2_pca_s")

    # ---- association
    st.markdown("#### האם אשכול הפשיעה קשור למצב החברתי־כלכלי?")
    ct = Mx.crosstab(labels, slabels)
    ui.finding(f"עוצמת הקשר: Cramér's V = <b>{ct['cramers_v']:.2f}</b> (קשר {Mx.strength_words(ct['cramers_v'])}; 0 = אין קשר, 1 = קשר מלא), "
               f"מבחן חי-בריבוע p={ct['p']:.1g}, {ct['n']} רשויות שיש להן את שני הסיווגים.")
    ui.unit("כל שורה היא אשכול פשיעה, וסכומה 100%: איזה חלק מהרשויות שלו נמצא בכל אשכול חברתי־כלכלי. בסוגריים: מספר הרשויות. n = מספר הרשויות בשורה או בעמודה.")
    ui.chart(C.crosstab_heatmap(ct), key="q2_heat")
    no_socio = A[A["key"].isin(set(labels) - set(slabels))]
    if len(no_socio):
        miss = lambda r: ", ".join(SOCIO_LAB[v] for v in SOCIO_LAB if pd.isna(r[v]))
        ui.note(f"<b>{len(labels)} רשויות באשכולות הפשיעה, {ct['n']} כאן:</b> " + "; ".join(f"{r['name']} (חסר בקובץ הלמ\"ס 2023: {miss(r)})" for _, r in no_socio.iterrows()) +
                ". שתיהן מועצות מקומיות שהוקמו אחרי 2021, ולכן אין להן אשכול חברתי־כלכלי של מדד 2021 בקובץ הזה. "
                "הן נשארות באשכולות הפשיעה, במפה ובטבלה, ואינן באשכולות החברתיים־כלכליים ובטבלה הזו. מאותה סיבה הן חסרות גם בשורות 2023 של שאלה 1.")
    if ct["min_expected"] < 5:
        ui.note(f"בחלק מהמשבצות הספירה הצפויה קטנה מ-5 (הקטנה: {ct['min_expected']:.1f}), ולכן ערך p הוא קירוב בלבד.")

    with st.expander("איך נוצרו האשכולות ואיך קוראים את התרשימים"):
        st.markdown(f"""
- **איך נוצרו האשכולות:** לכל רשות חישבנו איזה חלק מרשומות העבירה שלה שייך לכל אחת משבע הקטגוריות. החלקים תוקננו (ממוצע 0, סטיית תקן 1), והרשויות חולקו ל-K קבוצות באלגוריתם K-Means, כמו בעבודה המקורית. כך שתי רשויות באותו אשכול דומות ב**הרכב** העבירות, לא בכמות.
- **מה כל נקודה בפיזור:** רשות אחת. צבע הנקודה = האשכול שלה. טבעת = רשות חריגה.
- **מה הצירים:** PCA מסכם את שבעת החלקים לשני צירים שמסבירים יחד {sum(CL['crime']['pca_var']) * 100:.0f}% מההבדלים בין הרשויות. ציר 1 מבדיל בעיקר בין {cw[0]}, וציר 2 בין {cw[1]}. מרחק בין נקודות = שוני בהרכב. לצירים אין יחידות.
- **הפיזור החברתי־כלכלי** בנוי באותה דרך מחמשת המשתנים של הלמ\"ס (אשכול, שכר, דמי אבטלה, יחס תלות, בעלי תואר), אותו קובץ כמו בחלק 1. ציר 1 שם מבדיל בעיקר בין {sw[0]}.
- **מה מאפיין אשכול:** בטבלה. "פי 2.0" פירושו שהחלק הממוצע של הקטגוריה באשכול כפול מהחלק הממוצע בכל הרשויות.
- **מפת החום:** כל שורה היא אשכול פשיעה. הצבע הוא אחוז הרשויות של השורה שנמצאות בכל אשכול חברתי־כלכלי, ולכן שורות בגדלים שונים ניתנות להשוואה (בספירות גולמיות אשכול גדול נראה "חזק" רק בגלל גודלו).
- **תיאור מול קשר:** הטבלה מתארת את האשכולות. מפת החום ו-Cramér's V בודקים אם הם חופפים לאשכולות החברתיים־כלכליים. קשר כזה אינו מוכיח שהמצב הכלכלי גורם להרכב הפשיעה.
- **שינוי K:** הגודלים, מקדם הצללית והיציבות מתעדכנים. ב-K=4 ומעלה המועצה האזורית אשכול נשארת לבד, ולכן היא מסומנת כחריגה ולא כקבוצה.
""")

with tab_t:
    show = V[["name", "status", "district", "population", "density", "total", "rate"] + ["n_" + c for c in CATS]].copy()
    show["cluster"] = show.index.map(lambda i: labels.get(A.loc[i, "key"]))
    show = show.sort_values("rate", ascending=False).rename(columns={"name": "רשות", "status": "מעמד", "district": "מחוז", "population": "אוכלוסייה", "density": "צפיפות",
                                                                     "total": "רשומות 2022–2024", "rate": "שיעור לכל 1,000 בשנה", "cluster": "אשכול"} | {"n_" + c: LAB[c] for c in CATS})
    ui.table(show, key="q2_table", height=520, column_config={"שיעור לכל 1,000 בשנה": st.column_config.NumberColumn(format="%.1f"), "צפיפות": st.column_config.NumberColumn(format="%.0f")})
    ui.note(f"צפיפות = אוכלוסייה ÷ שטח השיפוט (למ\"ס 2023), אותה הגדרה כמו בחלק 1. <b>ל-{len(no_d)} רשויות ביהודה ושומרון אין צפיפות:</b> "
            f"הלמ\"ס אינה מפרסמת להן שטח שיפוט ({', '.join(no_d['name'])}). הן נמצאות במפה, באשכולות ובטבלה.")

with st.expander("הערות: מה נבדק, מה שונה מהמקור ומה המגבלות"):
    un = meta["unassigned"]
    st.markdown(f"""
- **שיוך רשומות:** לפי סמל יישוב, ומועצות אזוריות לפי שם המועצה, כמו בחלק 1: {meta['authorities']} רשויות במקום 171 בהתאמת שמות. לא שויכו: {', '.join(f'{k} {v:,}' for k, v in un.items())}.
- **צפיפות:** הגדרה אחת לכל הרשויות (אוכלוסייה ÷ שטח שיפוט). במקור עורבבו שתי הגדרות.
- **נתונים חברתיים־כלכליים:** lamas_2023, אותו קובץ ואותן עמודות כמו בחלק 1 (במקור Lamas2022). האשכול החברתי־כלכלי הוא מדד 2021.
- **שלוש שנים:** 2022–2024 (הקוד המקורי טען רק שתיים אבל חילק בשלוש).
- **גרף הכינורות** (שיעור לפי קבוצת צפיפות) הוסר ב-8.12. הצפיפות מופיעה בטבלה, בפרופיל האשכולות ובחלונית של המפה.
- **אשכולות:** 3 כברירת מחדל; רשות חריגה מסומנת ואינה מוצגת כקבוצה. החריגות נשארות בחישוב.
""")

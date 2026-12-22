"""Research question 1: crime and the socio-economic characteristics of local authorities."""
import pandas as pd
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui
from crimeviz.charts import q1 as C, q2 as C2

CATS = [c["id"] for c in data.categories()]
LAB = data.category_labels()
SURVEY_VAR, SURVEY_LABEL = "safety", "תחושת ביטחון"
# the variable on the x axis of part ב: name in the selector, the axis, the words in the finding, how a range is written
XVARS = {"ses": {"name": "אשכול חברתי־כלכלי", "short": "האשכול"},
         "wage": {"name": "שכר ממוצע", "axis": "שכר ממוצע לשכיר, אלפי ₪", "subject": "השכר הממוצע", "short": "השכר",
                  "fmt": lambda lo, hi: f"{lo / 1000:.1f}–{hi / 1000:.1f}", "unit": " אלף ₪"},
         "unemp": {"name": "אבטלה", "axis": "% מקבלי דמי אבטלה, בני 20–67", "subject": "שיעור מקבלי דמי האבטלה", "short": "האבטלה",
                   "fmt": lambda lo, hi: f"{lo:.1f}–{hi:.1f}", "unit": "%"},
         "acad": {"name": "השכלה", "axis": "% בעלי תואר, בני 35–55", "subject": "שיעור בעלי התואר", "short": "ההשכלה",
                  "fmt": lambda lo, hi: f"{lo:.0f}–{hi:.0f}", "unit": "%"}}
SOCIO_LAB = {"ses": "אשכול חברתי־כלכלי", "wage": "שכר ממוצע", "unemp": "דמי אבטלה", "dependency": "יחס תלות", "acad": "בעלי תואר"}
LETTERS = "אבגדהו"

df_all = data.q1()
YEARS = sorted(df_all["year"].unique(), reverse=True)
DISTRICTS = sorted(df_all["district"].unique())
POPS = [0, 5000, 20000, 50000]
pop_words = lambda v: "כל הרשויות" if v == 0 else f"לפחות {v:,} תושבים"
ui.header("שאלה 1 · חברה וכלכלה", "פשיעה ומאפיינים חברתיים־כלכליים",
          "האם המצב החברתי־כלכלי של רשות קשור לשיעור הפשיעה המדווחת ולהרכבה, ומה הקשר לתחושת הביטחון של התושבים?")

# Each part has its own filter row with only the filters it uses (part א: the year; part ג: no year, as it counts
# 2022-2024). The tabs keep state, so only the open part runs; a value chosen in one part stays in the others.
ui.keep("q1_year", "q1_districts", "q1_minpop")
tab_a, tab_b, tab_c = st.tabs(["א · תחושת ביטחון ופשיעה", "ב · מצב כלכלי ופשיעה", "ג · הרכב העבירות והמצב החברתי־כלכלי"],
                              key="q1_part", on_change="rerun")


def year_rows(year, districts=None, min_pop=0):
    """The authorities of a year after the filters, with the line that says how many are shown."""
    Y = df_all[df_all["year"] == year]
    F = Y[Y["district"].isin(districts or DISTRICTS) & (Y["population"] >= min_pop)]
    ui.caption_at(st, f"רשויות בתצוגה: {len(F)} מתוך {len(Y)} ב-{year}.")
    if len(F) < 3:
        ui.warning("נשארו פחות משלוש רשויות. הרחיבו את המסננים.")
    return F


# ---------------------------------------------------------------- A: sense of safety
def band_cities(S, band, levels):
    """The chart that opens under the Sankey: the rate in every survey city, with the cities of the clicked band marked.
    A band of a character shows the rate of that character, and marks all the survey cities of the district."""
    x, c = band["district"], band["cat"]
    if c is None:
        what, col, cities = "שיעור הפשיעה", "offences", band["cities"]
        who = f"הערים ברמה ה{levels[band['level']]['label']} במחוז {x}"
    else:
        what, col, cities = f"שיעור העבירות בקטגוריה {LAB[c]}", "n_" + c, S.loc[S["district"] == x, "name"].tolist()
        who = f"הערים במחוז {x}"
    B = S.assign(shown=S[col] / S["population"] * 1000)
    ui.md_at(st, f"#### {what} בכל {len(B)} הערים בסקר")
    ui.md_at(st, f'{ui.chip(T.district_color(x))}{who}: <b>{", ".join(cities)}</b>', unsafe_allow_html=True)
    ui.chart(C.city_bars(B, "shown", cities, T.district_color(x), Mx.weighted_rate(B, col)), key="q1_band_cities")
    ui.unit("עמודה = עיר, מהשיעור הנמוך לגבוה. קו מקווקו = השיעור של כל הערים יחד (משוקלל לפי תושבים).")


def part_a():
    ui.section("האם בערים שבהן התושבים מרגישים פחות בטוחים יש יותר פשיעה מדווחת?")
    c1, _ = ui.filter_bar([1, 3])
    year = c1.selectbox("שנה", YEARS, key="q1_year")
    S = df_all[(df_all["year"] == year)].dropna(subset=[SURVEY_VAR])
    ui.caption_at(st, f"הסקר החברתי של הלמ״ס: {len(S)} ערים ב-{year}, הקטנה שבהן עם {int(S['population'].min()):,} תושבים, "
                      "ולכן אין כאן סינון לפי מחוז או גודל.")
    if len(S) < 6:
        ui.info(f"לסקר החברתי יש נתונים ל-{ui.count(len(S), 'עיר אחת', 'ערים')} בלבד. כדי לחלק לשלוש רמות צריך לפחות 6.")
    else:
        levels = Mx.level_rates(S, SURVEY_VAR, CATS)
        ui.finding(f"ברמה הנמוכה של תחושת הביטחון השיעור המשוקלל הוא <b>{levels[0]['rate_total']:.1f}</b> רשומות לכל 1,000 תושבים, "
                   f"ברמה הבינונית <b>{levels[1]['rate_total']:.1f}</b> וברמה הגבוהה <b>{levels[2]['rate_total']:.1f}</b> ({year}, {len(S)} ערים).")
        flows = Mx.sankey_flows(S, SURVEY_VAR, CATS, T.DISTRICT_ORDER)
        links = flows["links"]
        picked = f"q1_band_{year}"                      # per year: the bands of another year are other bands
        i = st.session_state.get(picked)
        band = links[i] if i is not None and i < len(links) else None
        lit = Mx.band_path(links, (band["level"], band["district"], band["cat"])) if band else None
        shares = Mx.district_shares(links, band["district"]) if band else None
        ui.caption_at(st, "לחיצה על פס מדגישה את כל המסלול שלו, מציגה ליד כל עבירה את האחוז שלה, ופותחת מתחת לתרשים גרף של הערים. לחיצה נוספת, או לחיצה על מקום ריק, מבטלת.")
        ui.chart(C.sankey(levels, flows, LAB, lit, shares), key="q1_sankey")
        ui.clicks("q1_sankey", picked, bands=True)
        ui.unit("גובה כל רמה = שיעור הפשיעה שלה: רשומות עבירה לכל 1,000 מתושביה, ולכן אפשר להשוות בין הרמות גם כשמספר התושבים בהן שונה. "
                "צבע = מחוז. עובי פס = כמה רשומות לכל 1,000 תושבי הרמה עוברות בו. גובה של מחוז או של קטגוריה מסכם כמה רמות, ואינו השיעור שלהם.")
        if band:
            ui.unit(f"האחוז ליד כל עבירה = החלק שלה מתוך כל העבירות במחוז {band['district']} (בערים שלו שבסקר). שבעת האחוזים מסתכמים ל-100%.")
            band_cities(S, band, levels)

# ---------------------------------------------------------------- B: economy
def part_b():
    ui.section("האם רשויות במצב כלכלי שונה נבדלות בשיעור הפשיעה ובהרכבה?")
    c1, c2, c3 = ui.filter_bar(3)
    year = c1.selectbox("שנה", YEARS, key="q1_year")
    sel_d = c2.multiselect("מחוז", DISTRICTS, key="q1_districts", placeholder="כל המחוזות")
    min_pop = c3.selectbox("גודל אוכלוסייה", POPS, key="q1_minpop", format_func=pop_words)
    F = year_rows(year, sel_d, min_pop)
    if len(F) < 3:
        return
    var = st.radio("המשתנה בציר האופקי", list(XVARS), format_func=lambda v: XVARS[v]["name"], horizontal=True, key="q1_xvar")
    X = XVARS[var]
    ref = data.q1_meta()["refyears"][str(year)][var]
    # the clicked group; another filter or variable makes other groups, so each combination keeps its own click
    picked_key = f"q1_col_{year}_{var}_{min_pop}_{'_'.join(str(DISTRICTS.index(d)) for d in sorted(sel_d))}"
    picked = st.session_state.get(picked_key)
    if var == "ses":
        comp = Mx.ses_composition(F, CATS)
        chart = C.ses_composition(comp, CATS, LAB, picked=picked, x_title=f"אשכול חברתי־כלכלי (1 = הנמוך ביותר), מדד {ref}")
        where = lambda r: f"באשכול <b>{int(r['ses'])}</b>"
    else:
        k = Mx.n_groups(len(F))
        G = F.reset_index(drop=True)
        G["grp"], ranges = Mx.equal_groups(G[var], k)
        comp = Mx.group_composition(G, "grp", CATS)
        rng = [X["fmt"](lo, hi) for lo, hi in ranges]
        if len(set(rng)) < len(rng):        # two narrow groups that read the same: number them, or the axis would merge them
            rng = [f"{i + 1}: {r}" for i, r in enumerate(rng)]
        chart = C.ses_composition(comp, CATS, LAB, picked=picked, x_title=f"{X['axis']} ({ref}), {k} קבוצות שוות בגודלן", ticks=rng,
                                  heads=[f"{X['name']}: {r}{X['unit']}" for r in rng])
        where = lambda r: f"בקבוצה שבה {X['subject']} <b>{rng[int(r['group'])]}{X['unit']}</b>"
    hi, lo = comp.loc[comp["rate"].idxmax()], comp.loc[comp["rate"].idxmin()]
    few = lambda r: f"; {ui.count(int(r['n']), 'רשות אחת', 'רשויות')} בלבד" if r["n"] < 5 else ""
    if len(comp) == 1:
        ui.finding(f"{where(hi)} השיעור המשוקלל הוא <b>{hi['rate']:.1f}</b> רשומות לכל 1,000 תושבים.")
    else:
        rho, p, n = Mx.spearman(F[var], F["rate"])
        words = Mx.correlation_words(rho) + ("" if abs(rho) < 0.1 else (" וחיובי" if rho > 0 else " ושלילי"))
        p_text = "p קטן מ-0.001" if p < 0.001 else T.stat(f"p = {p:.3f}")
        ui.finding(f"השיעור המשוקלל הגבוה ביותר {where(hi)} ({hi['rate']:.1f} רשומות לכל 1,000 תושבים{few(hi)}), "
                   f"והנמוך ביותר {where(lo)} ({lo['rate']:.1f}{few(lo)}). "
                   f"מתאם ספירמן בין {X['short']} לשיעור: <b>{T.stat(f'ρ = {rho:.2f}')}</b> ({words}; {p_text}), "
                   f"על {n} רשויות, כל אחת פעם אחת.")
    ui.caption_at(st, "לחיצה על נקודה מדגישה את העמודה שלה. לחיצה נוספת, או לחיצה על מקום ריק, מבטלת.")
    ui.chart(chart, key="q1_comp")
    ui.clicks("q1_comp", picked_key)
    ui.unit("למעלה: השיעור המשוקלל של כל קבוצה, עם טווח 95%, ומעליו מספר הרשויות. למטה: הרכב שבע הקטגוריות באחוזים."
            + ("" if var == "ses" else f" הקבוצות: הרשויות שבסינון, מסודרות לפי {X['subject']} ומחולקות ל-{len(comp)} קבוצות כמעט שוות בגודלן."))

# ---------------------------------------------------------------- C: composition clusters and socio-economic groups
def part_c():
    A, CL = data.q2(), data.q2_clusters()
    NAMES = dict(zip(A["key"], A["name"]))
    ui.section("האם רשויות עם הרכב עבירות דומה דומות גם במצב החברתי־כלכלי?")
    c1, c2, c3 = ui.filter_bar([3, 2, 3])
    K = ui.cluster_k(c1, "q1_k")
    min_pop = c2.selectbox("גודל אוכלוסייה", POPS, key="q1_minpop", format_func=pop_words)
    c3.multiselect("חיפוש רשות", sorted(A["name"]), key="q1_search", placeholder="הקלידו שם רשות")
    AV = A[A["population"] >= min_pop]
    ui.caption_at(st, f"רשויות בתצוגה: {len(AV)} מתוך {len(A)}. החלק הזה מחושב על רשומות 2022–2024 יחד, כמו המפות בשאלה 2. "
                  "גודל האוכלוסייה קובע אילו רשויות מוצגות בגרפים; האשכולות ומפת החום מחושבים על כל הרשויות.")
    KEYS, chosen, clear_selection = ui.linked("q1", ("q1_pca_c", "q1_pca_s"), "q1_search")
    chosen_keys = {k for k, n in NAMES.items() if n in chosen}

    info = CL["crime"]["by_k"][str(K)]
    labels = {k: int(v) for k, v in info["labels"].items()}
    outl = sorted(set(info["tiny"]) | set(info["far"]), key=lambda k: -info["robust_z"][k])
    sizes = pd.Series(labels).value_counts().to_dict()
    cl_names = {c: f"אשכול פשיעה {c} ({ui.count(sizes.get(c, 0), 'רשות אחת', 'רשויות')})" for c in sorted(sizes)}
    sinfo = CL["socio"]["by_k"][str(K)]
    slabels = {k: int(v) for k, v in sinfo["labels"].items()}
    ssizes = pd.Series(slabels).value_counts().to_dict()
    # letters and colours of their own, so they are not read as the crime clusters 1, 2, 3 or the CBS cluster (1-10)
    s_names = {c: f"קבוצה חברתית־כלכלית {LETTERS[c - 1]} ({ui.count(ssizes[c], 'רשות אחת', 'רשויות')})" for c in sorted(ssizes)}

    ui.md_at(st, "#### מה מאפיין כל אשכול פשיעה")
    prof, _ = Mx.cluster_profiles(A, labels, CATS, LAB, info)
    tbl = pd.DataFrame({"אשכול": prof["cluster"].map(lambda c: f"אשכול פשיעה {c}"), "רשויות": prof["n"], "מאפיין בולט": prof["traits"],
                        "נמוך במיוחד": prof["low"], "שיעור משוקלל": prof["weighted_rate"],
                        "חברי אשכול קטן": prof["members"].map(", ".join)})
    ui.table(tbl, key="q1_prof", decimals={"שיעור משוקלל": 1})
    ui.unit(f"אשכול פשיעה = קבוצה של רשויות שהחלק של כל קטגוריית עבירה מהרשומות שלהן דומה. {K} אשכולות; "
            f"ההפרדה ביניהם {Mx.separation_words(info['silhouette'])} (מקדם צללית {info['silhouette']:.2f}). "
            "\"פי\" = החלק באשכול ביחס לממוצע כל הרשויות. שיעור משוקלל = רשומות לכל 1,000 תושבים בשנה.")

    ui.md_at(st, "#### האשכולות בשני ממדים")
    if chosen:
        s1, s2 = st.columns([5, 1])
        view = set(AV["key"])
        ui.selection_line(s1, {NAMES[k] for k in chosen_keys}, "בשני הגרפים",
                          [("חסרים נתוני למ״ס, ולכן לא בגרף החברתי־כלכלי", [NAMES[k] for k in chosen_keys if k in view and k not in CL["socio"]["pca"]]),
                           ("לא מוצגות כרגע, כי מתחת לסף האוכלוסייה", [NAMES[k] for k in chosen_keys if k not in view])])
        s2.button("ניקוי הבחירה", on_click=clear_selection, key="q1_clear")
    else:
        ui.caption_at(st, "גרירת מלבן באחד הגרפים, או חיפוש רשות, מסמנת את הרשויות בשניהם.")
    in_view = lambda pts: {k: v for k, v in pts.items() if k in set(AV["key"])}
    cw = [Mx.pca_axis_words(CL["crime"]["pca_loadings"], CL["crime"]["features"], LAB, i) for i in (0, 1)]
    sw = [Mx.pca_axis_words(CL["socio"]["pca_loadings"], CL["socio"]["features"], SOCIO_LAB, i) for i in (0, 1)]
    p1, p2 = st.columns(2)
    with p1:
        ui.md_at(st, "**לפי הרכב העבירות**")
        ui.chart(C2.pca_scatter(in_view(CL["crime"]["pca"]), labels, NAMES, CL["crime"]["pca_var"], cw, cl_names, outliers=set(outl),
                                highlight=chosen_keys), key=KEYS["q1_pca_c"], select=True)
    with p2:
        ui.md_at(st, "**לפי המצב החברתי־כלכלי (הלמ״ס 2023)**")
        ui.chart(C2.pca_scatter(in_view(CL["socio"]["pca"]), slabels, NAMES, CL["socio"]["pca_var"], sw, s_names,
                                outliers=set(sinfo["tiny"]) | set(sinfo["far"]), color=T.socio_color, highlight=chosen_keys),
                 key=KEYS["q1_pca_s"], select=True)
    ui.unit(f"נקודה = רשות; טבעת = רשות חריגה; נקודות קרובות = רשויות דומות. אלה שתי חלוקות נפרדות של הרשויות, כל אחת ל-{K}: "
            "לפי הרכב העבירות (אשכולות פשיעה 1, 2, 3...) ולפי חמשת המשתנים של הלמ״ס (קבוצות א, ב, ג...), ולכן קבוצה א אינה אשכול 1, "
            "וגם לא האשכול החברתי־כלכלי של הלמ״ס (1–10) שבחלק ב. לצירים אין יחידות: כל ציר מסכם כמה משתנים, וכתוב עליו מה הוא מבדיל.")

    # Does the crime cluster go with the socio-economic group? On every authority that has both, whatever the filters.
    ui.md_at(st, "#### האם אשכול הפשיעה קשור למצב החברתי־כלכלי?")
    ct = Mx.crosstab(labels, slabels)
    p_text = "p קטן מ-0.001" if ct["p"] < 0.001 else T.stat(f"p = {ct['p']:.3f}")   # no "<": it would be mirrored in the Hebrew line
    v_text = T.stat(f"Cramér's V = {ct['cramers_v']:.2f}")
    ui.finding(f"עוצמת הקשר: <b>{v_text}</b> (קשר {Mx.strength_words(ct['cramers_v'])}; 0 = אין קשר, 1 = קשר מלא). "
               f"מבחן חי בריבוע: {p_text}, על {ct['n']} רשויות.")
    ui.chart(C2.crosstab_heatmap(ct, lambda c: LETTERS[int(c) - 1]), key="q1_heat")
    ui.unit(f"כל שורה היא אשכול פשיעה, וסכומה 100%: איזה חלק מהרשויות שלו נמצא בכל קבוצה חברתית־כלכלית. בסוגריים: מספר הרשויות. "
            f"החישוב על כל {ct['n']} הרשויות שיש להן את שני הסיווגים, בלי קשר לסינון. "
            "קשר כזה מתאר חפיפה בין שתי החלוקות, ואינו מוכיח שהמצב הכלכלי גורם להרכב הפשיעה.")
    missing = sorted(NAMES[k] for k in labels if k not in slabels)
    min_exp = "פחות מ-0.1" if ct["min_expected"] < 0.1 else f"{ct['min_expected']:.1f}"
    notes = ([f"חסרים נתוני למ״ס, ולכן לא בטבלה הזו: {', '.join(missing)}."] if missing else []) + \
            ([f"בחלק מהמשבצות הספירה הצפויה קטנה מ-5 (הקטנה: {min_exp}), ולכן ערך p הוא קירוב בלבד."] if ct["min_expected"] < 5 else [])
    if notes:
        ui.note(" ".join(notes))


for tab, part in ((tab_a, part_a), (tab_b, part_b), (tab_c, part_c)):
    if tab.open:
        with tab:
            part()

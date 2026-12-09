"""Research question 3 — crime over time (quarterly patterns, 7 October, long-term trends)."""
import math

import streamlit as st

from crimeviz import data, q3_metrics as M, theme as T, ui
from crimeviz.charts import q3 as C

D = data.q3()
CATS = data.categories()
LAB = data.category_labels()
P = D.periods
YEARS = D.complete_years()
EX = D.payload["meta"].get("excluded", {})

ui.header("שאלה 3 · לאורך זמן", "פשיעה לאורך זמן",
          "האם יש לפשיעה דפוס רבעוני שחוזר, מה השתנה סביב 7 באוקטובר, ואילו סוגי עבירה עלו או ירדו בהתמדה ב-2021–2025?")
st.caption("יחידת הספירה: **תיק** (מזהה תיק ייחודי). לסוג עבירה בודד זה גם מספר הרשומות; לאופי עבירה ולסך הכול, תיק עם כמה עבירות נספר פעם אחת. "
           "שאלות 1 ו-2 סופרות רשומות עבירה, ולכן המספרים אינם ניתנים להשוואה ישירה. שגיאות הזנה וסעיפי הגדרה הוצאו, כמו בשאר הפרויקט "
           f"({sum(v['cases'] for v in EX.values()):,} תיקים ב-2021–2025). " + ", ".join(p["label"] for p in P if p["provisional"]) + " ארעי.")


@st.cache_data(show_spinner="מחשב את מבחן הפרמוטציה…")
def section_a(years):
    ents = M.visible_types(D)
    prof = M.profile(D, ents, "season", list(years))
    A = M.agreement(prof)
    rec = M.recurrence(D, ents, list(years))
    profc = M.profile(D, M.category_entities(D), "season", list(years))
    return prof, A, rec, profc, M.quarter_flags(profc)


@st.cache_data(show_spinner=False)
def section_b():
    ev = next(e for e in M.EVENTS if e.get("focus"))
    series = [{"id": "cases", "label": "כלל התיקים", "v": D.category_series("cases")}] + \
             [{"id": c["id"], "label": c["label"], "v": D.category_series(c["id"]), "desc": c["desc"]} for c in CATS]
    for s in series:
        s["w"] = M.event_window(D, s["v"], ev)
    tot_at = next(p for p in series[0]["w"]["pts"] if p["k"] == 0)
    e = D.pindex[ev["period"]]
    rows = []
    for t in M.visible_types(D):
        w = M.event_window(D, t.records, ev)
        if not w:
            continue
        at = next(p for p in w["pts"] if p["k"] == 0)
        share = 100 * at["actual"] / tot_at["actual"] if tot_at["actual"] else None
        exp_share = 100 * at["expected"] / tot_at["expected"] if at["expected"] is not None and tot_at["expected"] else None
        none = D.type_in_district(t.code, "none")[e]
        rows.append({"id": t.id, "label": t.label, "cat": t.category, "w": w, "at": at, "share": share, "expShare": exp_share,
                     "pp": share - exp_share if share is not None and exp_share is not None else None, "none": none})
    return ev, series, rows


tab_a, tab_b, tab_c = st.tabs(["א · דפוסים רבעוניים", "ב · 7 באוקטובר", "ג · מגמות לאורך השנים"])

# ---------------------------------------------------------------- A
with tab_a:
    ui.section("האם אותו רבעון חוזר על עצמו?", "האם לכל רבעון יש הרכב עבירות אופייני שחוזר בכל השנים, ומה מבדיל בין הרבעונים?")
    a1, a2 = st.columns([3, 2])
    years = a1.multiselect("שנים בהשוואה (לפחות 3)", YEARS, default=YEARS, key="q3_years", placeholder="בחרו לפחות 3 שנים")
    if len(years) < 3:
        st.warning("צריך לפחות שלוש שנים; מוצגות כל השנים.")
        years = YEARS
    years = tuple(sorted(years))
    view = a2.radio("מה להציג במפה", ["אותו רבעון", "כל הזוגות"], horizontal=True, key="q3_view")
    prof, A, rec, profc, F = section_a(years)
    LEVEL = {"yes": "חוזר", "partial": "חוזר חלקית", "no": "לא חוזר"}
    groups = {lv: [f"Q{r['q']}" for r in rec if r["level"] == lv] for lv in LEVEL}
    parts = []
    if groups["yes"]:
        parts.append("הרכב העבירות חוזר משנה לשנה ב-" + " ו-".join(groups["yes"]))
    if groups["partial"]:
        parts.append("חוזר חלקית ב-" + " ו-".join(groups["partial"]))
    if groups["no"]:
        parts.append(("ולא ב-" if parts else "אף רבעון לא חוזר מעבר למקרה: ") + " ו-".join(groups["no"]))
    ui.finding(", ".join(parts) + f" ({years[0]}–{years[-1]}" + (f", בלי {', '.join(str(y) for y in YEARS if y not in years)}" if len(years) < len(YEARS) else "") + ").")

    pp = prof["pp"]
    labels_pp = [f"Q{p['q']} {p['year']}" for p in pp]
    kof = {(p["year"], p["q"]): k for k, p in enumerate(pp)}
    vt = " · ".join(f"Q{r['q']}: ממוצע {r['obs'] * 100:.0f}%, 95% מהערבובים {r['lo'] * 100:.0f}–{r['hi'] * 100:.0f}%, p={r['p']:.3f}" for r in rec)
    perm_note = (f"<b>מבחן פרמוטציה</b> ({M.STATS['permutations']:,} ערבובים של תוויות הרבעונים בתוך כל שנה): {vt}. \"חוזר\" = גבוה מ-95% מהערבובים, גם כשמוציאים כל שנה בנפרד. "
                 f"{len(years)} שנים מספיקות לתיאור דפוס חוזר, לא להוכחת עונתיות.")
    STEPS = ("1. **מדד רבעוני לכל סוג עבירה:** החלק שלו מכלל רשומות העבירה ברבעון, ביחס לחלק הרגיל שלו באותה שנה (חציון ארבעת הרבעונים, אחרי הורדת השינוי בין השנים).\n"
             "2. **מעל, מתחת או קרוב לרגיל:** מספר תיקים משתנה במקרה בערך ב-1/√n, ולכן סטייה בתוך הטווח הזה לא נספרת.\n"
             "3. **התאמת כיוון:** מבין הסוגים שזזו בבירור בשני הרבעונים, איזה חלק זז לאותו צד. המשקל של סוג הוא שורש מספר התיקים שלו.\n"
             "4. **חוזר או לא:** ההתאמה הממוצעת בין אותו רבעון בכל זוגות השנים, מול ערבובים אקראיים.")
    FORMULA = "agreement = Σ w·[same side] / Σ w   (types beyond ±1/√n in both quarters, w = √n)"
    if view == "אותו רבעון":
        # the pair to explain is chosen only here, and always among the cells drawn: one quarter, two different years.
        # A choice that no longer exists (a year taken out of the comparison) is dropped before the widgets are drawn;
        # in the all-pairs view these widgets are not drawn, so Streamlit forgets them and the default comes back.
        ys = list(years)
        for key, opts in (("q3_pq", [1, 2, 3, 4]), ("q3_py1", ys)):
            if key in st.session_state and st.session_state[key] not in opts:
                del st.session_state[key]
        b0, b1, b2 = st.columns(3)
        pq = b0.selectbox("זוג להסבר: רבעון", [1, 2, 3, 4], format_func=lambda q: f"Q{q}", key="q3_pq")
        y1 = b1.selectbox("שנה א", ys, index=0, key="q3_py1")
        ys2 = [y for y in ys if y != y1]
        if "q3_py2" in st.session_state and st.session_state["q3_py2"] not in ys2:
            del st.session_state["q3_py2"]
        y2 = b2.selectbox("שנה ב", ys2, index=len(ys2) - 1, key="q3_py2")
        pa, pb = kof[(y1, pq)], kof[(y2, pq)]
        ui.unit("כל משבצת משווה את הרכב העבירות בשני רבעונים: איזה חלק מהעבירות זז לאותו כיוון בשניהם. 50% = כמו הטלת מטבע; ירוק: דומים, כתום: שונים. מסגרת: הזוג שנבחר להסבר.")
        # one chart per quarter in four columns: side by side on a wide screen, one under another on a phone;
        # the first column is on the right (right-to-left page), so Q1 is on the right as before
        for b, col in enumerate(st.columns(4)):
            with col:
                ui.chart(C.block_matrix(pp, A, rec[b], b, hot=(pp[pa]["i"], pp[pb]["i"])), key=f"q3_block_{b + 1}")
        ui.color_key("התאמת כיוון", T.diverging_scale(), ["0%", "25%", "50%", "75%", "100%"])
        ui.note(perm_note)
        with st.expander("איך מחושב הדמיון? (עם הזוג שנבחר כדוגמה)"):
            st.markdown(STEPS)
            st.code(FORMULA, language=None)
            rows = M.pair_agree(prof, pa, pb)
            STATE = {"same": "אותו כיוון", "diff": "כיוון הפוך", "skip": "לא נספר (קרוב לרגיל)"}
            st.markdown(f"**{labels_pp[pa]} מול {labels_pp[pb]} = {A[pa][pb] * 100:.0f}%**; נספרו {sum(r['state'] != 'skip' for r in rows)} מתוך {len(rows)} סוגים. עשרת הסוגים הגדולים:")
            ui.table([{"סוג עבירה": r["e"].label, labels_pp[pa]: C.change_text(r["ra"]), labels_pp[pb]: C.change_text(r["rb"]), "אזור הרעש": f"±{r['zone'] * 100:.0f}%",
                       "נספר כ": STATE[r["state"]]} for r in rows[:10]], key="q3_pair")
    else:
        # every pair: no pair is picked; the explanation describes the whole matrix by kind of pair
        kinds = M.pair_kinds(prof, A)
        ui.unit("כל משבצת היא זוג רבעונים: איזה חלק מהעבירות זז לאותו כיוון בשניהם. 50% = כמו הטלת מטבע; ירוק: דומים, כתום: שונים. "
                "הסדר: לפי רבעון ואז שנה, ולכן כל ריבוע לאורך האלכסון (בין הקווים) הוא אותו רבעון בשנים השונות. מעבר עם העכבר על משבצת מציג את הזוג.")
        ui.chart(C.full_matrix(pp, A), key="q3_full")
        sq, df, sy = kinds["same_quarter"], kinds["different"], kinds["same_year"]
        cmp = "דומה יותר" if sq["mean"] > df["mean"] + 0.02 else ("דומה פחות" if sq["mean"] < df["mean"] - 0.02 else "דומה באותה מידה")
        ui.finding(f"בממוצע, אותו רבעון בשנים שונות {cmp} (<b>{sq['mean'] * 100:.0f}%</b>, {sq['n']} זוגות) מרבעונים שונים בשנים שונות "
                   f"(<b>{df['mean'] * 100:.0f}%</b>, {df['n']} זוגות). ההכרעה לכל רבעון בנפרד היא במבחן שמתחת.")
        ui.note(f"רבעונים שונים באותה שנה נראים שונים ({sy['below_half']} מתוך {sy['n']} הזוגות מתחת ל-50%, ממוצע {sy['mean'] * 100:.0f}%), וזה לא ממצא: כל רבעון מושווה לרגיל של אותה שנה, "
                "ולכן אם רבעון אחד מעל הרגיל, אחר באותה שנה חייב להיות מתחתיו. הם לא נכנסים להשוואה ולמבחן. " + perm_note)
        with st.expander("איך מחושב הדמיון?"):
            st.markdown(STEPS)
            st.code(FORMULA, language=None)
            ui.table([{"סוג הזוג": lab, "זוגות": k["n"], "התאמה ממוצעת": f"{k['mean'] * 100:.0f}%", "חציון": f"{k['median'] * 100:.0f}%",
                       "טווח": T.ltr(f"{k['min'] * 100:.0f}%–{k['max'] * 100:.0f}%")}
                      for lab, k in (("אותו רבעון, שנים שונות", sq), ("רבעונים שונים, שנים שונות", df), ("רבעונים שונים, אותה שנה", sy))], key="q3_kinds")
            st.markdown("להסבר של זוג מסוים, עם טבלת הסוגים שנספרו, בחרו \"אותו רבעון\" למעלה.")

    st.markdown("#### מה מאפיין כל רבעון?")
    ui.unit("לכל אופי עבירה: כמה החלק שלו מכלל העבירות ברבעון גבוה או נמוך מהרגיל של אותה שנה. נקודה לכל שנה, והפס הוא החציון: "
            "אדום = מעל הרגיל, כחול = מתחת; פס מלא ושם מודגש = כל השנים באותו צד (דפוס קבוע). חץ בקצה = ערך מחוץ לציר.")
    hl = st.radio("מה להדגיש", ["flags"] + list(years), format_func=lambda v: "חריגים ושבירות" if v == "flags" else str(v), horizontal=True, key="q3_hl")
    prov = {p["i"] for p in P if p["provisional"]}
    lo_r, hi_r = C.quarter_range(profc)
    # two by two (9.12): four in a row left a strip of about 150px, and the differences hugged the centre line.
    # Q1 and Q2 on top, Q3 and Q4 below; the first column is on the right (right-to-left page). On a phone they stack.
    for pair in ((0, 1), (2, 3)):
        for b, col in zip(pair, st.columns(2)):
            qq = M.QUARTERS[b]
            with col:
                with st.container(border=True):
                    st.markdown(f'<div class="cv-qp-head"><b>{qq["label"]}</b><span>{qq["months"]}</span></div>', unsafe_allow_html=True)
                    ui.chart(C.quarter_panel(F, profc, list(years), b, lo_r, hi_r, hl, prov, strip_px=420), key=f"q3_panel_{b + 1}")
    ring = lambda c, style: f'<span class="cv-dot" style="background:{c};box-shadow:{style}"></span>'
    bar = lambda c: f'<span class="cv-bar" style="background:{c}"></span>'
    items = []
    if hl == "flags":
        items += [(ring(T.year_color(years[0], list(years)), f"0 0 0 1.8px {T.INK}"), "חריג"),
                  (ring(T.year_color(years[0], list(years)), f"0 0 0 1.5px {T.SURFACE}, 0 0 0 2.8px {T.INK}"), "שבירת דפוס")]
    items += [(ui.chip(T.year_color(y, list(years))), str(y)) for y in (list(years) if hl == "flags" else [hl])]
    items += [(f'<span class="cv-dot small" style="background:{T.MUTED}"></span>', "שאר השנים"),
              (bar(T.UP) + bar(T.DOWN), "חציון מעל / מתחת לרגיל (מלא: דפוס קבוע)")]
    if any(p["provisional"] and p["year"] in years for p in P):
        items.append((f'<span class="cv-dot" style="background:{T.SURFACE};box-shadow:0 0 0 1.6px {T.INK2}"></span>', "רבעון ארעי"))
    ui.legend(items)
    ui.note(f"חריג: מרחק מהחציון של שאר השנים בין 5% הגדולים בגרף (מעל {F['unusualAt'] * 100:.0f}%). שבירה: שאר השנים באותו צד, והשנה הזו בצד השני או קרובה לרגיל (עד {F['noise'] * 100:.0f}%). "
            f"הציר משותף לארבעת הרבעונים ({C.change_text(lo_r)} עד {C.change_text(hi_r)}), כדי שאפשר יהיה להשוות ביניהם, ומכסה {C.COVER * 100:.0f}% מהערכים; "
            "ערך רחוק יותר מוצג כחץ בקצה, והערך המדויק מופיע בחלונית.")

# ---------------------------------------------------------------- B
with tab_b:
    ev, series, rows = section_b()
    e = D.pindex[ev["period"]]
    pe, pa_ = P[e], P[e - 1]
    ui.section(f"{ev['label']}: מה השתנה בפשיעה?", "אילו עבירות עלו ואילו ירדו, והאם השינוי נמשך?")
    tot = series[0]["w"]
    ups = sorted([s for s in series[1:] if s["w"]["cls"] == "above"], key=lambda s: -s["w"]["shock"])
    downs = sorted([s for s in series[1:] if s["w"]["cls"] == "below"], key=lambda s: s["w"]["shock"])
    lst = lambda arr: ", ".join(f"<b>{s['label']}</b> ({C.change_text(s['w']['shock'])})" for s in arr)
    ui.finding(f"<b>כלל התיקים:</b> {C.change_text(tot['shock'])} מהצפוי" + (f", והירידה נמשכה עוד {tot['nAfter']} רבעונים." if tot["nAfter"] >= 2 and tot["persist"] < 0.95 else ".") +
               "<br>" + (f"מעל הטווח הרגיל: {lst(ups)}. " if ups else "") + (f"מתחת: {lst(downs)}." if downs else "") + ("" if ups or downs else "כל אופי העבירה נשארו בטווח הרגיל."))
    st.caption(f"הנתונים רבעוניים, ולכן נבדק כל {pe['label']} ({M.QUARTERS[pe['q'] - 1]['months']}). \"צפוי\" = {pa_['label']}, מותאם לשינוי העונתי הרגיל. "
               "זה תיאור של מה שקרה סביב האירוע, לא הוכחה שהוא גרם לו.")
    c1, c2 = st.columns([1, 3])
    level = c1.radio("כל בועה היא", ["סוג עבירה", "אופי עבירה"], horizontal=True, key="q3_level")
    shown = c2.multiselect("אילו קטגוריות להציג (ריק = הכול)", [c["id"] for c in CATS], format_func=LAB.get, key="q3_cats", placeholder="כל הקטגוריות")
    is_shown = lambda cid: not shown or cid in shown
    after = P[e + 1:e + 1 + tot["nAfter"]]
    after_label = (after[0]["label"] + ("–" + after[-1]["label"] if len(after) > 1 else "")) if after else "הרבעונים שאחרי"

    def tip(label, catlab, w, extra=""):
        q = next(p for p in w["pts"] if p["k"] == 0)
        rng = f"{C.change_text(q['lo'])} … {C.change_text(q['hi'])}" if q["lo"] is not None else "—"
        return (f"<b>{label}</b>" + (f" · {catlab}" if catlab else "") + f"<br>{pa_['label']}: {w['base']:,} · {pe['label']} בפועל: {q['actual']:,}"
                f"<br>ביחס לצפוי: <b>{C.change_text(w['shock'])}</b> (טווח רגיל {rng})<br>אחר כך, ביחס לצפוי: <b>{C.change_text(w['persist'])}</b>" + extra)
    if level == "סוג עבירה":
        valid = [r for r in rows if r["w"]["shock"] is not None and r["w"]["persist"] is not None]
        items = [{"id": r["id"], "label": r["label"], "x": r["w"]["shock"], "y": r["w"]["persist"], "size": r["w"]["base"], "cat": r["cat"],
                  "faint": r["w"]["cls"] == "within", "hollow": r["w"]["small"],
                  "tip": tip(r["label"], LAB.get(r["cat"], "אחר"), r["w"],
                             (f"<br>חלק מכלל התיקים: {r['expShare']:.2f}% → {r['share']:.2f}% ({T.ltr('%+.2f' % r['pp'])} נק׳)" if r["share"] is not None else "") +
                             (f"<br>{r['none']:,} מהתיקים נרשמו בלי מחוז משטרה" if r["none"] else ""))} for r in valid]
        frame = [(d["x"], d["y"]) for d in items]
        max_size = max(r["w"]["base"] for r in rows)
    else:
        valid = [s for s in series[1:] if s["w"]["persist"] is not None]
        items = [{"id": s["id"], "label": s["label"], "x": s["w"]["shock"], "y": s["w"]["persist"], "size": s["w"]["base"], "cat": s["id"],
                  "faint": s["w"]["cls"] == "within", "hollow": False, "tip": tip(s["label"], None, s["w"])} for s in valid]
        frame = [(d["x"], d["y"]) for d in items]
        max_size = max(s["w"]["base"] for s in series[1:])
    items_shown = [d for d in items if is_shown(d["cat"])]
    ui.unit(f"ימינה: עלה ב-{pe['label']} ביחס לצפוי. למעלה: נשאר מעל הצפוי בממוצע של {after_label}. גודל: מספר התיקים ב-{pa_['label']}. "
            f"בועה חיוורת: השינוי בתוך הטווח הרגיל. בועה חלולה: מעט תיקים. לחיצה על קטגוריה במקרא מסתירה אותה.")
    ui.chart(C.bubbles(items_shown, frame, ["עלה ונשאר גבוה", "עלה, ואחר כך מתחת לצפוי", "ירד ונשאר נמוך", "ירד, ואחר כך מעל הצפוי"],
                       f"ב-{pe['label']}, ביחס לצפוי", f"אחר כך ({after_label}), ביחס לצפוי", LAB, max_size, n_labels=14 if shown else 9), key="q3_bubbles")
    qc = lambda fx, fy: sum(1 for d in items_shown if not d["faint"] and fx(d["x"]) and fy(d["y"]))
    st.caption(f"מחוץ לטווח הרגיל: {qc(lambda v: v > 1, lambda v: v > 1)} עלו ונשארו גבוהים, {qc(lambda v: v < 1, lambda v: v < 1)} ירדו ונשארו נמוכים, "
               f"{qc(lambda v: v > 1, lambda v: v <= 1) + qc(lambda v: v < 1, lambda v: v >= 1)} התהפכו אחר כך.")
    with st.expander("איך מחושבים הצפוי, הטווח הרגיל וה\"אחר כך\"?"):
        sel = next((s for s in series if shown and len(shown) == 1 and s["id"] == shown[0]), series[0])
        sf = M.season_factors(D, sel["v"], {e})
        at = next(p for p in sel["w"]["pts"] if p["k"] == 0)
        banned = ", ".join(P[i]["label"] for i in sorted(M.banned_periods(D)))
        st.markdown(f"**צפוי:** מספר התיקים ב-{pa_['label']}, כפול השינוי העונתי הרגיל של אותה סדרה מ-Q{pa_['q']} ל-Q{pe['q']}.")
        st.code(f"expected(Q{pe['q']} {pe['year']}) = n(Q{pa_['q']} {pa_['year']}) × S(Q{pe['q']}) / S(Q{pa_['q']})", language=None)
        st.markdown(f"S הוא הפקטור העונתי של הסדרה: בכל שנה מלאה כל רבעון ביחס לחציון השנה (אחרי הורדת השינוי בין השנים), ואז החציון על פני השנים. {pe['label']} עצמו לא משתתף.\n\n"
                    f"**דוגמה, {sel['label']}:** {sel['v'][e - 1]:,} × {sf[pe['q'] - 1]:.3f} / {sf[pa_['q'] - 1]:.3f} = {at['expected']:,.0f} צפויים; בפועל {at['actual']:,}, כלומר {C.change_text(sel['w']['shock'])}.\n\n"
                    f"**טווח רגיל:** אותה תחזית על זוגות רבעונים רגילים באותה שנה ובאותו מרחק. לא נכללים רבעוני אירועים ורבעון ארעי: {banned}.\n\n"
                    "**אחר כך:** הממוצע הגאומטרי של עד שלושת הרבעונים שאחרי, כל אחד ביחס לצפוי; נעצר לפני האירוע הבא.\n\n"
                    "**שינוי בהרכב (בחלונית):** חלק בפועל פחות חלק צפוי, בנקודות אחוז. זה מדד אחר מהשינוי בכמות.")

# ---------------------------------------------------------------- C
with tab_c:
    ups, downs, tr = M.steady_trends(D)
    firm = [p for p in P if not p["provisional"]]
    ui.section("מה עלה ומה ירד לאורך השנים?", "אילו סוגי עבירה גדלו או קטנו בהתמדה לאורך כל התקופה, בלי קשר לעונה או לאירוע מסוים?")
    ui.finding(f"ב-{firm[0]['year']}–{firm[-1]['year']}, {len(downs)} סוגי עבירה ירדו בהתמדה ו-{len(ups)} עלו."
               + (f" הירידה החדה ביותר: <b>{downs[0].label}</b> ({C.change_text(tr[downs[0].id]['change'])})." if downs else "")
               + (f" העלייה החדה ביותר: <b>{ups[0].label}</b> ({C.change_text(tr[ups[0].id]['change'])})." if ups else ""))
    ui.unit(f"סוגים עם מגמה יציבה (R² ≥ {M.TRENDS['minR2']}) ושינוי של לפחות {M.TRENDS['minYearly'] * 100:.0f}% בשנה. המספר: ארבעת הרבעונים האחרונים מול ארבעת הראשונים "
            "(אדום: עלייה, כחול: ירידה). קו רציף: מספר התיקים (100 = הממוצע של הסוג); מקווקו: קו המגמה; נקודה חלולה: רבעון שלא נכלל בחישוב; "
            "רצועה בהירה: רבעון של אירוע (" + ", ".join(e["label"] for e in M.EVENTS) + "). הציר האנכי מתחיל ב-0 בכל כרטיס.")
    banned = M.banned_periods(D)
    events = {D.pindex[e["period"]]: f"{e['label']} ({e['when']})" for e in M.EVENTS if e["period"] in D.pindex}
    PER_ROW = 2   # 9.12: two wide cards in a row, so each reads as a time series (four in a row were crowded)
    for title, lst_ in (("עלו", ups), ("ירדו", downs)):
        st.markdown(f"**{title}** <span style='color:{T.INK3}'>({len(lst_)} סוגים עומדים בתנאי" +
                    (f", מוצגים {M.TRENDS['perSide']} החדים" if len(lst_) > M.TRENDS["perSide"] else "") + ")</span>", unsafe_allow_html=True)
        if not lst_:
            st.caption("אין סוג עבירה שעומד בתנאי.")
            continue
        shown = lst_[:M.TRENDS["perSide"]]
        for r0 in range(0, len(shown), PER_ROW):
            for col, ent in zip(st.columns(PER_ROW), shown[r0:r0 + PER_ROW]):
                t = tr[ent.id]
                m = sum(ent.records[p["i"]] for p in firm) / len(firm)
                with col, st.container(border=True):
                    st.markdown(f'<div class="cv-tm-head"><b title="{ent.label}">{ent.label}</b>'
                                f'<span class="cv-tm-num" style="color:{T.UP if t["change"] >= 1 else T.DOWN}">{C.change_text(t["change"])}</span></div>'
                                f'<div class="cv-tm-sub">{LAB.get(ent.category, "אחר")} · {T.ltr("%+.0f%%" % (t["yearly"] * 100))} בשנה</div>', unsafe_allow_html=True)
                    ui.chart(C.trend_panel(ent.label, P, [100 * v / m for v in ent.records], [100 * v / m for v in t["fit"]], banned, ent.records, t["fit"],
                                           color=T.CATEGORY.get(ent.category, T.CATEGORY["other"]), events=events), key=f"q3_tr_{ent.id}")
    st.caption("מגמה ברישום יכולה לשקף שינוי באכיפה, בדיווח או בסיווג, ולא רק שינוי בהתנהגות. רצח (301) לא מוצג: הקו שלו נשלט על ידי רבעון חריג אחד.")
    with st.expander("איך נבחרו המגמות?"):
        n_used = sum(1 for p in P if p["i"] not in banned)
        excl = [next((t.label for t in D.types() if t.code == c), c) + f" ({c})" for c in M.TRENDS.get("exclude", [])]
        st.markdown(f"1. **קו מגמה:** קו ישר על לוג מספר התיקים לפי הזמן, על {n_used} רבעונים רגילים (בלי רבעוני האירועים ובלי הרבעון הארעי). השינוי בשנה = שיפוע הקו.\n"
                    f"2. **מגמה יציבה:** הקו מסביר לפחות {M.TRENDS['minR2'] * 100:.0f}% מהתנודות (R²), והשינוי לפחות {M.TRENDS['minYearly'] * 100:.0f}% בשנה. "
                    f"נבדקו סוגים עם לפחות {M.TRENDS['minMedian']} תיקים ברבעון טיפוסי.\n"
                    "3. **המספר בכותרת:** ארבעת הרבעונים האחרונים מול ארבעת הראשונים, כך שהעונות מתקזזות.\n"
                    + (f"4. **לא מוצגים:** {', '.join(excl)}: הקו נשלט על ידי רבעון חריג אחד ולא מראה מגמה ברורה בגרף." if excl else ""))

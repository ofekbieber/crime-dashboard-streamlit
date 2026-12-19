"""Research question 3: crime over time (quarterly patterns, 7 October, long-term trends)."""
import streamlit as st

from crimeviz import data, q3_metrics as M, theme as T, ui
from crimeviz.charts import q3 as C

D = data.q3()
CATS = data.categories()
LAB = data.category_labels()
P = D.periods
YEARS = tuple(D.complete_years())

ui.header("שאלה 3 · לאורך זמן", "פשיעה לאורך זמן",
          "האם יש לפשיעה דפוס רבעוני שחוזר, מה השתנה סביב 7 באוקטובר, ואילו סוגי עבירה עלו או ירדו בהתמדה?")


@st.cache_data(show_spinner=False)
def section_a(years):
    prof = M.profile(D, M.visible_types(D), list(years))
    A = M.agreement(prof)
    profc = M.profile(D, M.category_entities(D), list(years))
    return prof, A, M.quarter_means(prof, A), M.pair_kinds(prof, A), profc, M.quarter_flags(profc)


@st.cache_data(show_spinner=False)
def section_b():
    ev = next(e for e in M.EVENTS if e.get("focus"))
    series = [{"id": "cases", "label": "כלל התיקים", "v": D.category_series("cases")}] + \
             [{"id": c["id"], "label": c["label"], "v": D.category_series(c["id"])} for c in CATS]
    for s in series:
        s["w"] = M.event_window(D, s["v"], ev)
    rows = []
    for t in M.visible_types(D):
        w = M.event_window(D, t.records, ev)
        if w and w["shock"] is not None and w["persist"] is not None:
            rows.append({"id": t.id, "label": t.label, "cat": t.category, "w": w})
    return ev, series, rows


tab_a, tab_b, tab_c = st.tabs(["א · דפוסים רבעוניים", "ב · 7 באוקטובר", "ג · מגמות לאורך השנים"])

# ---------------------------------------------------------------- A: does the same quarter repeat?
with tab_a:
    ui.section("האם לכל רבעון יש הרכב עבירות שחוזר בכל השנים?")
    prof, A, means, kinds, profc, F = section_a(YEARS)
    view = st.radio("מה להציג", ["כל רבעון בנפרד", "כל הזוגות יחד"], horizontal=True, key="q3_view")
    pp = prof["pp"]
    if view == "כל רבעון בנפרד":
        hi_b = max(range(4), key=lambda b: means[b])
        lo_b = min(range(4), key=lambda b: means[b])
        ui.finding(f"הדמיון בין השנים הגבוה ביותר ב-<b>Q{hi_b + 1}</b>: בממוצע {means[hi_b] * 100:.0f}% מסוגי העבירה זזים לאותו כיוון; "
                   f"הנמוך ביותר ב-<b>Q{lo_b + 1}</b>, {means[lo_b] * 100:.0f}% (50% = מקרי).")
        # one chart per quarter: side by side on a wide screen, one under another on a phone; Q1 on the right
        for b, col in enumerate(st.columns(4)):
            with col:
                ui.chart(C.block_matrix(pp, A, means[b], b), key=f"q3_block_{b + 1}")
        ui.color_key("התאמת כיוון", T.diverging_scale(), ["0%", "25%", "50%", "75%", "100%"])
        ui.unit("כל משבצת משווה רבעון אחד בשתי שנים: איזה חלק מסוגי העבירה זז לאותו כיוון בשתיהן. אדום = דומים, כחול = שונים.")
    else:
        sq, df, sy = kinds["same_quarter"], kinds["different"], kinds["same_year"]
        ui.finding(f"אותו רבעון בשנים שונות: בממוצע <b>{sq['mean'] * 100:.0f}%</b> מסוגי העבירה זזים לאותו כיוון ({sq['n']} זוגות). "
                   f"רבעונים שונים בשנים שונות: <b>{df['mean'] * 100:.0f}%</b> ({df['n']} זוגות). 50% = מקרי.")
        ui.chart(C.full_matrix(pp, A), key="q3_full")
        ui.color_key("התאמת כיוון", T.diverging_scale(), ["0%", "25%", "50%", "75%", "100%"])
        ui.unit("כל משבצת היא זוג רבעונים: איזה חלק מסוגי העבירה זז לאותו כיוון בשניהם. אדום = דומים, כחול = שונים. "
                "הקווים מפרידים בין הרבעונים, ולכן כל ריבוע לאורך האלכסון הוא אותו רבעון בשנים השונות.")
        ui.note(f"רבעונים שונים באותה שנה יוצאים שונים (ממוצע {sy['mean'] * 100:.0f}%) מעצם החישוב: כל רבעון מושווה לרגיל של אותה שנה, "
                "ולכן אם רבעון אחד מעליו, אחר חייב להיות מתחתיו. הזוגות האלה לא נכנסים לממוצעים שלמעלה.")

    ui.md_at(st, "#### מה מאפיין כל רבעון?")
    prov = {p["i"] for p in P if p["provisional"]}
    lo_r, hi_r = C.quarter_range(profc)
    # two by two: Q1 and Q2 on top, Q3 and Q4 below; stacked on a phone
    for pair in ((0, 1), (2, 3)):
        for b, col in zip(pair, st.columns(2)):
            qq = M.QUARTERS[b]
            with col, st.container(border=True):
                ui.md_at(st, f'<div class="cv-qp-head"><b>{qq["label"]}</b><span>{qq["months"]}</span></div>', unsafe_allow_html=True)
                ui.chart(C.quarter_panel(F, profc, list(YEARS), b, lo_r, hi_r, prov, strip_px=420), key=f"q3_panel_{b + 1}")
    ring = lambda c, style: f'<span class="cv-dot" style="background:{c};box-shadow:{style}"></span>'
    bar = lambda c: f'<span class="cv-bar" style="background:{c}"></span>'
    first = T.year_color(YEARS[0], list(YEARS))
    items = [(ring(first, f"0 0 0 1.8px {T.INK}"), "חריג"), (ring(first, f"0 0 0 1.5px {T.SURFACE}, 0 0 0 2.8px {T.INK}"), "שבירת דפוס")]
    items += [(ui.chip(T.year_color(y, list(YEARS))), str(y)) for y in YEARS]
    items += [(bar(T.UP) + bar(T.DOWN), "חציון מעל / מתחת לרגיל")]
    if prov:
        items.append((f'<span class="cv-dot" style="background:{T.SURFACE};box-shadow:0 0 0 1.6px {T.INK2}"></span>', "רבעון ארעי"))
    ui.legend(items)
    ui.unit("נקודה = שנה: החלק של אופי העבירה ברבעון ביחס לרגיל של אותה שנה. פס = חציון השנים; פס מלא ושם מודגש = כל השנים באותו צד.")

# ---------------------------------------------------------------- B: 7 October
with tab_b:
    ev, series, rows = section_b()
    e = D.pindex[ev["period"]]
    pe, pa_ = P[e], P[e - 1]
    tot = series[0]["w"]
    ui.section(f"{ev['label']}: אילו עבירות עלו ואילו ירדו, והאם השינוי נמשך?")
    ups = sorted([s for s in series[1:] if s["w"]["cls"] == "above"], key=lambda s: -s["w"]["shock"])
    downs = sorted([s for s in series[1:] if s["w"]["cls"] == "below"], key=lambda s: s["w"]["shock"])
    lst = lambda arr: ", ".join(f"<b>{s['label']}</b> ({C.change_text(s['w']['shock'])})" for s in arr)
    ui.finding(f"ב-{pe['label']}, כלל התיקים: {C.change_text(tot['shock'])} ביחס לצפוי. "
               + (f"מעל הטווח הרגיל: {lst(ups)}" if ups else "") + ("; " if ups and downs else "") + (f"מתחת לו: {lst(downs)}" if downs else "")
               + ("." if ups or downs else "אף אופי עבירה לא יצא מהטווח הרגיל."))
    after = P[e + 1:e + 1 + tot["nAfter"]]
    after_label = (after[0]["label"] + ("–" + after[-1]["label"] if len(after) > 1 else "")) if after else "הרבעונים שאחרי"

    def tip(r):
        w = r["w"]
        return "<br>".join([f"<b>{r['label']}</b> · {LAB.get(r['cat'], 'אחר')}",
                            f"{pe['label']}: <b>{C.change_text(w['shock'])}</b> ביחס לצפוי" + (" · בתוך הטווח הרגיל" if w["cls"] == "within" else ""),
                            f"אחר כך ({after_label}): {C.change_text(w['persist'])}"])
    items = [{"id": r["id"], "label": r["label"], "x": r["w"]["shock"], "y": r["w"]["persist"], "size": r["w"]["base"], "cat": r["cat"],
              "faint": r["w"]["cls"] == "within", "hollow": r["w"]["small"], "tip": tip(r)} for r in rows]
    present = {d["cat"] for d in items}
    options = [c["id"] for c in CATS if c["id"] in present] + sorted(present - {c["id"] for c in CATS}, key=str)
    shown = st.multiselect("אילו קטגוריות להציג (ריק = הכול)", options, format_func=lambda c: LAB.get(c, LAB["other"]), key="q3_cats",
                           placeholder="כל הקטגוריות")
    visible = [d for d in items if not shown or d["cat"] in shown]
    if shown:
        ui.caption_at(st, f"מוצגים {ui.count(len(visible), 'סוג עבירה אחד', 'סוגי עבירה')} מתוך {len(items)}. הצירים נשארים כמו בתצוגה המלאה.")
    # the frame is every bubble, so the axes do not move when categories are hidden
    ui.chart(C.bubbles(visible, [(d["x"], d["y"]) for d in items],
                       ["עלה ונשאר גבוה", "עלה, ואחר כך מתחת לצפוי", "ירד ונשאר נמוך", "ירד, ואחר כך מעל הצפוי"],
                       f"ב-{pe['label']}, ביחס לצפוי", f"אחר כך ({after_label}), ביחס לצפוי", LAB, max(r["w"]["base"] for r in rows), n_labels=14 if shown else 9), key="q3_bubbles")
    reading = [
        f"<b>בועה</b> = סוג עבירה. <b>צפוי</b> = מה שהיה קורה בלי האירוע: מספר הרשומות ב-{pa_['label']}, כפול השינוי העונתי הרגיל.",
        f"<b>ציר X, לרוחב: מה קרה ב-{pe['label']}.</b> מימין ל-0 (+) היו יותר רשומות מהצפוי; משמאל ל-0 (−) היו פחות. "
        "למשל, +50% = פי 1.5 מהצפוי.",
        f"<b>ציר Y, לגובה: מה קרה אחר כך ({after_label}).</b> מעל 0 (+) הסוג נשאר בממוצע מעל הצפוי; מתחת ל-0 (−) הוא היה מתחת לצפוי.",
        "<b>ארבע הפינות:</b> ימין למעלה = עלה ונשאר גבוה; ימין למטה = עלה, ואחר כך ירד אל מתחת לצפוי; "
        "שמאל למטה = ירד ונשאר נמוך; שמאל למעלה = ירד, ואחר כך עלה אל מעל הצפוי.",
        "<b>הצירים לוגריתמיים:</b> ×2 ו-−50% רחוקים מ-0 באותה מידה, כי הכפלה וחצייה הן שינוי באותו גודל.",
        f"<b>גודל הבועה</b> = מספר הרשומות ב-{pa_['label']}. <b>חיוורת</b> = השינוי לא גדול מהרגיל ברבעונים בלי אירוע. "
        f"<b>חלולה</b> = פחות מ-{M.STATS['lowBase']} רשומות, ולכן פחות אמינה.",
    ]
    ui.note("<b>איך לקרוא את הגרף</b><ul>" + "".join(f"<li>{r}</li>" for r in reading) + "</ul>")

# ---------------------------------------------------------------- C: long-term trends
with tab_c:
    ups, downs, tr = M.steady_trends(D)
    firm = [p for p in P if not p["provisional"]]
    ui.section("אילו סוגי עבירה עלו או ירדו בהתמדה לאורך השנים?")
    ui.finding(f"ב-{firm[0]['year']}–{firm[-1]['year']}, {len(downs)} סוגי עבירה ירדו בהתמדה ו-{len(ups)} עלו."
               + (f" הירידה החדה ביותר: <b>{downs[0].label}</b> ({C.change_text(tr[downs[0].id]['change'])})." if downs else "")
               + (f" העלייה החדה ביותר: <b>{ups[0].label}</b> ({C.change_text(tr[ups[0].id]['change'])})." if ups else ""))
    banned = M.banned_periods(D)
    events = {D.pindex[e["period"]]: f"{e['label']} ({e['when']})" for e in M.EVENTS if e["period"] in D.pindex}
    per_side = M.TRENDS["perSide"]

    def span_label(idx):
        ps = [P[i] for i in idx]
        return str(ps[0]["year"]) if len(ps) == 4 and len({p["year"] for p in ps}) == 1 else f"{ps[0]['label']}–{ps[-1]['label']}"

    def change_words(r):
        """The card number in words: 'ירידה של 79%', 'עלייה פי 3.4'."""
        return f"עלייה {C.change_text(r)}" if r >= 1.995 else f"{'עלייה' if r >= 1 else 'ירידה'} של {T.ltr(f'{abs(r - 1) * 100:.0f}%')}"

    any_t = tr[(ups + downs)[0].id] if ups or downs else None
    if any_t:
        first_l, last_l = span_label(any_t["firstIdx"]), span_label(any_t["lastIdx"])
        ui.unit(f"בכל כרטיס סוג עבירה אחד. המספר בכותרת: כמה השתנה מספר התיקים ברבעון, בממוצע של {last_l} לעומת {first_l}.")
        ui.legend([(f'<span class="cv-line" style="border-top-color:{T.INK3}"></span>', "מספר התיקים בכל רבעון (הצבע לפי אופי העבירה)"),
                   (f'<span class="cv-line" style="border-top:2px dashed {T.INK2}"></span>', "קו המגמה: הכיוון הכללי לאורך השנים"),
                   (f'<span class="cv-line" style="border-top:1.5px solid {T.AXIS}"></span>', "100 = הממוצע של הסוג"),
                   (f'<span class="cv-band" style="background:{C.rgba(T.EVENT, 0.14)}"></span>', "רבעון של אירוע, לא נכלל בקו המגמה")])
    for title, group in (("עלו", ups), ("ירדו", downs)):
        if not group:
            continue
        ui.md_at(st, f"**{title}**" + (f" · {per_side} החדים מתוך {len(group)}" if len(group) > per_side else ""))
        shown = group[:per_side]
        for r0 in range(0, len(shown), 2):
            for col, ent in zip(st.columns(2), shown[r0:r0 + 2]):
                t = tr[ent.id]
                m = sum(ent.records[p["i"]] for p in firm) / len(firm)
                with col, st.container(border=True):
                    ui.md_at(st, f'<div class="cv-tm-head"><b title="{ent.label}">{ent.label}</b>'
                                 f'<span class="cv-tm-num" style="color:{T.UP if t["change"] >= 1 else T.DOWN}" title="ממוצע רבעוני, {last_l} לעומת {first_l}">'
                                 f'{change_words(t["change"])}</span></div>',
                             unsafe_allow_html=True)
                    ui.chart(C.trend_panel(ent.label, P, [100 * v / m for v in ent.records], [100 * v / m for v in t["fit"]], banned, ent.records, t["fit"],
                                           color=T.CATEGORY.get(ent.category, T.CATEGORY["other"]), events=events), key=f"q3_tr_{ent.id}")

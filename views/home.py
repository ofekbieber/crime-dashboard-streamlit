"""Home page: the three research questions and the data behind them."""
import streamlit as st

from crimeviz import data, metrics as Mx, theme as T, ui

q1, q2, q2m, D = data.q1(), data.q2(), data.q2_meta(), data.q3()
ui.md_at(st, '<p class="cv-eyebrow">פרויקט ויזואליזציית מידע · נתוני משטרת ישראל והלמ״ס</p>', unsafe_allow_html=True)
st.title("פשיעה מדווחת ברשויות המקומיות בישראל")
ui.md_at(st, '<p class="cv-question">שלוש שאלות מחקר על אותם נתונים: מה הקשר בין פשיעה למאפיינים חברתיים־כלכליים, למרחב ולצפיפות, ואיך היא משתנה לאורך זמן.</p>',
            unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
y = int(q1["year"].max())
Y = q1[q1["year"] == y]
ui.md_at(k1, f'<div class="cv-card cv-kpi"><b>{q2m["authorities"]}</b><span>רשויות מקומיות (הלמ״ס 2023)</span></div>', unsafe_allow_html=True)
ui.md_at(k2, f'<div class="cv-card cv-kpi"><b>{sum(D.total()["cases"]):,}</b><span>תיקים ב-{D.periods[0]["year"]}–{D.periods[-1]["year"]}</span></div>', unsafe_allow_html=True)
ui.md_at(k3, f'<div class="cv-card cv-kpi"><b>{Mx.weighted_rate(Y, "offences"):.1f}</b><span>רשומות עבירה לכל 1,000 תושבים ב-{y} (משוקלל)</span></div>', unsafe_allow_html=True)
ui.md_at(k4, f'<div class="cv-card cv-kpi"><b>7</b><span>קטגוריות עבירה, אחידות בכל הפרויקט</span></div>', unsafe_allow_html=True)
st.write("")

cards = [
    ("שאלה 1 · חברה וכלכלה", "האם השכר, האבטלה, ההשכלה והאשכול החברתי־כלכלי קשורים לשיעור הפשיעה ולהרכבה, ומה הקשר לתחושת הביטחון?",
     "views/q1_socioeconomic.py", "רשומות עבירה, 2023 ו-2024, לפי רשות"),
    ("שאלה 2 · מרחב וצפיפות", "האם צפיפות האוכלוסייה והמיקום קשורים לשיעור הפשיעה, ואילו רשויות דומות בהרכב העבירות?",
     "views/q2_spatial.py", "רשומות עבירה, 2022–2024, לפי רשות"),
    ("שאלה 3 · לאורך זמן", "האם יש דפוס רבעוני שחוזר, מה השתנה סביב 7 באוקטובר, ואילו עבירות עלו או ירדו בהתמדה?",
     "views/q3_temporal.py", "תיקים, 2021–2025, לפי רבעון"),
]
cols = st.columns(3)
for col, (t, q, page, unit) in zip(cols, cards):
    with col:
        ui.md_at(st, f'<div class="cv-card"><h4>{t}</h4><p>{q}</p><p class="cv-unit">יחידת ספירה: {unit}</p></div>', unsafe_allow_html=True)
        st.page_link(page, label="מעבר לשאלה", icon=":material/arrow_back:")

st.write("")
ui.md_at(st, "#### קטגוריות העבירה")
ui.md_at(st, " ".join(f'{ui.chip(c["color"])}{c["label"]}&nbsp;&nbsp;' for c in data.categories()), unsafe_allow_html=True)
ui.caption_at(st, "אותו צבע לאותה קטגוריה בכל התרשימים. מה כולל כל קטגוריה: בעמוד \"נתונים והגדרות\".")
ui.note("כל המספרים מחושבים מקובצי המקור (משטרת ישראל, הלמ״ס) בתהליך העיבוד שבתיקייה pipeline/. הדאשבורד מתאר קשרים ואינו מוכיח סיבתיות.")

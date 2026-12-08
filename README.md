# פשיעה מדווחת ברשויות המקומיות בישראל: דאשבורד Streamlit

דאשבורד אינטראקטיבי שעונה על שלוש שאלות מחקר: מה הקשר בין פשיעה למאפיינים חברתיים־כלכליים (שאלה 1), למרחב ולצפיפות (שאלה 2), ואיך היא משתנה לאורך זמן (שאלה 3).
- **נתונים:** משטרת ישראל והלמ"ס.
- **תוכנה:** Python ו-Streamlit, עם ספריות קוד פתוח בלבד. אין תלות בשירות בתשלום.

## מבנה

```
app.py                     נקודת הכניסה: ניווט בין הדפים
views/                     דף לכל שאלה: home, q1_socioeconomic, q2_spatial, q3_temporal, about
crimeviz/                  הקוד המשותף
  data.py                  טעינת הנתונים המעובדים (עם מטמון)
  metrics.py               המדדים של שאלות 1 ו-2 (שיעורים, שיעור משוקלל, טווחים, אשכולות, קשר)
  q3_metrics.py            החישובים של שאלה 3 (הועתקו מהקוד המקורי של שאלה 3, עם אותן תוצאות)
  charts/q1.py q2.py q3.py התרשימים (Plotly)
  theme.py ui.py           שפת העיצוב: צבעים, גופנים, RTL, כותרות, מסננים
pipeline/                  מקובצי המקור לנתונים המעובדים
  run_all.py               מריץ הכול (כחצי דקה)
  common.py                הגדרות משותפות: רשומת עבירה תקפה, סיווג, שיוך לרשויות
  build_q1.py build_q2.py build_q3.py
config/categories.json     שבע קטגוריות העבירה
data/processed/            הנתונים שהדאשבורד קורא (כ-350KB)
data/raw/                  קובצי המקור (ראו data/raw/README.md)
data/reference/            קואורדינטות ותיקוניהן
tests/                     בדיקות אוטומטיות (pytest)
docs/                      DATA.md (מקורות ונוסחאות), CHANGELOG.md (דו"ח שינויים), classes.md (סיווג העבירות)
```

## הרצה על מחשב Windows

**הדרך הקצרה:** אחרי התקנת Python (שלב 1), לוחצים פעמיים על `run_windows.bat` בתיקיית הפרויקט.
- בפעם הראשונה הקובץ מכין סביבה ומתקין את הספריות; זה לוקח כמה דקות.
- אחר כך הדאשבורד נפתח בדפדפן בכתובת http://localhost:8501.
- הדאשבורד רץ רק על המחשב שלך: שום דבר לא עולה לאינטרנט, ומחשבים אחרים ברשת לא יכולים לפתוח אותו.
- לסגירה: סוגרים את החלון השחור.

**הדרך הידנית:**

1. **Python:** מתקינים Python 3.12 (או 3.13) מ-[python.org](https://www.python.org/downloads/). גרסה 3.11 ומטה לא מתאימה לגרסאות שב-`requirements.txt`. במסך הראשון של ההתקנה מסמנים **Add python.exe to PATH**.
2. **הורדת הפרויקט:** מחלצים את קובץ ה-ZIP לתיקייה, למשל `C:\crime-dashboard`.
3. **פתיחת שורת פקודה בתיקייה:** פותחים את התיקייה בסייר הקבצים, כותבים `cmd` בשורת הכתובת ולוחצים Enter.
4. **סביבה וספריות** (פעם אחת):
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
5. **הפעלה:**
   ```
   .venv\Scripts\activate
   streamlit run app.py --server.address localhost
   ```
   `--server.address localhost`: רק המחשב הזה יכול לפתוח את הדאשבורד.
   הדפדפן נפתח בכתובת http://localhost:8501. לסגירה: Ctrl+C בחלון הפקודה.

הנתונים המעובדים כבר נמצאים בתיקייה `data/processed`, ולכן אין צורך בשלב נוסף.

### בניית הנתונים מחדש (לא חובה)
1. מתקינים את כלי הפיתוח: `pip install -r requirements-dev.txt`.
2. מעתיקים את קובצי המשטרה ל-`data/raw/police/`.
3. מריצים:
   ```
   python pipeline/run_all.py
   ```

### בדיקות
```
pip install -r requirements-dev.txt
python -m pytest -q
python -m playwright install chromium
python tests/browser_check.py
```
- `browser_check.py` מפעיל את האפליקציה, פותח כל דף בדפדפן, מפעיל מסננים, ושומר צילומי מסך ודו"ח ב-`tests/screenshots/`.
- הבדיקות שזקוקות לקובצי המשטרה הגולמיים מדולגות אם הקבצים אינם בתיקייה.
- מה כל בדיקה מוודאת: `tests/README.md`.

## פרסום באינטרנט (חינם)
הוראות מלאות: [DEPLOY.md](DEPLOY.md). בקיצור:
1. מעלים את התיקייה ל-GitHub. קובצי המשטרה הגולמיים לא עולים.
2. ב-[share.streamlit.io](https://share.streamlit.io) מחברים את המאגר ובוחרים את `app.py`.

## רישיון הנתונים
נתוני המשטרה והלמ"ס הם מידע ציבורי פתוח. יש לציין את המקור בכל שימוש.

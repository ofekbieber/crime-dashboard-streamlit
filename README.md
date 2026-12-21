# פשיעה מדווחת ברשויות המקומיות בישראל

דאשבורד Streamlit לפרויקט בוויזואליזציית מידע. הוא משלב את נתוני משטרת ישראל (2021–2025) עם נתוני הלמ״ס, ועונה על שלוש שאלות מחקר:
- **שאלה 1:** פשיעה ומאפיינים חברתיים־כלכליים.
- **שאלה 2:** פשיעה במרחב: מפה אחת, בצביעה לפי רביעוני השיעור או לפי אשכולות הרכב העבירות.
- **שאלה 3:** פשיעה לאורך זמן.

## מבנה

```
app.py        נקודת הכניסה והניווט בין הדפים
views/        דף לכל שאלה, דף הבית ודף הנתונים וההגדרות
crimeviz/     טעינת נתונים, מדדים, תרשימים, עיצוב וטיפול בעברית
pipeline/     בניית data/processed מקובצי המקור
data/         נתונים מעובדים (processed), מקורות (raw) וקובצי עזר (reference)
tests/        בדיקות אוטומטיות
```

## הרצה

Python 3.12 ומעלה. ב-Windows מספיק להריץ את `run_windows.bat`. אפשר גם ידנית:

```
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

הדאשבורד נפתח בכתובת http://localhost:8501. הנתונים המעובדים כבר נמצאים ב-`data/processed`. לבנייה מחדש מקובצי המשטרה: `pip install -r requirements-dev.txt` ואז `python pipeline/run_all.py`.

## בדיקות

```
pip install -r requirements-dev.txt
python -m pytest -q
```

מקורות, נוסחאות וסיווג העבירות: `docs/DATA.md` ו-`docs/classes.md`.

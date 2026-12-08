# בדיקת דפדפן

כתובת: http://localhost:8599

זמן עלייה של השרת: 1.0 שניות

## desktop (1400px)

| דף | זמן טעינה | תרשימים | שגיאות Streamlit | אייקונים שבורים | כיוון | טקסט עברי מיושר לשמאל | גלישה לרוחב | שגיאות |
|---|---|---|---|---|---|---|---|---|
| home | 1.0 s | 0 (מינימום 0) | 0 | — | rtl | 0 | 0px | — |
| q1 | 1.8 s | 3 (מינימום 3) | 0 | — | rtl | 0 | 0px | — |
| q2 | 1.6 s | 4 (מינימום 4) | 0 | — | rtl | 0 | 0px | — |
| q3 | 2.3 s | 16 (מינימום 16) | 0 | — | rtl | 0 | 0px | — |
| data | 0.5 s | 0 (מינימום 0) | 0 | — | rtl | 0 | 0px | — |

### מסננים ולשוניות (כל צעד חייב לשנות את הדף)

| דף | צעד | הדף | זמן תגובה | תקין |
|---|---|---|---|---|
| q1 | מסנן שנה → 2023 | השתנה | 0.1 s | ✓ |
| q1 | מסנן אשכול: מ־3 | השתנה | 0.6 s | ✓ |
| q1 | מסנן אשכול: עד 8 | השתנה | 0.0 s | ✓ |
| q1 | מסנן גודל אוכלוסייה → לפחות 10,000 | השתנה | 0.5 s | ✓ |
| q1 | מסנן מחוזות → המרכז | השתנה | 0.7 s | ✓ |
| q1 | מסנן מחוזות: ביטול הבחירה (חזרה לכל המחוזות) | השתנה | 0.6 s | ✓ |
| q1 | פתיחת מסננים נוספים | השתנה | 0.0 s | ✓ |
| q1 | שיעור מקסימלי → 60 | השתנה | 0.7 s | ✓ |
| q1 | רשויות מסוימות → חיפה | השתנה | 0.5 s | ✓ |
| q1 | ביטול הבחירה של חיפה | השתנה | 0.5 s | ✓ |
| q1 | מדד הסקר → שביעות רצון מאזור המגורים | השתנה | 0.5 s | ✓ |
| q1 | לשונית ב · מצב כלכלי ופשיעה | השתנה | 0.0 s | ✓ |
| q1 | לשונית ג · פיזור לפי מחוז | השתנה | 0.0 s | ✓ |
| q1 | לשונית טבלה | השתנה | 0.0 s | ✓ |
| q2 | מסנן גודל אוכלוסייה → לפחות 5,000 | השתנה | 0.7 s | ✓ |
| q2 | צביעת המפה לפי אשכולות | השתנה | 0.6 s | ✓ |
| q2 | מספר אשכולות K → 4 | השתנה | 0.9 s | ✓ |
| q2 | חיפוש רשות במפה → באר שבע | השתנה | 0.1 s | ✓ |
| q2 | מספר אשכולות חברתיים־כלכליים → 2 | השתנה | 0.6 s | ✓ |
| q2 | לשונית טבלה | השתנה | 0.0 s | ✓ |
| q3 | זוג להסבר: רבעון → הבא ברשימה | השתנה | 0.1 s | ✓ |
| q3 | זוג להסבר: שנה א → הבאה ברשימה | השתנה | 0.1 s | ✓ |
| q3 | מפה: כל הזוגות (בלי בחירת זוג) | השתנה | 0.3 s | ✓ |
| q3 | מפה: חזרה לאותו רבעון | השתנה | 0.6 s | ✓ |
| q3 | שנים בהשוואה: הסרת השנה האחרונה | השתנה | 0.6 s | ✓ |
| q3 | הדגשה בלוח הרבעונים → 2023 | השתנה | 0.0 s | ✓ |
| q3 | לשונית ב · 7 באוקטובר | השתנה | 0.0 s | ✓ |
| q3 | כל בועה היא: אופי עבירה | השתנה | 0.6 s | ✓ |
| q3 | קטגוריות להצגה → אלימות | השתנה | 0.1 s | ✓ |
| q3 | לשונית ג · מגמות לאורך השנים | השתנה | 0.0 s | ✓ |
| q3 | איך נבחרו המגמות? | השתנה | 0.0 s | ✓ |
| data | לשונית מקורות ושנות ייחוס | השתנה | 0.0 s | ✓ |
| data | לשונית יחידות ונוסחאות | השתנה | 0.0 s | ✓ |

## mobile (390px)

| דף | זמן טעינה | תרשימים | שגיאות Streamlit | אייקונים שבורים | כיוון | טקסט עברי מיושר לשמאל | גלישה לרוחב | שגיאות |
|---|---|---|---|---|---|---|---|---|
| home | 0.5 s | 0 (מינימום 0) | 0 | — | rtl | 0 | 0px | — |
| q1 | 1.3 s | 3 (מינימום 3) | 0 | — | rtl | 0 | 0px | — |
| q2 | 1.4 s | 4 (מינימום 4) | 0 | — | rtl | 0 | 0px | — |
| q3 | 1.6 s | 16 (מינימום 16) | 0 | — | rtl | 0 | 0px | — |
| data | 0.5 s | 0 (מינימום 0) | 0 | — | rtl | 0 | 0px | — |

בקשות 404 של Streamlit עצמו (בדיקת נתיב הדף לפני נתיב השורש; השרת נמצא בשורש, לא שגיאה של האפליקציה):

- /data/_stcore/health
- /data/_stcore/host-config
- /q1/_stcore/health
- /q1/_stcore/host-config
- /q2/_stcore/health
- /q2/_stcore/host-config
- /q3/_stcore/health
- /q3/_stcore/host-config

לא נבדק כאן: משאבים מאתרים אחרים שהרשת של המחשב הזה חסמה (יוצגו אצל צופה עם גישה רגילה לאינטרנט):

- JS: Map error. (בעקבות חסימת שרת המפות)
- https://fonts.googleapis.com
- https://tile.openstreetmap.org (26 בקשות)
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/5/18/12.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/5/18/13.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/5/19/12.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/5/19/13.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/37/25.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/37/26.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/38/25.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/38/26.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/39/25.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/6/39/26.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/74/51.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/74/52.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/74/53.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/75/51.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/75/52.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/75/53.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/76/51.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/76/53.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/77/51.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/77/52.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/77/53.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/78/51.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/78/52.png
- iV: AJAXError: Failed to fetch (0): https://tile.openstreetmap.org/7/78/53.png

תוצאה: עבר

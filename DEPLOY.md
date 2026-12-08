# פרסום ב-Streamlit Community Cloud

השירות חינמי, ומריץ את הדאשבורד ישירות מתוך מאגר GitHub. **הפרויקט לא פורסם עדיין.** את הפעולות האלה צריך לבצע מחשבון של אחד מחברי הקבוצה.

## 1. העלאה ל-GitHub
1. **חשבון:** אם אין, נרשמים ב-[github.com](https://github.com).
2. **מאגר חדש:** לוחצים **New repository**, נותנים שם (למשל `crime-dashboard`) ובוחרים **Public**. השירות החינמי עובד גם עם מאגר פרטי, דרך הרשאה.
3. **העלאה מהמחשב:** בשורת הפקודה, בתיקיית הפרויקט. הפרויקט כבר מאותחל כמאגר Git עם היסטוריית השינויים, ולכן:
   ```
   git remote add origin https://github.com/<שם-המשתמש>/crime-dashboard.git
   git branch -M main
   git push -u origin main
   ```
   - בפעם הראשונה GitHub יבקש להתחבר בדפדפן.
   - הקובץ `.gitignore` מונע את העלאת קובצי המשטרה הגולמיים (`data/raw/police/*.csv`).
4. **בלי Git:** בדף המאגר לוחצים **Add file → Upload files** וגוררים את כל התיקיות והקבצים, חוץ מ-`data/raw/police` ו-`.venv`.

## 2. חיבור ל-Streamlit Community Cloud
1. נכנסים ל-[share.streamlit.io](https://share.streamlit.io) עם חשבון GitHub.
2. לוחצים **Create app**, ואז **Deploy a public app from GitHub**.
3. בוחרים:

   | שדה | ערך |
   |---|---|
   | Repository | המאגר |
   | Branch | `main` |
   | Main file path | `app.py` |

4. ב-**Advanced settings** בוחרים Python 3.12.
5. **Deploy.** ההתקנה הראשונה לוקחת כמה דקות. אחר כך מתקבלת כתובת קבועה מהסוג `https://<שם>.streamlit.app`.
6. משתפים את הכתובת עם המרצה וחברי הקבוצה.

## 3. משאבים וזמני טעינה
**המגבלות של השירות החינמי** לפי התיעוד של Streamlit, מפברואר 2024, ועשויות להשתנות:
- זיכרון: 690MB עד 2.7GB.
- מעבד: 0.078 עד 2 ליבות.
- אחסון: עד 50GB.

**מה נמדד בפרויקט, בלי Streamlit עצמו (שלא הותקן בסביבת הפיתוח):**

| | |
|---|---|
| נתונים שהאפליקציה קוראת | 364KB (`data/processed`); קובצי המשטרה הגולמיים (כ-375MB) לא נקראים |
| זיכרון שיא של Python (pandas, numpy, scipy והנתונים) | 133MB, לפני Streamlit ו-Plotly |
| חישוב דף בהרצה ראשונה | בית 0.01 שנ' · שאלה 1 0.03 · שאלה 2 0.05 · שאלה 3 0.21 (כולל מבחן הפרמוטציה) · נתונים 0.01 |
| גודל התרשימים שנשלחים לדפדפן | שאלה 1: 100KB · שאלה 2: 173KB · שאלה 3: 183KB |
| התקנה | רק streamlit, plotly, pandas, numpy, scipy (`requirements.txt`); כלי הפיתוח ב-`requirements-dev.txt` |

**מה עוד צריך למדוד אחרי הפרסום:** זמן הטעינה בפועל בענן. אפשר להריץ את `python tests/browser_check.py --url https://<שם>.streamlit.app`.

**שינה:** אפליקציה שאין בה תנועה 12 שעות נרדמת. מי שפותח אותה רואה דף שינה ולוחץ על "Yes, get this app back up!". ההתעוררות לוקחת בערך דקה. לפני הצגה למרצה כדאי לפתוח את הקישור כמה דקות קודם.

**תלויות חיצוניות בזמן ריצה:**
- אריחי המפה (Carto/OpenStreetMap): חינמיים, בלי מפתח. בלעדיהם הנקודות עדיין מוצגות.
- גופנים (Google Fonts): אם הטעינה נכשלת, מוצג גופן מערכת.

## 4. עדכון
כל `git push` למאגר מעדכן את האתר אוטומטית תוך דקה–שתיים. אחרי בנייה מחדש של הנתונים (`python pipeline/run_all.py`) מעלים גם את `data/processed`.

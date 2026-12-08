# פרסום ב-Streamlit Community Cloud

השירות חינמי, ומריץ את הדאשבורד ישירות מתוך מאגר GitHub.

**מצב (8.12):** הפרויקט במאגר GitHub [ofekbieber/crime-dashboard-streamlit](https://github.com/ofekbieber/crime-dashboard-streamlit), ענף `main`. לבינתיים הכול פרטי ומקומי: המאגר פרטי, האפליקציה שנוצרה ב-Streamlit Community Cloud נמחקה, והדאשבורד רץ על המחשב (`run_windows.bat`, ראו README). השלבים כאן נשארים לפרסום בעתיד.

## 1. העלאה ל-GitHub
1. **חשבון:** אם אין, נרשמים ב-[github.com](https://github.com).
2. **מאגר חדש:** בפינה הימנית העליונה **+** ← **New repository**.
   - **Repository name:** למשל `crime-dashboard-streamlit`.
   - **Public** (מומלץ: המרצה פותח את האתר בלי הרשאות). אפשר גם **Private**, ואז צריך לפתוח את האתר לציבור בשלב 2.7.
   - **לא** מסמנים README, `.gitignore` או רישיון: המאגר חייב להיות ריק, כי לפרויקט כבר יש היסטוריה.
   - **Create repository.**
3. **העלאה מהמחשב:** מחלצים את `crime-dashboard-streamlit.zip`, פותחים שורת פקודה (PowerShell) בתיקייה `crime-dashboard-streamlit`, ומריצים (במקום `<שם-המשתמש>` שמים את שם המשתמש ב-GitHub):
   ```
   git remote add origin https://github.com/<שם-המשתמש>/crime-dashboard-streamlit.git
   git branch -M main
   git push -u origin main
   ```
   - אם Git לא מותקן: [git-scm.com/download/win](https://git-scm.com/download/win), התקנה עם ברירות המחדל, ופתיחה מחדש של שורת הפקודה.
   - בפעם הראשונה ייפתח דפדפן להתחברות ל-GitHub.
   - **בדיקה:** בדף המאגר רואים את `app.py`, `requirements.txt` ואת התיקיות `crimeviz`, `views`, `data`.
   - קובצי המשטרה הגולמיים לא עולים (`.gitignore`). האפליקציה לא צריכה אותם: היא קוראת רק את `data/processed`.

## 2. פרסום ב-Streamlit Community Cloud
1. נכנסים ל-[share.streamlit.io](https://share.streamlit.io) ומתחברים עם חשבון GitHub (**Continue with GitHub**), ומאשרים את ההרשאה. למאגר פרטי צריך לאשר גם גישה למאגרים פרטיים.
2. **Create app** בפינה הימנית העליונה, ואז **Yup, I have an app**.
3. ממלאים:

   | שדה | ערך |
   |---|---|
   | Repository | `<שם-המשתמש>/crime-dashboard-streamlit` |
   | Branch | `main` |
   | Main file path | `app.py` |
   | App URL (רשות) | שם קצר, למשל `crime-israel` ← `https://crime-israel.streamlit.app` |

4. **Advanced settings** ← **Python version: 3.12** ← **Save.** הגרסאות ב-`requirements.txt` נבדקו על 3.12 (גם 3.13 ו-3.14 נתמכות). את גרסת Python אי אפשר לשנות אחרי הפרסום בלי למחוק ולפרסם מחדש.
5. **Deploy.** ההתקנה הראשונה לוקחת כמה דקות. היומן מוצג בצד ימין. בסיום נפתח הדאשבורד.
6. **בדיקה:** עוברים על חמשת הדפים: בית, שאלה 1, שאלה 2 (כולל המפה), שאלה 3, נתונים.
7. **מאגר פרטי בלבד:** אפליקציה ממאגר פרטי פרטית כברירת מחדל, והמרצה לא יוכל לפתוח אותה. בדאשבורד: **Share** בפינה הימנית העליונה ← **Make this app public**.
8. שולחים את הכתובת למרצה ולחברי הקבוצה.

**אם ההתקנה נכשלת:** פותחים **Manage app** בפינה הימנית התחתונה ומעתיקים את השגיאה מהיומן. השגיאה הנפוצה היא גרסת Python שונה מזו שנבחרה; הפתרון לפי התיעוד: למחוק את האפליקציה (**⋮ ← Delete**) ולפרסם מחדש עם Python 3.12.

## 3. משאבים וזמני טעינה
**המגבלות של השירות החינמי** לפי התיעוד של Streamlit, מפברואר 2024, ועשויות להשתנות:
- זיכרון: 690MB עד 2.7GB.
- מעבד: 0.078 עד 2 ליבות.
- אחסון: עד 50GB.

**מה נמדד בפרויקט (8.12, Streamlit 1.68 בשרת מקומי, לא בענן):**

| | |
|---|---|
| נתונים שהאפליקציה קוראת | 364KB (`data/processed`); קובצי המשטרה הגולמיים (כ-375MB) לא נקראים |
| זיכרון השרת | 82MB במנוחה; 254MB בשיא, אחרי ששלושה מבקרים פתחו את כל הדפים (המגבלה: 690MB לפחות) |
| טעינת דף עד שהתרשימים התייצבו | בית 1.6 שנ' · שאלה 1 2.0 · שאלה 2 1.7 · שאלה 3 2.1 · נתונים 0.5 |
| תגובה לשינוי מסנן | עד 1.0 שנ' |
| גודל התרשימים שנשלחים לדפדפן | שאלה 1: 100KB · שאלה 2: 173KB · שאלה 3: 183KB |
| התקנה | streamlit, plotly, pandas, numpy, scipy, ושרת האינטרנט של Streamlit (starlette, uvicorn), בגרסאות קבועות (`requirements.txt`); כלי הפיתוח ב-`requirements-dev.txt` |
| התקנה נקייה, כמו בענן | סביבה חדשה עם Python 3.12 ו-`requirements.txt` בלבד: בדיקות Streamlit 6/6 ובדיקת הדפדפן 34/34 צעדים עברו |

המעבד בענן חלש יותר, ולכן הזמנים שם צפויים להיות ארוכים יותר. **אחרי הפרסום מריצים:** `python tests/browser_check.py --url https://<שם>.streamlit.app`.

**שינה:** אפליקציה שאין בה תנועה 12 שעות נרדמת. מי שפותח אותה רואה דף שינה ולוחץ על "Yes, get this app back up!". ההתעוררות לוקחת בערך דקה. לפני הצגה למרצה כדאי לפתוח את הקישור כמה דקות קודם.

**תלויות חיצוניות בזמן ריצה:**
- **רקע המפה:** שתי שכבות. למטה רקע מצויר מ-Natural Earth (נחלת הכלל), שמור בפרויקט (`data/reference/basemap_israel.geojson`). מעליו מפת הרחובות של OpenStreetMap עם היישובים, שנטענת מהאינטרנט בדפדפן של הצופה. אם היא לא נטענת, הרקע המצויר נשאר. `CRIMEVIZ_MAP_TILES=off` מבטל אותה.
- **גופנים (Google Fonts):** אם הטעינה נכשלת, מוצג גופן מערכת.
- **סרגל הכלים של Streamlit:** מוצג במצב צופה (`.streamlit/config.toml`, `toolbarMode = "viewer"`), בלי כפתור Deploy ותפריט מפתחים.

## 4. עדכון
כל `git push` למאגר מעדכן את האתר אוטומטית תוך דקה–שתיים. אחרי בנייה מחדש של הנתונים (`python pipeline/run_all.py`) מעלים גם את `data/processed`.

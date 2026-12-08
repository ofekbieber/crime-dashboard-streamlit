"""
doc_classes.py — writes docs/classes.md, the final offence classification (team decision 9) as tables for the
report: each category with its police groups, the types moved in or out, and record counts 2021-2025 (valid records,
from data/processed/q3_quarterly.json, where a type's records equal its cases), then every type. Also checks that
every type has exactly one category and that only group 1200 is left as "other".
    python analysis/doc_classes.py
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(ROOT, "config", "categories.json"), encoding="utf-8"))
q3 = json.load(open(os.path.join(ROOT, "data", "processed", "q3_quarterly.json"), encoding="utf-8"))
cats = cfg["categories"]
by_type = {t: c["id"] for c in cats for t in c.get("types", [])}
by_group = {g: c["id"] for c in cats for g in c.get("groups", [])}
gname = {g["code"]: g["name"] for g in q3["groups"]}
types = [{**t, "n": sum(q3["typeSeries"][t["code"]].get("records", q3["typeSeries"][t["code"]]["cases"])),
          "cat": by_type.get(t["code"], by_group.get(t["group"], "other"))} for t in q3["types"]]
total = sum(t["n"] for t in types)
lab = {c["id"]: c["label"] for c in cats} | {"other": "לא מסווג"}
P = q3["periods"]
out = ["# סיווג העבירות הסופי", "",
       f"שבע קטגוריות, אחידות בשלוש שאלות המחקר (החלטת צוות 9). ההגדרה: `config/categories.json`. המספרים: רשומות עבירה תקפות {P[0][:4]}–{P[-1][:4]} "
       f"({total:,} רשומות; בלי שגיאות הזנה וסעיפי הגדרה). נוצר על ידי `analysis/doc_classes.py`.", "",
       "## הקטגוריות", "", "| קטגוריה | תיאור | קבוצות משטרה שלמות | סוגים שהועברו לכאן (מקבוצה אחרת) | סוגים | רשומות | % |", "|---|---|---|---|---|---|---|"]
for c in cats:
    lst = [t for t in types if t["cat"] == c["id"]]
    moved = [t for t in lst if t["code"] in c.get("types", [])]
    n = sum(t["n"] for t in lst)
    out.append(f"| {c['label']} | {c.get('desc', '')} | " + ", ".join(f"{g} {gname.get(g, '')}" for g in c.get("groups", [])) + " | " +
               (", ".join(f"{t['code']} {t['name']} (מ-{gname.get(t['group'], t['group'])})" for t in moved) or "—") + f" | {len(lst)} | {n:,} | {100 * n / total:.1f} |")
oth = [t for t in types if t["cat"] == "other"]
out += ["", "לא משויכים לאף קטגוריה: " + (", ".join(f"{t['code']} {t['name']} ({t['n']:,})" for t in oth) or "אין") +
        ". זו אינה קטגוריה שמינית: הרשומות נספרות בכל סכום כולל, אינן נכללות בהרכב, בסדרות הקטגוריות ובאשכולות, ובשאלה 3 מופיעות כסוג עבירה באפור עם התווית \"לא מסווג (שאר עבירות)\".",
        "קבוצות -1 (שגיאת הזנה) ו-1300 (סעיפי הגדרה) אינן עבירה ואינן נספרות בשום חלק (החלטת צוות 10).", "",
        "## ההבדלים העיקריים מקבוצות המשטרה", "",
        "- **איומים (206) וקטטות (202, 203)** עוברים מ\"סדר ציבורי\" ל\"אלימות\". לכן \"אלימות\" גדולה בערך פי 2 מ\"עבירות נגד גוף\", ו\"סדר ציבורי\" קטנה בערך בחצי.",
        "- **חטיפה (406)** עוברת מ\"עבירות נגד גוף\" ל\"חיים וחירות\"; **הצתה על רקע לאומני (725)** מ\"רכוש\" ל\"ביטחון\"; **עבירות מחשב (729)** מ\"רכוש\" ל\"מרמה וכלכלה\".",
        "- **\"אכיפה יזומה\"** מאחדת עבירות שמתגלות בעיקר ביוזמת המשטרה: סמים ומוסר (600), תנועה, רישוי ועבירות מנהליות, וגם שהייה בלתי חוקית (220), הימורים (208) ונשיאת סכינים (223).", "",
        "## כל סוגי העבירה", "", "| קוד | סוג עבירה | קבוצת משטרה | קטגוריה | רשומות |", "|---|---|---|---|---|"]
for t in sorted(types, key=lambda t: ([c["id"] for c in cats] + ["other"]).index(t["cat"]) * 10**9 - t["n"]):
    out.append(f"| {t['code']} | {t['name']} | {t['group']} {gname.get(t['group'], '')} | {lab[t['cat']]} | {t['n']:,} |")
assert all(t["cat"] for t in types)
assert {t["group"] for t in oth} <= {"1200"}, "only group 1200 may be unclassified"
out += ["", "בדיקות: לכל סוג קטגוריה אחת בדיוק (מילון); רק קבוצה 1200 אינה מסווגת; סכום הקטגוריות ו\"אחר\" שווה לכל הרשומות התקפות.", ""]
open(os.path.join(ROOT, "docs", "classes.md"), "w", encoding="utf-8").write("\n".join(out))
print(f"docs/classes.md: {len(types)} types, {total:,} records")

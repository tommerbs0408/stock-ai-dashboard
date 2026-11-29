# הפעלה בענן לפלאפון (GitHub + Streamlit Community Cloud)

החבילה הזו מותאמת להפעלה מלאה מהענן כך שתוכל לפתוח את הדשבורד מכל מקום בפלאפון גם כשהמחשב כבוי.

### שלב 1: העלאת הקבצים ל-GitHub
1. היכנס ל-[GitHub](https://github.com) וצור חשבון חינמי (אם אין לך).
2. לחץ על **New repository**, תן לו שם (למשל `stock-ai-dashboard`), בחר **Public** או **Private**, ולחץ **Create repository**.
3. העלה למאגר את כל הקבצים שבתוך התיקייה (כולל תיקיית `.github/workflows/daily_scan.yml` והקובץ `daily_top10.json` אם קיים).

### שלב 2: הגדרת הסריקה היומית האוטומטית (GitHub Actions)
1. במאגר שלך ב-GitHub, היכנס ל-**Settings** > **Secrets and variables** > **Actions**.
2. לחץ על **New repository secret**, קרא לו `GEMINI_API_KEY`, והדבק את מפתח ה-API שלך מ-Google AI Studio.
3. לשונית **Actions** תריץ את הסקריפט אוטומטית בימי מסחר ותעדכן את קובץ `daily_top10.json` במאגר (אפשר גם להריץ ידנית בכל רגע דרך **Run workflow**).

### שלב 3: העלאת הדשבורד ל-Streamlit Community Cloud
1. היכנס ל-[Streamlit Community Cloud](https://share.streamlit.io) והתחבר עם חשבון ה-GitHub שלך.
2. לחץ על **Create app**, בחר את המאגר שיצרת, וודא שהנתיב לקובץ הראשי הוא `app.py`.
3. לפני הלחיצה על **Deploy**, לחץ על **Advanced settings** > **Secrets**, והדבק:
   ```toml
   GEMINI_API_KEY = "המפתח_שלך_מגוגל"
   ```
4. לחץ על **Deploy** – תוך דקה-שתיים תקבל כתובת אינטרנט קבועה (`https://....streamlit.app`).

### שלב 4: הוספה למסך הבית בפלאפון
* **באייפון (Safari):** פתח את הקישור, לחץ על כפתור השיתוף (ריבוע עם חץ למעלה) ובחר **Add to Home Screen** ("הוסף למסך הבית").
* **באנדרואיד (Chrome):** פתח את הקישור, לחץ על התפריט (שלוש נקודות למעלה) ובחר **Add to Home screen** ("הוסף למסך הבית").

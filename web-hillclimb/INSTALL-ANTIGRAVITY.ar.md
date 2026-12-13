# تثبيت المهارة في Antigravity

## تثبيت عالمي

فكّ مجلد المهارة داخل المسار الذي يقرأ منه Antigravity المهارات، مع الحفاظ على شكل المجلد:

```text
~/.gemini/config/skills/web-hillclimb/SKILL.md
~/.gemini/config/skills/web-hillclimb/scripts/hillclimb.py
~/.gemini/config/skills/web-hillclimb/assets/
~/.gemini/config/skills/web-hillclimb/references/
```

على Mac/Linux، من المجلد الذي يحتوي ملف zip:

```bash
mkdir -p ~/.gemini/config/skills
unzip -o web-hillclimb.zip -d ~/.gemini/config/skills
```

إذا كان الـzip يحتوي مجلد `web-hillclimb/` مباشرةً، تأكد ألا ينتهي المسار بـ`skills/web-hillclimb/web-hillclimb/`. يجب أن يكون `SKILL.md` مباشرة في جذر مجلد المهارة.

أعد تشغيل الـIDE أو ابدأ جلسة جديدة، ثم تحقق من ظهور `web-hillclimb` ضمن المهارات.

## لمشروع واحد فقط

انسخ مجلد المهارة إلى مجلد المشروع:

```bash
mkdir -p .agents/skills
cp -R /path/to/web-hillclimb .agents/skills/
```

## متطلبات تشغيل مشروع الويب

تثبيت المهارة لا يثبت Playwright في مشروع المستخدم تلقائيًا. من جذر مشروع الويب:

```bash
npm install -D playwright
npx playwright install chromium
```

شغّل التطبيق يدويًا، ثم استخدم المهارة مع URL المحلي. لا تشارك `.env` أو بيانات سرية. أضف `.web-hillclimb/` إلى `.gitignore`.

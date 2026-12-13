# ابدأ من هنا

## 1) ثبّت أداة التصوير داخل مشروعك

من جذر مشروع الويب، شغّل:

```bash
npm install -D playwright
npx playwright install chromium
```

شغّل تطبيقك في نافذة terminal أخرى، مثلًا:

```bash
npm run dev
```

خلي السيرفر شغال. الأداة لا تشغّل build/dev server بدلًا منك؛ هي تفتح URL تزوّدها به.

## 2) أول جولة

من جذر المشروع:

```bash
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home \
  --url "http://localhost:3000" \
  --screen "Home page" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark
```

عدّل URL حسب framework والمنفذ والمسار، مثل `http://localhost:5173/products` أو `http://localhost:3000/dashboard`. لو الصفحة لا تصبح جاهزة تلقائيًا، أضف `--wait-selector "main"`.

## 3) كل تعديل بعد ذلك

```bash
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home
```

هتتلقط نفس الصفحة على نفس viewports والثيمات المسجلة في الإعدادات. لو عايز لقطة للصفحة كاملة بدل إطار العرض، استخدم `--full-page`.

## اللي هيحصل

1. Playwright يفتح URL في Chromium headless ويلتقط الصور.
2. الأداة تجهز برومبت التقييم؛ انسخه في شات منفصل وأرفق الصور.
3. احفظ رد المُحكِّم كاملًا في ملف وشغّل أمر `finish` الذي يطبعه `start`.
4. بعد التقييم، ستظهر خطوة المقارنة العمياء. نفّذ `finish` مرة أخرى بعد حفظ رد المقارنة.

## قواعد أساسية

- نفس URL والبيانات والخطوط والثيمات وأحجام العرض في كل دور.
- لا تخبر المُحكِّم ما الذي تغيّر، ولا ترسل له الكود أو diff.
- لا تخمّن أو تعدّل درجات التقييم بنفسك؛ الرد غير الصالح يظل `PENDING`.
- `same` أو التعادل يعني `revert`، والتوقف بعد خسارتين متتاليتين.
- اخفِ أي معلومات خاصة من screenshots قبل مشاركتها.

## أوامر متابعة

```bash
python3 /path/to/web-hillclimb/scripts/hillclimb.py next .web-hillclimb/home
python3 /path/to/web-hillclimb/scripts/hillclimb.py status .web-hillclimb/home
python3 /path/to/web-hillclimb/scripts/hillclimb.py logs .web-hillclimb/home
python3 /path/to/web-hillclimb/scripts/hillclimb.py compare-html .web-hillclimb/home 1 --open
```

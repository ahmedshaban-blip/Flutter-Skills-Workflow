# ابدأ من هنا

## 1) ثبّت Playwright داخل مشروع الويب (مرة واحدة)

```bash
npm install -D playwright
npx playwright install chromium
```

شغّل سيرفر التطوير بتاع مشروعك في تيرمينال تاني (مثلًا `npm run dev`) وتأكد إن الـ URL شغال. شغّل أوامر `hc` من جذر المشروع. للـRTL استخدم `--locale ar-EG`، أو `--locales en-US,ar-EG` لالتقاط اللغتين في كل جولة.

## 2) أول جولة (البيزلاين)

```bash
hc start --url "http://localhost:3000" \
  --screen "Home page" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark
```

اختَر المراجع في أول أمر `hc start`:

- `manual` (الافتراضي): شات خارجي جديد لكل مراجعة.
- `api`: أضف `--reviewer-mode api --api openai` (أو `gemini` / `openrouter`).
- `subagent`: أضف `--reviewer-mode subagent --subagent-model pro`؛ اتبع كتلة `SUBAGENT REVIEWER DISPATCH`، وأرسل للمراجع البرومبت والصور فقط، ثم احفظ الرد في المسار الذي يطبعه.

الإعداد يُحفظ للجولات التالية. *(لو الصفحة فيها Modal أو Drawer أو Dropdown أو Tab عاوز تحسنه معاها، شغّل `hc discover` الأول وبعدين `hc state add "modal-name" --pick 1 --reset escape`.)*

## 3) كل تعديل بعد ذلك

```bash
hc start
```

- البيزلاين (`round 0`) بياخد **سكور كامل** مرة واحدة.
- كل دور بعده (`1, 2, ...`) بياخد **مقارنة أعمى A/B** واحدة بس، والسكربت بيرفع الصور المتغيرة + الصفحة الأساسية فقط لتوفير التوكنز.
- بعد ما تحفظ رد المُحكِّم: `hc finish 1 --compare --clip` → يطبع **PASS (keep)** أو **FAIL (revert)**.
- في الآخر (اختياري): `hc start --label final` ثم `hc finish final --clip`.

## أوامر متابعة والتقرير النهائي

```bash
hc next            # الأمر الواحد الجاي
hc status          # حالة الجولات
hc logs            # جدول كل الجولات والملاحظات المفتوحة
hc html --open     # تقرير تفاعلي (Slider + Hold + 2-Color Diff) يقارن البداية بالنهاية
```

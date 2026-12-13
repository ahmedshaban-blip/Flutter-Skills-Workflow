# web-hillclimb

تحسين صفحة أو واجهة Web على دورات قابلة للرجوع، باستخدام screenshots من Chromium عبر Playwright. نفس منطق التقييم المستقل، قياس ضوضاء المُحكِّم، المقارنة العمياء A/B، وقرار `keep` أو `revert` — ويعمل مع HTML/CSS/JS أو React أو Next.js أو Vue أو Svelte وغيرها.

## الفكرة في 6 خطوات

1. شغّل مشروع الويب محليًا وافتح الصفحة/الحالة المطلوبة على URL ثابت.
2. `web-hillclimb` يلتقط الصفحة تلقائيًا على أحجام desktop وmobile، وبالثيمين الفاتح والداكن.
3. ترفع الصور وبرومبت التقييم لشات منفصل، لا يرى الكود أو التغييرات.
4. تحفظ الرد؛ السكربت يتحقق من JSON والدرجات ويحسب النتيجة.
5. تعدّل التصميم وتلتقط الجولة التالية، ثم تطلب مقارنة عمياء A/B بترتيب عشوائي.
6. السكربت يطبع `PASS -> keep` أو `FAIL -> revert`.

**قاعدة keep:** لا تُقبل الجولة إلا إذا فضّل المُحكِّم النسخة الجديدة ولم يهبط أي معيار بأكثر من هامش الضوضاء. `same` أو التعادل = revert. الضوضاء تُقاس بتقييم خط الأساس مرتين.

## المتطلبات

- Python 3.9+، Node.js 18+.
- Playwright مثبت داخل مشروع الويب: `npm install -D playwright && npx playwright install chromium`.
- مشروع الويب يعمل محليًا ويمكن فتحه من URL مثل `http://localhost:3000`.
- Pillow اختياري لتصغير الصور وإنشاء heatmap.

## الاستخدام

```sh
# من جذر مشروع الويب، مرة واحدة فقط:
npm install -D playwright
npx playwright install chromium

# أول جولة: URL، اسم الصفحة، ومعايير ثابتة للجولة كلها
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home \
  --url http://localhost:3000 \
  --screen "Home page" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark

# بعد تعديل التصميم:
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home
```

الأمر `start` يلتقط الصور، يجهز البرومبت، ويطبع الخطوة التالية. افتح شاتًا جديدًا مع الصور، ألصق البرومبت، واحفظ الرد:

```sh
python3 /path/to/web-hillclimb/scripts/hillclimb.py finish .web-hillclimb/home 0 reply-0.txt
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home --label 0b
python3 /path/to/web-hillclimb/scripts/hillclimb.py finish .web-hillclimb/home 0b reply-0b.txt
python3 /path/to/web-hillclimb/scripts/hillclimb.py start .web-hillclimb/home
python3 /path/to/web-hillclimb/scripts/hillclimb.py finish .web-hillclimb/home 1 reply-1.txt
python3 /path/to/web-hillclimb/scripts/hillclimb.py finish .web-hillclimb/home 1 --compare reply-1c.txt
```

اختصارات `hc` و`hc.cmd` موجودة، و`hc-install.sh` يثبت wrapper على PATH. راجع `START-HERE.ar.md`.

## أوامر مفيدة

- `start` / `finish`: التقاط الصور، إنشاء البرومبت، حفظ الرد واستكمال الدورة.
- `shots`: التقاط يدوي للصور. يدعم `--viewports desktop,tablet,mobile` و`--full-page`.
- `preflight`: فحص استدلالي سريع لملفات HTML/CSS/JS/TS/Vue/Svelte؛ ليس بديلًا عن الاختبارات.
- `logs`, `status`, `next`: متابعة الأدوار والنتائج.
- `compare-html`: تقرير before/after مع درجات وملاحظات وheatmap.
- `settle`: تسجيل قرار تصميم متفق عليه كي لا يعيد المُحكِّم اقتراح عكسه.

## مجلد الجولة

```text
.web-hillclimb/<page>/
  config.json
  noise.json
  rounds/<label>/{prompt.md,reply.txt,verdict.json,...}
  shots/<label>/<theme>/<viewport>.png
  shots/<label>/manifest.json
  upload/<label>/
```

أضف `.web-hillclimb/` إلى `.gitignore`. لا ترفع لقطات فيها بيانات خاصة. استخدم نفس URL، المحتوى، الخطوط، المتصفح، الثيمات، وأحجام العرض في كل الجولات. راجع `references/capture.md` و`references/behavior-pass.md`.

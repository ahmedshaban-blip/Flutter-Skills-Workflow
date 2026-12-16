# web-hillclimb

تحسين صفحة أو واجهة Web على دورات قابلة للرجوع، باستخدام لقطات شاشة من Chromium عبر Playwright — ويعمل مع أي Framework (React.js، Next.js، Vue، Svelte، Astro، Angular، أو HTML/CSS/JS عادي). نفس المنهجية الصارمة لـ `flutter-hillclimb`: فحص تصميم مجاني (0 توكن)، اكتشاف وتصوير العناصر التفاعلية (Modals / Drawers / Dropdowns / Tabs)، مقارنة عمياء A/B متناوبة، متابعة skeptic، وتقرير HTML تفاعلي (Slider + Hold + 2-Color Diff).

## الفكرة في 7 خطوات

1. شغّل مشروع الويب محليًا (`npm run dev`) على URL ثابت.
2. (اختياري) شغّل `hc discover` لاكتشاف الأزرار والعناصر التفاعلية بـ 0 توكن، وسجّل أي Modal أو Drawer أو Tab بـ `hc state add`.
3. `hc start` يشغّل فحص التصميم المجاني (`lint`)، يلتقط `desktop` و `mobile` بالثيمين الفاتح والداكن مع كل الحالات التفاعلية، ويجهز البرومبت في الحافظة (Clipboard).
4. في البيزلاين (`round 0`): المُحكِّم يرجّع **سكور كامل** وملاحظات بأدلة. في كل دور بعده (`rounds >= 1`): **مقارنة أعمى A/B فقط** (مع رفع الصور المتغيرة + سياق الصفحة الأساسية فقط لتوفير التوكنز).
5. الجهات تتبدّل تلقائيًا كل دور (الأدوار الفردية: الجديد في `A`؛ الزوجية: الجديد في `B`)، والسكربت يراقب انحياز الموضع (`position bias`) ويمنع الجولات الوهمية (`PHANTOM`).
6. السكربت يطبع `PASS -> keep` أو `FAIL -> revert` (مع جولة `skeptic` للجولات المتنازع عليها فقط).
7. في النهاية (اختياري): تقييم نهائي (`--label final`) وتقرير `review-summary.html` يقارن البداية بالنهاية مع خط سير الجولات ومقارن Slider تفاعلي.

## المتطلبات

- Python 3.9+ و Node.js 18+.
- Playwright داخل مشروع الويب (مرة واحدة): `npm install -D playwright && npx playwright install chromium`.
- Pillow اختياري (موصى به لتصغير الصور، خريطة الفروقات بلونين، ونسبة التغيير).

## الاستخدام السريع

```sh
# 1) أول مرة: تهيئة الصفحة والمعايير
hc start --url "http://localhost:3000" --screen "Home page" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark

# 2) اكتشاف وتسجيل Modal أو Drawer أو Tab (0 توكن)
hc discover
hc state add "filter-modal" --pick 1 --reset escape
hc state add "mobile-menu" --pick 2 --viewports mobile --reset escape

# 3) بعد كل تعديل في التصميم
hc start
hc finish 1 --compare --clip

# 4) في النهاية: تقييم نهائي + تقرير المقارنة الكاملة
hc start --label final
hc finish final --clip
hc html --open
```

أضف `.web-hillclimb/` إلى `.gitignore`. يعمل `hc` على macOS/Linux و `hc.cmd` مباشرة على Windows CMD/PowerShell.

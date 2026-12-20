# web-hillclimb

نسخة ويب من منهجية `flutter-hillclimb`: تحسين صفحة واحدة أو تدفق واجهة على جولات صغيرة قابلة للرجوع، مع صور Chromium يراجعها **مُحكِّم مستقل**، وسكربت محلي يطبّق قاعدة `keep` أو `revert`.

تعمل مع HTML/CSS/JavaScript العادي، React، Next.js (مجلدا `app/` و`pages/`)، وغيرها من واجهات المتصفح. لا تبدأ خادم التطوير ولا تغيّر بنية المشروع؛ شغّل أمر المشروع المعتاد بنفسك.

## طريقة العمل

1. اتفق مرة واحدة على الصفحة والرابط والحالات والمعايير والأحجام واللغة/الثيم، ثم ثبّتها طول التجربة.
2. التقط البيزلاين: فحص تصميم مجاني، صور للحالات المسجلة، وبرومبت تقييم كامل. لا تُقيّم أنت شغلك.
3. أجرِ تعديلًا بصريًا واحدًا، ثم التقط جولة جديدة. المُحكِّم يرى صور A/B بترتيب متبدل تلقائيًا، من دون كود أو فروق أو رقم الجولة.
4. لا تحتفظ بالتعديل إلا إذا اختار المُحكِّم النسخة الجديدة ولم يسمِّ تراجعًا فيها. `same` أو التعادل أو اختيار القديمة أو تراجع مسمى في الجديدة يعني `revert`.
5. الجولة المتنازع عليها تأخذ مرور `skeptic` واحدًا؛ لا يختار الفائز، بل يؤكد أو يسحب التراجع المحدد. لا يوجد دليل ملموس في `same`؟ ارجع للنسخة المحفوظة.
6. توقّف بعد خسارتين متتاليتين، أو عند انتهاء الميزانية (4 جولات افتراضيًا). لا تواصل تلقائيًا؛ وضّح ما الذي ستجرّبه بشكل مختلف وانتظر.
7. في النهاية (اختياري): تقييم نهائي وتقرير HTML تفاعلي يقارن البيزلاين بالنسخة المحفوظة الأخيرة.

## المتطلبات

- Python 3.9+ و Node.js 18+.
- شغّل خادم المشروع واتركه يعمل، ثم نفّذ أوامر `hc` من **جذر مشروع الويب**.
- ثبّت Playwright مرة واحدة داخل مشروعك:

```sh
npm install -D playwright
npx playwright install chromium
```

- Pillow اختياري، موصى به لتصغير الصور وخريطة الفروقات.
- أضف `.web-hillclimb/` إلى `.gitignore`.

## بداية سريعة

```sh
hc start --url "http://localhost:3000" --screen "Home" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark
```

لـ Vite استخدم عنوانه المحلي (غالبًا `5173`). الأحجام الافتراضية: desktop ‏`1440×900` وmobile ‏`390×844`، مع tablet ‏`768×1024` اختياريًا. استخدم `--locale ar-EG` للـRTL أو `--locales en-US,ar-EG` لتصوير اللغتين في كل جولة.

اختَر نمط المُحكِّم في أمر البداية؛ `manual` هو الافتراضي، أما API وSubagent فيُحفظان للجولات التالية:

```sh
# مزوّد رؤية آلي
hc start --url "http://localhost:3000" --screen "Home" --criteria "hierarchy,responsive,readability" --reviewer-mode api --api openai
# subagent معزول جديد لكل مرور
hc start --url "http://localhost:3000" --screen "Home" --criteria "hierarchy,responsive,readability" --reviewer-mode subagent --subagent-model pro
```

في وضع Subagent اتبع كتلة `SUBAGENT REVIEWER DISPATCH` التي يطبعها `hc start`: أرسل للمراجع البرومبت والصور فقط، واحفظ رده في `save_reply_to`، ثم نفّذ أمر `hc finish` المطبوع.

اكتشاف وتسجيل حالة تفاعلية قبل البيزلاين:

```sh
hc discover --url "http://localhost:3000/dashboard" --viewport desktop
hc state add "filter-modal" --pick 2 --reset escape
hc state add "mobile-menu" --pick 1 --viewports mobile --reset escape
hc state add "profile-edit" --text "Continue" --pre-click testid:account-menu --pre-click "text:Edit profile" --fill "input[name=email]=>demo@example.test" --reset escape
hc state list
```

لا تضغط تأكيد حذف/دفع/إرسال/تسجيل خروج؛ سجّل فقط مُشغّلًا آمنًا يفتح نافذة يمكن إغلاقها من دون تنفيذ الإجراء.

بعد كل تعديل:

```sh
hc start
hc finish 1 --compare --clip
```

`hc start` يلتقط الصفحة ويجهز المقارنة العمياء. راجع الصور و`manifest.json` قبل إرسالها للمُحكِّم. الجولات اللاحقة ترفع الصور المتغيرة وسياق الصفحة الأساسي فقط لتقليل التكلفة؛ استخدم `--all-states` لإرسال الكل.

```sh
hc start --label final
hc finish final --clip
hc html --open
hc logs
```

## الفحص والسلوك

الفحص المجاني يمسح جذر المشروع افتراضيًا، ويشمل ملفات HTML/CSS/JS وواجهات React وNext، مع استثناء الاعتماديات ومخرجات البناء. هو فحص heuristic وليس بديلًا عن مراجعة فعلية. قبل التقرير اختبر لوحة المفاتيح والتركيز، التكبير وإعادة التدفق، المقاسات المتجاوبة، تقليل الحركة، RTL والنصوص الطويلة، وحالات التحميل/الخطأ والتفاعلات التي تغيرت.

للتفاصيل الكاملة راجع [`SKILL.md`](SKILL.md)، وللتثبيت راجع [`INSTALL-ANTIGRAVITY.ar.md`](INSTALL-ANTIGRAVITY.ar.md).
